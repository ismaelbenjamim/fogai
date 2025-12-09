"""
fogai - Fast and efficient AI anonymization framework for data protection

A lightweight, Python-based AI framework specifically designed for anonymizing
sensitive data in mental health applications.
"""

__version__ = "0.1.0"
__author__ = "fogai Team"

# Core imports
from fogai.core.config import FogaiConfig
from fogai.core.exceptions import FogaiError, ModelLoadError, ProcessingError

# Main API
from fogai.processors.anonymizer import Anonymizer
from fogai.processors.masker import Masker
from fogai.models.ner import NERModel
from fogai.models.asr import ASRModel

# Utils
from fogai.utils.timing import Timer
from fogai.utils.logger import get_logger

__all__ = [
    # Version
    "__version__",
    
    # Core
    "FogaiConfig",
    "FogaiError",
    "ModelLoadError",
    "ProcessingError",
    
    # Main API
    "Anonymizer",
    "Masker",
    "NERModel",
    "ASRModel",
    
    # Utils
    "Timer",
    "get_logger",
]

