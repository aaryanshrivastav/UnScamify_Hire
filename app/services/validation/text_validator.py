import re
from .base import BaseValidator
from .schemas import ValidationResult

class TextValidator(BaseValidator):
    def __init__(self, min_length: int = 50, field_name: str = "text"):
        self.min_length = min_length
        self.field_name = field_name

    def validate(self, value: str) -> ValidationResult:
        if not value:
            return self.success(None, score=0.0, flags=[f"MISSING_{self.field_name.upper()}"])
        
        cleaned = value.strip()
        length = len(cleaned)
        flags = []
        score = 1.0
        
        # 1. Length check (Soft fail)
        if length < self.min_length:
            flags.append("SHORT_TEXT")
            score -= 0.4
            
        # 2. Gibberish/Repetition detection (Simple heuristic)
        # e.g. "aaaaa bbbbb ccccc"
        if re.search(r"(\w)\1{4,}", cleaned):
            flags.append("CHARACTER_REPETITION_SPAM")
            score -= 0.5
            
        # 3. Excessive special characters
        special_count = len(re.sub(r'[\w\s]', '', cleaned))
        if special_count / max(1, length) > 0.3:
            flags.append("EXCESSIVE_SPECIAL_CHARS")
            score -= 0.3
            
        return self.success(cleaned, score=max(0.1, score), flags=flags)
