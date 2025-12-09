"""Timing utilities for fogai framework."""

import time
from contextlib import contextmanager
from typing import Optional
from fogai.utils.logger import get_logger


class Timer:
    """Timer utility for measuring execution time.
    
    Can be used as a context manager or decorator.
    """
    
    def __init__(self, name: Optional[str] = None, verbose: bool = True):
        """Initialize timer.
        
        Args:
            name: Name for the timer (for logging).
            verbose: Whether to log timing information.
        """
        self.name = name or "Timer"
        self.verbose = verbose
        self.logger = get_logger("Timer")
        self.start_time: Optional[float] = None
        self.elapsed: Optional[float] = None
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
    
    def start(self) -> None:
        """Start the timer."""
        self.start_time = time.time()
    
    def stop(self) -> float:
        """Stop the timer and return elapsed time.
        
        Returns:
            Elapsed time in seconds.
        """
        if self.start_time is None:
            raise ValueError("Timer not started")
        
        self.elapsed = time.time() - self.start_time
        
        if self.verbose:
            self.logger.info(f"[TEMPO] {self.name}: {self.elapsed:.3f}s")
        
        return self.elapsed
    
    @contextmanager
    def measure(self, name: Optional[str] = None):
        """Context manager for measuring time.
        
        Args:
            name: Optional name override.
            
        Yields:
            Timer instance.
        """
        timer_name = name or self.name
        start = time.time()
        yield self
        elapsed = time.time() - start
        if self.verbose:
            self.logger.info(f"[TEMPO] {timer_name}: {elapsed:.3f}s")


def timeit(func):
    """Decorator for timing function execution."""
    def wrapper(*args, **kwargs):
        timer = Timer(name=func.__name__)
        timer.start()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            timer.stop()
    return wrapper

