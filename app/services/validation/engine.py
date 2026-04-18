from typing import Dict, Any, Optional
from .url_validator import URLValidator
from .text_validator import TextValidator
from .company_validator import CompanyValidator
from .schemas import ValidationResult

class ValidationEngine:
    def __init__(self):
        self.url_v = URLValidator()
        self.title_v = TextValidator(min_length=5, field_name="title")
        self.desc_v = TextValidator(min_length=50, field_name="description")
        self.company_v = CompanyValidator()

    def validate_input(self, data: Dict[str, Any]) -> Dict[str, ValidationResult]:
        """
        Orchestrates all validators against the provided data map.
        """
        results = {}
        
        # 1. Title
        results["title"] = self.title_v.validate(data.get("title"))
        
        # 2. Description
        results["description"] = self.desc_v.validate(data.get("description"))
        
        # 3. Company
        results["company"] = self.company_v.validate(data.get("company"))
        
        # 4. URL
        # We search for 'url' or 'website' in the input
        url_value = data.get("url") or data.get("website")
        results["url"] = self.url_v.validate(url_value)
        
        return results

    def get_aggregate_confidence(self, results: Dict[str, ValidationResult]) -> float:
        """
        Calculates an overall confidence score based on input quality.
        This helps downstream ML/Rule engines know how much to trust the data.
        """
        passes = [r.quality_score for r in results.values() if r.is_pass]
        if not passes:
            return 0.0
        return sum(passes) / len(passes)
