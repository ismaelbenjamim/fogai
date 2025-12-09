"""Base classes for fogai framework components."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from fogai.core.config import FogaiConfig
from fogai.utils.logger import get_logger


class BaseModel(ABC):
    """Base class for all models in fogai.
    
    Follows the pattern of frameworks like Hugging Face and PyTorch,
    providing a consistent interface for all models.
    """
    
    def __init__(self, config: Optional[FogaiConfig] = None):
        """Initialize base model.
        
        Args:
            config: Configuration object. If None, uses default config.
        """
        self.config = config or FogaiConfig()
        self.logger = get_logger(self.__class__.__name__, level=self.config.log_level)
        self._model = None
        self._loaded = False
    
    @property
    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded
    
    @abstractmethod
    def load(self) -> None:
        """Load the model."""
        pass
    
    @abstractmethod
    def predict(self, *args, **kwargs) -> Any:
        """Run prediction/inference."""
        pass
    
    def __enter__(self):
        """Context manager entry."""
        if not self._loaded:
            self.load()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        pass


class BaseProcessor(ABC):
    """Base class for all processors in fogai.
    
    Provides a consistent interface for data processing operations.
    """
    
    def __init__(self, config: Optional[FogaiConfig] = None):
        """Initialize base processor.
        
        Args:
            config: Configuration object. If None, uses default config.
        """
        self.config = config or FogaiConfig()
        self.logger = get_logger(self.__class__.__name__, level=self.config.log_level)
    
    @abstractmethod
    def process(self, *args, **kwargs) -> Any:
        """Process input data."""
        pass

