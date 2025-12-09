"""Configuration management for fogai framework."""

import os
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from pathlib import Path


@dataclass
class FogaiConfig:
    """Main configuration class for fogai framework.
    
    This class holds all configuration parameters for the framework,
    following the pattern of frameworks like Hugging Face Transformers.
    """
    
    ner_model_name: str = "marquesafonso/bertimbau-large-ner-selective"
    asr_model_name: str = "large-v3"
    asr_device: str = "cuda"
    asr_compute_type: str = "float16"
    
    # External tools
    ollama_path: Optional[str] = None
    
    # Processing settings
    enable_rewrite: bool = False
    rewrite_model: str = "phi3:mini"
    
    # NER settings
    ner_max_length: int = 512  # Maximum sequence length for NER model
    ner_chunk_overlap: int = 50  # Overlap between chunks to avoid missing entities at boundaries
    
    # ASR settings
    beam_size: int = 10
    vad_filter: bool = True
    vad_min_silence_duration_ms: int = 300
    vad_threshold: float = 0.1
    
    # Logging settings
    verbose: bool = True
    log_level: str = "INFO"
    
    # Custom patterns
    custom_patterns: Dict[str, str] = field(default_factory=dict)
    
    def __post_init__(self):
        """Post-initialization setup."""
        # Auto-detect Ollama path if not provided
        if self.ollama_path is None:
            default_ollama = r"C:\Users\pichau\AppData\Local\Programs\Ollama\ollama.exe"
            if os.path.exists(default_ollama):
                self.ollama_path = default_ollama
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> "FogaiConfig":
        """Create config from dictionary."""
        return cls(**config_dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return {
            "ner_model_name": self.ner_model_name,
            "asr_model_name": self.asr_model_name,
            "asr_device": self.asr_device,
            "asr_compute_type": self.asr_compute_type,
            "ollama_path": self.ollama_path,
            "enable_rewrite": self.enable_rewrite,
            "rewrite_model": self.rewrite_model,
            "beam_size": self.beam_size,
            "vad_filter": self.vad_filter,
            "vad_min_silence_duration_ms": self.vad_min_silence_duration_ms,
            "vad_threshold": self.vad_threshold,
            "ner_max_length": self.ner_max_length,
            "ner_chunk_overlap": self.ner_chunk_overlap,
            "verbose": self.verbose,
            "log_level": self.log_level,
            "custom_patterns": self.custom_patterns,
        }

