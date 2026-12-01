import logging
from typing import Any, Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.authorization.authorization_errors import AuthorizationDeniedError
from app.core.responses import error_response

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception with explicit HTTP status code and safe client message."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details


class AuthenticationError(AppException):
    def __init__(self, message: str = "Authentication required or invalid") -> None:
        super().__init__(message=message, status_code=status.HTTP_401_UNAUTHORIZED)


class ResourceNotFoundError(AppException):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message=message, status_code=status.HTTP_404_NOT_FOUND)


class ConflictError(AppException):
    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message=message, status_code=status.HTTP_409_CONFLICT)


class BusinessValidationError(AppException):
    def __init__(
        self,
        message: str = "Validation failed",
        details: Optional[Any] = None,
        status_code: int = 422,
    ) -> None:
        super().__init__(message=message, status_code=status_code, details=details)


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers on the FastAPI app."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_: Request, exc: AppException):
        logger.warning("Application error (%s): %s", exc.status_code, exc.message)
        return error_response(
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
        )

    @app.exception_handler(AuthorizationDeniedError)
    async def handle_authorization_denied(_: Request, exc: AuthorizationDeniedError):
        logger.warning(
            "PBAC denied (policy=%s, status=%s): %s",
            exc.policy_name,
            exc.status_code,
            exc.message,
        )
        return error_response(
            message=exc.message,
            status_code=exc.status_code,
            details={"policy": exc.policy_name, **(exc.details or {})},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(_: Request, exc: RequestValidationError):
        formatted_errors = [
            {
                "field": ".".join(str(loc) for loc in err["loc"] if loc != "body"),
                "message": err["msg"],
            }
            for err in exc.errors()
        ]
        logger.info("Request validation failed: %s", formatted_errors)
        return error_response(
            message="Input validation failed",
            status_code=422,
            details=formatted_errors,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_: Request, exc: StarletteHTTPException):
        return error_response(
            message=str(exc.detail),
            status_code=exc.status_code,
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_: Request, exc: IntegrityError):
        logger.error("Database integrity error: %s", exc, exc_info=True)
        return error_response(
            message="A database constraint was violated",
            status_code=status.HTTP_409_CONFLICT,
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(_: Request, exc: SQLAlchemyError):
        logger.error("Database error: %s", exc, exc_info=True)
        return error_response(
            message="A database error occurred while processing your request",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception):
        logger.exception("Unhandled server exception: %s", exc)
        return error_response(
            message="An unexpected internal server error occurred",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
