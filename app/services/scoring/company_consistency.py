import re
from typing import List, Dict, Any, Optional
from app.services.scoring.schemas import ScoringResult, RuleHit
from app.services.entities.extractor import EntityExtractor

class CompanyConsistencyEngine:
    """
    Evaluates if the provided company name is consistent with 
    other digital identifiers (emails, domains, OCR).
    """
    
    def __init__(self):
        self.extractor = EntityExtractor()
        self.generic_providers = {
            "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", 
            "icloud.com", "protonmail.com", "outlook.in", "yahoo.in"
        }

    def score(self, 
             company_name: str, 
             domains: List[str] = None, 
             emails: List[str] = None, 
             ocr_text: str = "") -> ScoringResult:
        
        if not company_name:
            # If no company provided, we can't check consistency
            return ScoringResult(total_score=0.0, hits=[])

        domains = domains or []
        emails = emails or []
        hits: List[RuleHit] = []
        total_score = 0.0
        
        norm_company = self.extractor.normalize_company(company_name)
        
        # 1. Check for Domain Match
        # If the company name (normalized) is seen within any extracted domain
        company_in_domain = False
        for domain in domains:
            if norm_company in domain.lower():
                company_in_domain = True
                break
        
        if company_in_domain:
            # Positive signal, reduce risk
            total_score -= 0.5
            hits.append(RuleHit(
                rule_id="DOMAIN_AFFINITY",
                impact=-0.5,
                description=f"Company '{company_name}' name matched a provided domain, increasing authenticity."
            ))
        elif domains:
            # We have domains, but none match the company
            impact = 0.6
            total_score += impact
            hits.append(RuleHit(
                rule_id="DOMAIN_MISMATCH",
                impact=impact,
                description=f"Provided company '{company_name}' does not match any detected domains."
            ))

        # 2. Check for Generic Provider Abuse
        # If company name is established (e.g., > 4 chars) but uses a generic provider
        uses_generic = False
        for email in emails:
            domain = email.split('@')[-1].lower() if '@' in email else ""
            if domain in self.generic_providers:
                uses_generic = True
                break
        
        if uses_generic and len(norm_company) > 3:
            impact = 0.6
            total_score += impact
            hits.append(RuleHit(
                rule_id="PROVIDER_MISMATCH",
                impact=impact,
                description=f"Company '{company_name}' is using a public email provider (e.g., Gmail), which is atypical for established firms."
            ))

        # 3. OCR Verification
        if ocr_text:
            ocr_lower = ocr_text.lower()
            if norm_company not in ocr_lower:
                impact = 0.4
                total_score += impact
                hits.append(RuleHit(
                    rule_id="OCR_ABSENCE",
                    impact=impact,
                    description=f"Company '{company_name}' was not found in the extracted text of the job screenshot."
                ))

        normalized_score = max(0.0, min(1.0, total_score))
        
        return ScoringResult(
            total_score=round(normalized_score, 4),
            hits=hits
        )
