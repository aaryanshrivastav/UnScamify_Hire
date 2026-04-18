from typing import Dict, Any, List
from .schemas import ScoringResult, RuleHit

class URLRuleEngine:
    """
    Orchestrates deterministic scoring for URL features.
    """
    
    def score(self, features: Dict[str, Any]) -> ScoringResult:
        if not features:
            return ScoringResult(total_score=0.0, hits=[])

        total_score = 0.0
        hits: List[RuleHit] = []

        # 1. Critical Flags
        if features.get("has_ip") == 1:
            impact = 0.8
            total_score += impact
            hits.append(RuleHit(
                rule_id="IP_NETLOC",
                impact=impact,
                description="URL uses a raw IP address instead of a domain name."
            ))

        # 2. Entropy / Statistical
        entropy = features.get("domain_entropy", 0.0)
        if entropy > 4.0:
            impact = 0.5
            total_score += impact
            hits.append(RuleHit(
                rule_id="DGA_DETECTED",
                impact=impact,
                description=f"Domain randomness is high ({entropy}), suggesting a generated domain."
            ))
        elif entropy > 3.5:
            impact = 0.2
            total_score += impact
            hits.append(RuleHit(
                rule_id="HIGH_ENTROPY",
                impact=impact,
                description=f"Domain randomness is slightly elevated ({entropy})."
            ))

        # 3. Structural Flags
        digit_ratio = features.get("digit_ratio", 0.0)
        if digit_ratio > 0.2:
            impact = 0.3
            total_score += impact
            hits.append(RuleHit(
                rule_id="HIGH_DIGIT_RATIO",
                impact=impact,
                description=f"URL contains an unusually high ratio of digits ({digit_ratio})."
            ))

        dot_count = features.get("dot_count", 0)
        if dot_count > 3:
            impact = 0.2
            total_score += impact
            hits.append(RuleHit(
                rule_id="EXCESSIVE_DOTS",
                impact=impact,
                description=f"URL contains {dot_count} dots, often used for subdomain obfuscation."
            ))

        # 4. Keyword Heuristics
        if features.get("has_suspicious_keywords") == 1:
            count = features.get("suspicious_keyword_count", 0)
            impact = min(0.4, 0.15 * count)
            total_score += impact
            hits.append(RuleHit(
                rule_id="SUSPICIOUS_KEYWORDS",
                impact=impact,
                description=f"URL contains {count} fraud-associated keywords (e.g. login, secure, hr)."
            ))

        # 5. Security Protocols
        if features.get("is_https") == 0:
            impact = 0.2
            total_score += impact
            hits.append(RuleHit(
                rule_id="NO_HTTPS",
                impact=impact,
                description="The URL does not use a secure HTTPS connection."
            ))
            
        if features.get("is_shortened") == 1:
            impact = 0.3
            total_score += impact
            hits.append(RuleHit(
                rule_id="URL_SHORTENER",
                impact=impact,
                description="The URL uses a known shortening service to obfuscate the destination."
            ))

        # Final normalization
        normalized_score = min(1.0, total_score)
        
        return ScoringResult(
            total_score=round(normalized_score, 4),
            hits=hits
        )
