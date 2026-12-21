class BusinessError(Exception):
    """A business rule violation with a client-safe message."""


class NotFoundError(BusinessError):
    """The requested record does not exist."""


class ConflictError(BusinessError):
    """The operation conflicts with existing data."""


class InvalidUpstreamResponse(BusinessError):
    pass


class ServiceUnavailable(BusinessError):
    pass


class UpstreamTimeout(BusinessError):
    pass
