from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError
from app.core.responses import success_response
from app.database.connection import get_db
from app.models.user import User
from app.schemas.auth import AuthTokenResponse, LoginRequest, RegisterRequest, UserResponse
from app.schemas.common import ApiResponse
from app.services.auth_service import (
    authenticate_user,
    bearer_scheme,
    get_current_user,
    register_user,
    revoke_token,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[UserResponse],
    summary="Register a new user account",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user = register_user(db, payload)
    return success_response(
        data=UserResponse.model_validate(user),
        message="User registered successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[AuthTokenResponse],
    summary="Authenticate user and issue JWT access token",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    token_response = authenticate_user(db, payload)
    return success_response(
        data=token_response,
        message="Login successful",
        status_code=status.HTTP_200_OK,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[None],
    summary="Revoke the active JWT access token",
)
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise AuthenticationError("Authentication credentials were not provided")
    revoke_token(db, credentials.credentials)
    return success_response(
        data={"user_id": current_user.id},
        message="Logged out successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[UserResponse],
    summary="Get the currently authenticated user's profile",
)
def get_me(current_user: User = Depends(get_current_user)):
    return success_response(
        data=UserResponse.model_validate(current_user),
        message="Authenticated user retrieved",
        status_code=status.HTTP_200_OK,
    )
