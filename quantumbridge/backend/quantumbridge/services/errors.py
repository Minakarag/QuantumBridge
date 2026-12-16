class ServiceError(Exception):
    """Base class for expected, user-facing errors."""


class NotFoundError(ServiceError):
    pass


class ConflictError(ServiceError):
    pass


class ValidationFailed(ServiceError):
    def __init__(self, message: str, details: list | None = None):
        super().__init__(message)
        self.details = details or []
