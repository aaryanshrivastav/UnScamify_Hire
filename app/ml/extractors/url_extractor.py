import math
import re
from urllib.parse import urlparse
from collections import Counter
from typing import Dict, Any

class URLExtractor:
    """
    Deterministic feature extractor for URLs.
    Designed for fraud detection scoring and ML features.
    """
    
    # Common suspicious keywords in fraud/phishing URLs
    SUSPICIOUS_KEYWORDS = {
        "secure", "update", "login", "bank", "account", "verify", 
        "payment", "hr", "recruitment", "career", "job", "offer", 
        "win", "prize", "gift", "bonus", "portal", "staff"
    }
    
    # Common URL shorteners
    SHORTENERS = {"bit.ly", "goo.gl", "tinyurl.com", "t.co", "is.gd", "buff.ly"}

    def _calculate_entropy(self, text: str) -> float:
        """Calculates Shannon entropy of a string."""
        if not text:
            return 0.0
        counts = Counter(text)
        probs = [count / len(text) for count in counts.values()]
        return -sum(p * math.log2(p) for p in probs)

    def extract(self, url: str) -> Dict[str, Any]:
        """
        Extracts a flat dictionary of numeric and boolean features.
        """
        if not url:
            return {}

        try:
            parsed = urlparse(url)
            netloc = parsed.netloc.lower()
            path = parsed.path.lower()
            
            # 1. Structural Features
            features = {
                "url_len": len(url),
                "domain_len": len(netloc),
                "path_len": len(path),
                "dot_count": url.count("."),
                "special_char_count": len(re.sub(r'[\w\s]', '', url)),
                "digit_count": sum(c.isdigit() for c in url),
                "subdomain_count": max(0, netloc.count(".") - 1),
            }
            
            # 2. Heuristics
            features["is_https"] = 1 if parsed.scheme == "https" else 0
            features["has_ip"] = 1 if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", netloc) else 0
            features["has_port"] = 1 if ":" in netloc else 0
            features["is_shortened"] = 1 if netloc in self.SHORTENERS else 0
            
            # 3. Statistical
            features["domain_entropy"] = round(self._calculate_entropy(netloc), 4)
            features["digit_ratio"] = round(features["digit_count"] / max(1, features["url_len"]), 4)
            
            # 4. Keyword Detection
            all_text = f"{netloc} {path}"
            hits = [kw for kw in self.SUSPICIOUS_KEYWORDS if kw in all_text]
            features["suspicious_keyword_count"] = len(hits)
            features["has_suspicious_keywords"] = 1 if hits else 0
            
            return features
            
        except Exception:
            # If parsing fails, return minimal error markers
            return {"parsing_error": 1}
