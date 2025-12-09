"""Text rewriter processor for fogai framework."""

import subprocess
from typing import Optional
from fogai.core.base import BaseProcessor
from fogai.core.config import FogaiConfig
from fogai.core.exceptions import ProcessingError
from fogai.utils.logger import get_logger


class Rewriter(BaseProcessor):
    """Text rewriter using external LLM (Ollama).
    
    Rewrites masked text to natural, anonymized text.
    """
    
    def __init__(self, config: Optional[FogaiConfig] = None):
        """Initialize rewriter.
        
        Args:
            config: Configuration object. If None, uses default config.
        """
        super().__init__(config)
        
        if not self.config.ollama_path:
            self.logger.warning("Ollama path not configured. Rewriting will not work.")
    
    def rewrite(self, masked_text: str, model: Optional[str] = None) -> str:
        """Rewrite masked text using LLM.
        
        Args:
            masked_text: Text with masked entities.
            model: LLM model name. If None, uses config default.
            
        Returns:
            Rewritten text.
        """
        if not self.config.ollama_path:
            raise ProcessingError("Ollama path not configured")
        
        model = model or self.config.rewrite_model
        prompt = f"""
Reescreva o texto abaixo de forma NATURAL e ANÔNIMA,
sem revelar informações pessoais, mantendo o significado:

{masked_text}
"""
        try:
            result = subprocess.run(
                [self.config.ollama_path, "run", model],
                input=prompt.encode(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=300  # 5 minutes timeout
            )
            
            if result.returncode != 0:
                error_msg = result.stderr.decode().strip()
                raise ProcessingError(f"Ollama rewrite failed: {error_msg}")
            
            return result.stdout.decode().strip()
            
        except subprocess.TimeoutExpired:
            raise ProcessingError("Ollama rewrite timed out")
        except Exception as e:
            raise ProcessingError(f"Failed to rewrite text: {str(e)}") from e
    
    def process(self, masked_text: str, model: Optional[str] = None) -> str:
        """Process and rewrite text.
        
        Args:
            masked_text: Text with masked entities.
            model: LLM model name. If None, uses config default.
            
        Returns:
            Rewritten text.
        """
        return self.rewrite(masked_text, model)

