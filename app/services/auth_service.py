import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.database import SessionLocal
from app.db_models import UserDB

issued_tokens = {}

TOKEN_TTL_SECONDS = 3600
PBKDF2_ITERATIONS = 120_000

ADMIN_ROLE = "admin"
DEFAULT_ROLE = "viewer"

bearer_scheme = HTTPBearer(auto_error=False)
tokens: dict[str, tuple[str, datetime]] = {}


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = TOKEN_TTL_SECONDS


class CurrentUser(BaseModel):
    username: str


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return secrets.compare_digest(actual, expected)


_DUMMY_HASH = hash_password("unused-dummy-password")


def authenticate_user(username: str, password: str) -> bool:
    with SessionLocal() as db:
        row = db.query(UserDB).filter_by(username=username).first()
        stored = row.password_hash if row is not None else _DUMMY_HASH
        return verify_password(password, stored)


def create_token(username: str) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=TOKEN_TTL_SECONDS)
    tokens[token] = (username, expires_at)
    return token


def get_token_user(token: str) -> Optional[str]:
    entry = tokens.get(token)
    if entry is None:
        return None
    username, expires_at = entry
    if expires_at < datetime.now(timezone.utc):
        tokens.pop(token, None)
        return None
    return username


def _extract_token(
    x_token: Optional[str],
    credentials: Optional[HTTPAuthorizationCredentials],
) -> Optional[str]:
    """X-Token 优先，其次 Bearer；认证与 logout 共用同一优先级。"""
    token = x_token
    if token is None and credentials is not None and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    return token


def get_request_token(
    x_token: Optional[str] = Header(default=None, alias="X-Token"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[str]:
    """以依赖形式暴露原始 token，供 logout 吊销。"""
    return _extract_token(x_token, credentials)


def revoke_token(token: Optional[str]) -> None:
    """立即让 token 失效；token 不存在或已过期时是空操作。"""
    if token is not None:
        tokens.pop(token, None)


def get_current_user(
    x_token: Optional[str] = Header(default=None, alias="X-Token"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> CurrentUser:
    token = _extract_token(x_token, credentials)
    if token is None:
        raise unauthorized("Not authenticated")
    username = get_token_user(token)
    if username is None:
        raise unauthorized("Invalid or expired token")
    return CurrentUser(username=username)


def get_user_role(username: str) -> str:
    """用户与角色都来自 users 表；查不到的用户一律视为 viewer（默认拒绝）。"""
    with SessionLocal() as db:
        row = db.query(UserDB).filter_by(username=username).first()
        return row.role if row is not None else DEFAULT_ROLE


def require_admin(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """已认证但角色不是 admin 时返回 403，而不是 401。"""
    if get_user_role(current_user.username) != ADMIN_ROLE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return current_user


get_current_user_from_header = get_current_user



