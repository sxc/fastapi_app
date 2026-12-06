from typing import Optional

from fastapi import APIRouter, Depends

from app.auth import (
    CurrentUser,
    LoginRequest,
    TokenResponse,
    authenticate_user,
    create_token,
    get_current_user,
    get_request_token,
    revoke_token,
    unauthorized,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest) -> TokenResponse:
    if not authenticate_user(data.username, data.password):
        raise unauthorized("Invalid username or password")
    return TokenResponse(access_token=create_token(data.username))


@router.post("/logout")
def logout(
    token: Optional[str] = Depends(get_request_token),
    _current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    """吊销当前请求的 token；此后该 token 立即返回 401。"""
    revoke_token(token)
    return {"message": "Logged out"}


@router.get("/me", response_model=CurrentUser)
def read_current_user(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    return current_user
