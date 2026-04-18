from typing import List, Dict, Any, Optional
from app.services.scoring.schemas import ScoringResult, MLScoringResult, ConfidenceResult, CaseExplanation

class ExplanationEngine:
    """
    Translates mathematical scores and rule hits into a grounded, 
    human-readable explanation of why a verdict was reached.
    """
    
    def generate(self,
                 final_score: float,
                 url_result: Optional[ScoringResult] = None,
                 text_rule_result: Optional[ScoringResult] = None,
                 text_ml_result: Optional[MLScoringResult] = None,
                 company_result: Optional[ScoringResult] = None,
                 entity_score: float = 0.0,
                 confidence_result: Optional[ConfidenceResult] = None) -> CaseExplanation:
        
        primary_signals = []

        # 1. Aggregate and rank Rule Hits (URL, Text, Company)
        all_hits = []
        if url_result:
            all_hits.extend(url_result.hits)
        if text_rule_result:
            all_hits.extend(text_rule_result.hits)
        if company_result:
            all_hits.extend(company_result.hits)
            
        # Sort by absolute impact to get the most important factors first
        all_hits.sort(key=lambda x: abs(x.impact), reverse=True)
        
        for hit in all_hits:
            if hit.description not in primary_signals:
                primary_signals.append(hit.description)

        # 2. Extract ML Features
        if text_ml_result and text_ml_result.is_scam and text_ml_result.top_features:
            features = [f.feature for f in text_ml_result.top_features[:3]]
            feat_str = ", ".join(features)
            primary_signals.append(f"Language analysis found high-risk vocabulary (e.g., {feat_str}).")
            
        # 3. Entity History Warning
        if entity_score > 0.5:
            primary_signals.append("Identified contact information matches historical fraud records.")
        elif entity_score > 0.0:
            primary_signals.append("Identified contact information has a partial history of fraud.")

        # Cap the signals to limit noise
        primary_signals = primary_signals[:5]

        # 4. Generate Summary based on final risk
        summary = ""
        if final_score >= 0.7:
            summary = "High risk of fraud detected based on aggregated scoring."
        elif final_score >= 0.3:
            summary = "Suspicious markers found. Proceed with caution."
        else:
            summary = "No significant fraud markers detected."

        # 5. Extract Confidence Context
        confidence_context = []
        if confidence_result:
            confidence_context = confidence_result.reasons

        return CaseExplanation(
            summary=summary,
            primary_signals=primary_signals,
            confidence_context=confidence_context
        )
