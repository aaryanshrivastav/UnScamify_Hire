from abc import ABC, abstractmethod
from typing import Any
from .schemas import ValidationResult

class BaseValidator(ABC):
    """
    Abstract Base Class for all validators in the fraud platform.
    """
    
    @abstractmethod
    def validate(self, value: Any) -> ValidationResult:
        """
        Perform validation and return a structured Result.
        """
        pass

    def name(self) -> str:
        return self.__class__.__name__
    
    def fail(self, message: str, score: float = 0.0) -> ValidationResult:
        return ValidationResult(is_pass=False, quality_score=score, error_message=message)

    def success(self, cleaned_value: Any, score: float = 1.0, flags: list = None) -> ValidationResult:
        return ValidationResult(
            is_pass=True, 
            quality_score=score, 
            cleaned_value=cleaned_value, 
            flags=flags or []
        )
