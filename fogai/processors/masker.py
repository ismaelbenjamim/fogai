"""Masking processor for fogai framework."""

import re
import time
from typing import Tuple, List, Dict, Any, Optional
from fogai.core.base import BaseProcessor
from fogai.core.config import FogaiConfig
from fogai.models.ner import NERModel
from fogai.models.patterns import PIIPatterns
from fogai.utils.logger import get_logger


class Masker(BaseProcessor):
    """Masking processor for PII detection and masking.
    
    Combines NER and regex-based pattern matching to detect
    and mask personally identifiable information.
    """
    
    def __init__(
        self,
        ner_model: Optional[NERModel] = None,
        patterns: Optional[PIIPatterns] = None,
        config: Optional[FogaiConfig] = None
    ):
        """Initialize masker.
        
        Args:
            ner_model: NER model instance. If None, creates new one.
            patterns: PII patterns instance. If None, creates default.
            config: Configuration object. If None, uses default config.
        """
        super().__init__(config)
        self.ner_model = ner_model or NERModel(config=self.config)
        self.patterns = patterns or PIIPatterns(
            custom_patterns=self.config.custom_patterns
        )
    
    def apply_regex_masking(self, text: str) -> Tuple[str, int]:
        """Apply regex-based masking to text.
        
        Args:
            text: Input text to mask.
            
        Returns:
            Tuple of (masked_text, pii_count).
        """
        masked = text
        pii_count = 0
        
        for label, pattern in self.patterns.get_all_patterns().items():
            found = re.findall(pattern, masked)
            pii_count += len(found)
            masked = re.sub(pattern, f"<{label}>", masked)
        
        return masked, pii_count
    
    def mask_entities(self, text: str) -> Tuple[str, List[Dict[str, Any]], int]:
        """Mask entities in text using NER and regex.
        
        Args:
            text: Input text to process.
            
        Returns:
            Tuple of (masked_text, ner_entities, regex_pii_count).
            ner_entities is a list of entity dictionaries with keys:
            - entity_group: Entity label/type
            - word: Detected entity text
            - start: Start position in original text
            - end: End position in original text
            - score: Confidence score (if available)
        """
        # NER detection
        start_ner = time.time()
        entities = self.ner_model.predict(text)
        elapsed_ner = time.time() - start_ner
        
        if self.config.verbose:
            self.logger.info(f"[TEMPO] Detecção NER: {elapsed_ner:.3f}s")
            self.logger.info(f"[DEBUG] NER retornou {len(entities)} entidades")
            if entities:
                self.logger.info(f"[DEBUG] Primeiras entidades: {entities[:3]}")
            else:
                # Log a sample of text to help debug
                sample_text = text[:200] if len(text) > 200 else text
                self.logger.warning(
                    f"[DEBUG] Nenhuma entidade detectada. "
                    f"Texto de exemplo: '{sample_text}...'"
                )
        
        masked = text
        ner_entities = []
        
        # Apply NER masks (process in reverse order to maintain correct positions)
        start_mask_ner = time.time()
        
        if not entities:
            if self.config.verbose:
                self.logger.warning("[DEBUG] Nenhuma entidade retornada pelo modelo NER")
        
        for ent in sorted(entities, key=lambda e: e.get("start", 0), reverse=True):
            # Handle different label formats from different models
            # Some models use "entity_group", others use "label"
            entity_label = ent.get("entity_group") or ent.get("label") or ent.get("entity", "")
            
            # Store entity information
            entity_info = {
                "entity": entity_label,
                "entity_group": entity_label,
                "word": ent.get("word", ent.get("text", "")),
                "start": int(ent.get("start", 0)),
                "end": int(ent.get("end", 0)),
            }
            if "score" in ent:
                # Convert to native Python float for JSON serialization
                score = ent["score"]
                entity_info["score"] = float(score) if score is not None else 0.0
            
            ner_entities.append(entity_info)
            
            # Apply mask - use entity_label for consistency
            masked = masked[:ent["start"]] + f"<{entity_label}>" + masked[ent["end"]:]
        
        elapsed_mask_ner = time.time() - start_mask_ner
        
        if self.config.verbose:
            self.logger.info(f"[TEMPO] Aplicação de máscaras NER: {elapsed_mask_ner:.3f}s")
        
        # Apply regex
        start_regex = time.time()
        masked, regex_found = self.apply_regex_masking(masked)
        elapsed_regex = time.time() - start_regex
        
        if self.config.verbose:
            self.logger.info(f"[TEMPO] Aplicação de regex: {elapsed_regex:.3f}s")
        
        return masked, ner_entities, regex_found
    
    def process(self, text: str) -> Dict[str, Any]:
        """Process text and return masking results.
        
        Args:
            text: Input text to process.
            
        Returns:
            Dictionary with masking results.
        """
        masked, ner_entities, regex_pii_count = self.mask_entities(text)
        
        return {
            "masked_text": masked,
            "ner_entities": ner_entities,
            "regex_pii_count": regex_pii_count,
            "total_pii": len(ner_entities) + regex_pii_count
        }

