from typing import Any, Optional


class AuthorizationDeniedError(Exception):
    """Raised by the centralized PBAC engine when a policy denies an operation."""

    def __init__(
        self,
        message: str,
        policy_name: str,
        status_code: int = 403,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.policy_name = policy_name
        self.status_code = status_code
        self.details = details
