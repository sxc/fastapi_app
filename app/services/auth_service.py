import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

DEMO_USERS: dict[str, str] = {"admin": "secret"}
TOKEN_TTL_SECONDS = 3600

ADMIN_ROLE = "admin"
DEFAULT_ROLE = "viewer"
USER_ROLES: dict[str, str] = {"admin": ADMIN_ROLE}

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


def authenticate_user(username: str, password: str) -> bool:
    expected_password = DEMO_USERS.get(username)
    if expected_password is None:
        return False
    return secrets.compare_digest(password.encode("utf-8"), expected_password.encode("utf-8"))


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


def get_current_user(
    x_token: Optional[str] = Header(default=None, alias="X-Token"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> CurrentUser:
    token = x_token
    if token is None and credentials is not None and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    if token is None:
        raise unauthorized("Not authenticated")
    username = get_token_user(token)
    if username is None:
        raise unauthorized("Invalid or expired token")
    return CurrentUser(username=username)


def get_user_role(username: str) -> str:
    """未配置角色的用户一律视为 viewer：默认拒绝，别让漏配意外拿到 admin。"""
    return USER_ROLES.get(username, DEFAULT_ROLE)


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



