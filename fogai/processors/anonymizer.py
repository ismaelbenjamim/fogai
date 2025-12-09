"""Main anonymizer processor for fogai framework."""

import time
import threading
from typing import Dict, Any, Optional, List, Iterator, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from fogai.core.base import BaseProcessor
from fogai.core.config import FogaiConfig
from fogai.processors.masker import Masker
from fogai.processors.rewriter import Rewriter
from fogai.utils.logger import get_logger


class Anonymizer(BaseProcessor):
    """Main anonymizer class - primary API for fogai framework.
    
    This is the main entry point for users, following the pattern
    of frameworks like Hugging Face Transformers where a single
    class provides the primary interface.
    """
    
    def __init__(
        self,
        config: Optional[FogaiConfig] = None,
        masker: Optional[Masker] = None,
        rewriter: Optional[Rewriter] = None
    ):
        """Initialize anonymizer.
        
        Args:
            config: Configuration object. If None, uses default config.
            masker: Masker instance. If None, creates new one.
            rewriter: Rewriter instance. If None, creates new one if enabled.
        """
        super().__init__(config)
        self.masker = masker or Masker(config=self.config)
        self.rewriter = rewriter or (Rewriter(config=self.config) if self.config.enable_rewrite else None)
    
    def anonymize(self, text: str) -> Dict[str, Any]:
        """Anonymize text.
        
        Args:
            text: Input text to anonymize.
            
        Returns:
            Dictionary with complete anonymization results including:
            - original: Original input text
            - masked: Text with masked entities
            - final: Final rewritten text (if rewrite enabled)
            - entities_ner: List of NER entities detected
            - regex_pii_count: Number of PIIs detected via regex
            - pii_count_total: Total PII count
            - processing_time: Total processing time in seconds
            - metadata: Additional metadata for observability
        """
        start = time.time()
        
        if self.config.verbose:
            self.logger.info("[INÍCIO] Processamento de anonimização iniciado...")
        
        # Mask entities
        masking_result = self.masker.process(text)
        masked = masking_result["masked_text"]
        ner_entities = masking_result["ner_entities"]
        regex_pii_count = masking_result["regex_pii_count"]
        total_pii = masking_result["total_pii"]
        
        # Rewrite if enabled
        rewritten = None
        rewrite_time = None
        if self.config.enable_rewrite and self.rewriter:
            start_rewrite = time.time()
            rewritten = self.rewriter.rewrite(masked)
            rewrite_time = time.time() - start_rewrite
        
        elapsed = time.time() - start
        
        if self.config.verbose:
            self.logger.info(f"[LOG] ENTIDADES NER DETECTADAS: {ner_entities}")
            self.logger.info(f"[LOG] TOTAL DE PII VIA REGEX: {regex_pii_count}")
            self.logger.info(f"[TEMPO] TEMPO TOTAL: {elapsed:.3f}s")
        
        # Return complete information for observability
        # The caller is responsible for persisting this data
        return {
            "original": text,
            "masked": masked,
            "final": rewritten,
            "entities_ner": ner_entities,
            "regex_pii_count": regex_pii_count,
            "pii_count_total": total_pii,
            "processing_time": elapsed,
            "metadata": {
                "rewrite_enabled": self.config.enable_rewrite,
                "rewrite_time": rewrite_time,
                "config": {
                    "ner_model": self.config.ner_model_name,
                    "asr_model": self.config.asr_model_name,
                }
            }
        }
    
    def anonymize_audio(
        self, 
        audio_path: str, 
        asr_model: Optional[Any] = None,
        asr_lock: Optional[threading.Lock] = None
    ) -> Dict[str, Any]:
        """Anonymize audio file (transcribe + anonymize).
        
        Args:
            audio_path: Path to audio file.
            asr_model: Optional shared ASRModel instance for batch processing.
            asr_lock: Optional lock for thread-safe ASR model usage.
            
        Returns:
            Dictionary with anonymization results including transcription metadata.
        """
        from fogai.models.asr import ASRModel
        
        start_total = time.time()
        
        if self.config.verbose:
            self.logger.info("[INFO] Transcrevendo áudio offline com Whisper...")
        
        # Transcribe - use shared model if provided, otherwise create new one
        if asr_model is not None:
            # Use shared model with lock for thread-safety
            if asr_lock:
                with asr_lock:
                    text = asr_model.transcribe(audio_path)
            else:
                text = asr_model.transcribe(audio_path)
        else:
            # Create new model instance (single audio processing)
            asr_model_instance = ASRModel(config=self.config)
            text = asr_model_instance.transcribe(audio_path)
        
        if self.config.verbose:
            self.logger.info(f"[INFO] Transcrição: {text}")
        
        # Anonymize
        result = self.anonymize(text)
        
        elapsed_total = time.time() - start_total
        
        # Add audio-specific metadata
        result["metadata"]["audio_path"] = audio_path
        result["metadata"]["transcription_time"] = elapsed_total - result["processing_time"]
        result["metadata"]["total_time"] = elapsed_total
        
        if self.config.verbose:
            self.logger.info(
                f"[TEMPO] TEMPO TOTAL DO PROCESSO (transcrição + anonimização): "
                f"{elapsed_total:.3f}s"
            )
        
        return result
    
    def anonymize_audio_batch(
        self, 
        audio_paths: List[str], 
        max_workers: Optional[int] = None
    ) -> Iterator[Tuple[str, Dict[str, Any]]]:
        """Anonymize multiple audio files in parallel.
        
        This method processes multiple audio files concurrently and yields results
        as soon as each audio is processed, without waiting for all to complete.
        
        Uses a shared ASR model instance to avoid multiple model loads and potential
        deadlocks when loading models in parallel threads.
        
        Args:
            audio_paths: List of paths to audio files to process.
            max_workers: Maximum number of parallel workers. If None, uses default
                        ThreadPoolExecutor value (typically number of CPUs * 5).
        
        Yields:
            Tuple of (audio_path, result_dict) for each completed audio processing.
            Results are yielded as soon as each audio finishes processing.
        
        Example:
            >>> anonymizer = Anonymizer()
            >>> audio_files = ["audio1.m4a", "audio2.m4a", "audio3.m4a"]
            >>> for audio_path, result in anonymizer.anonymize_audio_batch(audio_files):
            ...     print(f"Processado {audio_path}: {result['metadata']['total_time']:.2f}s")
        """
        if not audio_paths:
            return
        
        from fogai.models.asr import ASRModel
        
        if self.config.verbose:
            self.logger.info(f"[INFO] Iniciando processamento paralelo de {len(audio_paths)} áudios...")
            self.logger.info("[INFO] Carregando modelo ASR compartilhado...")
        
        # Create shared ASR model instance and load it before starting threads
        # This prevents deadlocks from multiple threads trying to load the model simultaneously
        shared_asr_model = ASRModel(config=self.config)
        shared_asr_model.load()  # Load model in main thread
        
        # Create a lock for thread-safe access to the shared model
        asr_lock = threading.Lock()
        
        # Capture batch start time before starting threads
        batch_start_time = time.time()
        
        if self.config.verbose:
            self.logger.info("[INFO] Modelo ASR carregado. Iniciando processamento paralelo...")
        
        def process_single_audio(audio_path: str) -> Tuple[str, Dict[str, Any]]:
            """Process a single audio file and return (path, result)."""
            try:
                if self.config.verbose:
                    self.logger.info(f"[INFO] Processando: {audio_path}")
                
                # Capture individual processing start time
                audio_start_time = time.time()
                
                # Use shared model with lock for thread-safety
                result = self.anonymize_audio(
                    audio_path, 
                    asr_model=shared_asr_model, 
                    asr_lock=asr_lock
                )
                
                # Calculate time from batch start (not from individual audio start)
                audio_end_time = time.time()
                total_time_from_batch_start = audio_end_time - batch_start_time
                
                # Calculate individual processing times for metadata
                individual_processing_time = audio_end_time - audio_start_time
                transcription_time = result.get("metadata", {}).get("transcription_time", 0)
                anonymization_time = result.get("processing_time", 0)
                
                # Update metadata with correct timing
                result["metadata"]["total_time"] = total_time_from_batch_start
                result["metadata"]["individual_processing_time"] = individual_processing_time
                result["metadata"]["transcription_time"] = transcription_time
                result["metadata"]["anonymization_time"] = anonymization_time
                result["metadata"]["batch_start_time"] = batch_start_time
                result["metadata"]["audio_start_time"] = audio_start_time
                result["metadata"]["audio_end_time"] = audio_end_time
                
                if self.config.verbose:
                    self.logger.info(
                        f"[TEMPO] {audio_path}: "
                        f"{total_time_from_batch_start:.2f}s desde início do batch "
                        f"(processamento individual: {individual_processing_time:.2f}s)"
                    )
                
                return (audio_path, result)
            except Exception as e:
                if self.config.verbose:
                    self.logger.error(f"[ERRO] Erro ao processar {audio_path}: {str(e)}")
                # Return error result instead of raising
                return (audio_path, {
                    "error": str(e),
                    "audio_path": audio_path,
                    "success": False,
                    "metadata": {
                        "total_time": time.time() - batch_start_time,
                        "batch_start_time": batch_start_time
                    }
                })
        
        # Use ThreadPoolExecutor for parallel processing
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_audio = {
                executor.submit(process_single_audio, audio_path): audio_path 
                for audio_path in audio_paths
            }
            
            # Yield results as they complete (not waiting for all)
            for future in as_completed(future_to_audio):
                audio_path = future_to_audio[future]
                try:
                    result_path, result = future.result()
                    yield (result_path, result)
                except Exception as e:
                    if self.config.verbose:
                        self.logger.error(f"[ERRO] Erro inesperado ao processar {audio_path}: {str(e)}")
                    yield (audio_path, {
                        "error": str(e),
                        "audio_path": audio_path,
                        "success": False
                    })
    
    def process(self, text: str) -> Dict[str, Any]:
        """Alias for anonymize method.
        
        Args:
            text: Input text to anonymize.
            
        Returns:
            Dictionary with anonymization results.
        """
        return self.anonymize(text)

