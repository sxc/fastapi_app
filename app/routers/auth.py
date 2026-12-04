from fastapi import APIRouter, Depends

from app.auth import (
    CurrentUser,
    LoginRequest,
    TokenResponse,
    authenticate_user,
    create_token,
    get_current_user,
    unauthorized,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest) -> TokenResponse:
    if not authenticate_user(data.username, data.password):
        raise unauthorized("Invalid username or password")
    return TokenResponse(access_token=create_token(data.username))


@router.get("/me", response_model=CurrentUser)
def read_current_user(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    return current_user
