"""Custom exceptions for fogai framework."""


class FogaiError(Exception):
    """Base exception for all fogai errors."""
    pass


class ModelLoadError(FogaiError):
    """Raised when a model fails to load."""
    pass


class ProcessingError(FogaiError):
    """Raised when processing fails."""
    pass


class ConfigurationError(FogaiError):
    """Raised when configuration is invalid."""
    pass


class StorageError(FogaiError):
    """Raised when storage operations fail."""
    pass

