"""
Base Agent class for the .NET to Java Migrator.
All agents inherit from this class.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Callable
import asyncio
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)


class BaseAgent(ABC):
    """
    Abstract base class for all migration agents.
    
    Provides common functionality:
    - LLM interaction through LLMService
    - Progress reporting
    - State management
    - Logging
    """
    
    def __init__(self, llm_service, name: str = "BaseAgent"):
        """
        Initialize the base agent.
        
        Args:
            llm_service: Instance of LLMService for LLM interactions
            name: Human-readable name for this agent
        """
        self.llm_service = llm_service
        self.name = name
        self.logger = logging.getLogger(name)
        self._progress = 0.0
        self._status = "idle"
        self._progress_callbacks: list[Callable] = []
    
    @property
    def progress(self) -> float:
        """Get current progress (0.0 to 1.0)."""
        return self._progress
    
    @property
    def status(self) -> str:
        """Get current status message."""
        return self._status
    
    def update_progress(self, progress: float, status: str = None):
        """
        Update agent progress and notify callbacks.
        
        Args:
            progress: Progress value between 0.0 and 1.0
            status: Optional status message
        """
        self._progress = min(max(progress, 0.0), 1.0)
        if status:
            self._status = status
        
        self.logger.info(f"[{self.name}] Progress: {self._progress:.0%} - {self._status}")
        
        # Notify callbacks
        for callback in self._progress_callbacks:
            try:
                callback(self.name, self._progress, self._status)
            except Exception as e:
                self.logger.error(f"Progress callback error: {e}")
    
    def on_progress(self, callback: Callable):
        """
        Register a progress callback.
        
        Args:
            callback: Function(agent_name, progress, status)
        """
        self._progress_callbacks.append(callback)
    
    async def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate a response using the LLM service.
        
        Args:
            prompt: The prompt to send to the LLM
            **kwargs: Additional arguments for the LLM
            
        Returns:
            The generated response text
        """
        return await self.llm_service.generate(prompt, **kwargs)
    
    async def generate_json(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Generate a JSON response using the LLM service.
        
        Args:
            prompt: The prompt to send to the LLM
            **kwargs: Additional arguments for the LLM
            
        Returns:
            The parsed JSON response
        """
        return await self.llm_service.generate_json(prompt, **kwargs)
    
    @abstractmethod
    async def run(self, *args, **kwargs) -> Dict[str, Any]:
        """
        Execute the agent's main task.
        
        Must be implemented by subclasses.
        
        Returns:
            A dictionary containing the agent's output
        """
        pass
    
    def log_info(self, message: str):
        """Log an info message."""
        self.logger.info(f"[{self.name}] {message}")
    
    def log_error(self, message: str):
        """Log an error message."""
        self.logger.error(f"[{self.name}] {message}")
    
    def log_warning(self, message: str):
        """Log a warning message."""
        self.logger.warning(f"[{self.name}] {message}")
