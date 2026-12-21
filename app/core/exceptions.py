class BusinessError(Exception):
    """A business rule violation with a client-safe message."""


class NotFoundError(BusinessError):
    """The requested record does not exist."""
