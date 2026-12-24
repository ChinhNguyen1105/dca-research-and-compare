from typing import Any


class AppException(Exception):
    """
    Base exception for application-level errors.

    Attributes:
        message: Human-readable error message.
        status_code: HTTP status code.
        error_code: Stable application error identifier.
        details: Optional additional error information.
    """

    status_code = 500
    error_code = "INTERNAL_SERVER_ERROR"

    def __init__(
        self,
        message: str = "An unexpected application error occurred.",
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)

        self.message = message
        self.status_code = (
            status_code if status_code is not None else self.status_code
        )
        self.error_code = error_code or self.error_code
        self.details = details


class ResourceNotFoundError(AppException):
    """Raised when a requested resource does not exist."""

    status_code = 404
    error_code = "RESOURCE_NOT_FOUND"

    def __init__(
        self,
        resource: str = "Resource",
        resource_id: Any = None,
        *,
        message: str | None = None,
    ) -> None:
        if message is None:
            message = (
                f"{resource} with ID '{resource_id}' was not found."
                if resource_id is not None
                else f"{resource} was not found."
            )

        super().__init__(
            message,
            details={
                "resource": resource,
                "resource_id": resource_id,
            },
        )


class ResourceConflictError(AppException):
    """Raised when an operation conflicts with the current resource state."""

    status_code = 409
    error_code = "RESOURCE_CONFLICT"


class BusinessRuleError(AppException):
    """Raised when a business rule is violated."""

    status_code = 422
    error_code = "BUSINESS_RULE_VIOLATION"


class TaskNotFoundError(ResourceNotFoundError):
    """Raised when a background task cannot be found."""

    error_code = "TASK_NOT_FOUND"

    def __init__(self, task_id: str) -> None:
        super().__init__(
            resource="Task",
            resource_id=task_id,
        )
        self.error_code = "TASK_NOT_FOUND"


class TaskCancellationError(ResourceConflictError):
    """Raised when a task cannot be cancelled in its current state."""

    error_code = "TASK_CANCELLATION_NOT_ALLOWED"


class StorageError(AppException):
    """Raised when a storage operation fails."""

    status_code = 500
    error_code = "STORAGE_ERROR"
