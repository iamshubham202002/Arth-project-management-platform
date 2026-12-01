from datetime import datetime, timezone
import logging

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import ExpiredSignatureError, InvalidTokenError
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.database.connection import get_db
from app.models.revoked_token import RevokedToken
from app.models.user import User
from app.schemas.auth import AuthTokenResponse, LoginRequest, RegisterRequest, UserResponse

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


def register_user(db: Session, payload: RegisterRequest) -> User:
    """Register a new user with a securely hashed password."""
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise ConflictError("A user with this email already exists")

    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("Registered new user id=%s email=%s", user.id, user.email)
    return user


def authenticate_user(db: Session, payload: LoginRequest) -> AuthTokenResponse:
    """Validate credentials and issue a signed JWT access token."""
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid email or password")

    token_data = create_access_token(user_id=user.id, email=user.email)
    logger.info("User authenticated id=%s", user.id)
    return AuthTokenResponse(
        access_token=token_data["access_token"],
        token_type=token_data["token_type"],
        expires_in=token_data["expires_in"],
        user=UserResponse.model_validate(user),
    )


def revoke_token(db: Session, token: str) -> None:
    """Revoke a JWT access token server-side by storing its jti until expiration."""
    try:
        payload = decode_access_token(token)
    except ExpiredSignatureError:
        # Expired tokens are already invalid; treat logout as idempotent.
        return
    except InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token") from exc

    jti = payload.get("jti")
    exp = payload.get("exp")
    if not jti or not exp:
        raise AuthenticationError("Invalid authentication token claims")

    already_revoked = db.query(RevokedToken).filter(RevokedToken.jti == jti).first()
    if already_revoked is not None:
        return

    revoked = RevokedToken(
        jti=jti,
        expires_at=datetime.fromtimestamp(int(exp), tz=timezone.utc),
    )
    db.add(revoked)
    db.commit()
    logger.info("Revoked token jti=%s", jti)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Reusable FastAPI dependency that validates JWT and returns the authenticated User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Authentication credentials were not provided")

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except ExpiredSignatureError as exc:
        raise AuthenticationError("Authentication token has expired") from exc
    except InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token") from exc

    jti = payload.get("jti")
    if jti:
        revoked = db.query(RevokedToken.id).filter(RevokedToken.jti == jti).first()
        if revoked is not None:
            raise AuthenticationError("Authentication token has been revoked")

    user_id_raw = payload.get("sub")
    try:
        user_id = int(user_id_raw)
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid token subject") from exc

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise AuthenticationError("Authenticated user no longer exists")

    return user
