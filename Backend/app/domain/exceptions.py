"""Domain exceptions — pure Python, no framework imports."""


class DomainError(Exception):
    """Base domain error."""

    def __init__(self, message: str = "A domain error occurred"):
        self.message = message
        super().__init__(self.message)


class NotFoundError(DomainError):
    """Entity not found."""

    def __init__(self, entity: str, identifier: object = None):
        detail = f"{entity} not found"
        if identifier is not None:
            detail = f"{entity} with id '{identifier}' not found"
        super().__init__(detail)


class ConflictError(DomainError):
    """Business rule conflict (duplicate, already exists, etc.)."""

    def __init__(self, message: str = "Conflict"):
        super().__init__(message)


class AuthorizationError(DomainError):
    """Caller lacks permission."""

    def __init__(self, message: str = "Not authorized"):
        super().__init__(message)


class ForbiddenError(DomainError):
    """Authenticated but access denied (e.g. locked account)."""

    def __init__(self, message: str = "Forbidden"):
        super().__init__(message)


class ValidationError(DomainError):
    """Input validation failure."""

    def __init__(self, message: str = "Validation error"):
        super().__init__(message)
