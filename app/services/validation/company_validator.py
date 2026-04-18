import re
from .base import BaseValidator
from .schemas import ValidationResult

class CompanyValidator(BaseValidator):
    def validate(self, value: str) -> ValidationResult:
        if not value:
            return self.success(None, score=0.0, flags=["MISSING_COMPANY"])
            
        cleaned = value.strip()
        flags = []
        score = 1.0
        
        # 1. Normalizing (lowercasing, removing extra spaces)
        normalized = cleaned.lower()
        
        # 2. Generic name detection
        generic_keywords = {"company", "startup", "inc", "llc", "ltd", "corp", "limited", "private"}
        # Check if the words in the name are almost entirely generic
        words = set(re.findall(r"\w+", normalized))
        if words.issubset(generic_keywords):
            flags.append("GENERIC_COMPANY_NAME")
            score -= 0.6
            
        # 3. Too short check
        if len(normalized) < 2:
            return self.fail("Company name too short to be valid")
            
        # 4. Check for legal suffixes for internal normalization but keep original
        # This helps in identifying "Apple Inc" vs "Apple"
        if not re.search(r"\b(inc|llc|ltd|corp|plc)\b", normalized):
            flags.append("MISSING_LEGAL_SUFFIX")
            # We don't penalize heavily, just flag for interest
            score -= 0.05
            
        return self.success(cleaned, score=max(0.1, score), flags=flags)
