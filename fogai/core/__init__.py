"""Core module for fogai framework."""

from fogai.core.config import FogaiConfig
from fogai.core.exceptions import FogaiError, ModelLoadError, ProcessingError
from fogai.core.base import BaseProcessor, BaseModel

__all__ = [
    "FogaiConfig",
    "FogaiError",
    "ModelLoadError",
    "ProcessingError",
    "BaseProcessor",
    "BaseModel",
]

