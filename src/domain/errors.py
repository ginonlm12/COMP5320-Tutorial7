"""Service errors. Each carries the HTTP status the API layer returns."""


class NotificationError(Exception):
    """Raised by a notifier when a message cannot be delivered."""


class ServiceError(Exception):
    status_code = 500


class ForbiddenError(ServiceError):
    status_code = 403


class NotFoundError(ServiceError):
    status_code = 404


class ConflictError(ServiceError):
    status_code = 409
