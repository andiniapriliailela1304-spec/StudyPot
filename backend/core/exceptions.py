class ConflictError(ValueError):
    """A valid request conflicts with the current resource state."""


class ResourceNotFoundError(ValueError):
    """A requested resource does not exist."""
