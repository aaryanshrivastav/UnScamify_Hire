import re
from urllib.parse import urlparse
from .base import BaseValidator
from .schemas import ValidationResult

class URLValidator(BaseValidator):
    def validate(self, value: str) -> ValidationResult:
        if not value:
            return self.success(None, score=0.5, flags=["MISSING_URL"])
        
        try:
            parsed = urlparse(value)
            if not all([parsed.scheme, parsed.netloc]):
                return self.fail("Invalid URL format (missing scheme or netloc)")
            
            normalized_url = value.lower().strip()
            flags = []
            score = 1.0
            
            # 1. Detection of raw IP domains
            if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", parsed.netloc):
                flags.append("RAW_IP_IN_URL")
                score -= 0.3
                
            # 2. Punycode detection (often used for domain spoofing)
            if "xn--" in parsed.netloc:
                flags.append("PUNYCODE_DOMAIN")
                score -= 0.5
                
            return self.success(normalized_url, score=max(0.1, score), flags=flags)
            
        except Exception as e:
            return self.fail(f"URL parsing error: {str(e)}")
