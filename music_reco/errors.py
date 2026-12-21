"""Domain errors for the music recommendation platform."""


class MusicRecoError(Exception):
    """Base error."""


class ValidationError(MusicRecoError, ValueError):
    """Raised when input data fails validation."""


class NotFoundError(MusicRecoError, KeyError):
    """Raised when a requested entity does not exist."""


class DuplicateError(MusicRecoError, ValueError):
    """Raised when creating an entity whose id already exists."""


class EmptyCatalogError(MusicRecoError):
    """Raised when an operation needs tracks but the catalog is empty."""
