import numpy as np
from typing import List, Dict, Any, Optional
from app.services.scoring.schemas import ConfidenceResult

class ConfidenceEngine:
    """
    Evaluates the reliability of the safety verdict based on data density,
    signal quality, and cross-model agreement.
    """
    
    def calculate(self, 
                  sub_scores: Dict[str, float], 
                  source_confidences: Dict[str, float] = None,
                  has_history: bool = False) -> ConfidenceResult:
        """
        Inputs:
            sub_scores: {'url': 0.1, 'text': 0.9, ...}
            source_confidences: {'ocr': 0.95, ...}
            has_history: True if entity was found in the database
        """
        reasons = []
        source_confidences = source_confidences or {}
        
        # 1. Density (50%) - How many of the 4 main sub-systems provided a score?
        # (url, text_rule, text_ml, entity, company) - actually we have 5 now.
        possible_inputs = ["url", "text_rule", "text_ml", "entity", "company"]
        available_inputs = [k for k in possible_inputs if k in sub_scores]
        
        density_score = len(available_inputs) / len(possible_inputs)
        if len(available_inputs) < 3:
            reasons.append(f"Low data density: only {len(available_inputs)}/5 signals available")
        
        # 2. Signal Quality (30%) - Inherited from raw tools (e.g. OCR)
        # Average of all provided source confidences, default to 0.5 for missing
        quality_vals = list(source_confidences.values())
        if not quality_vals:
            quality_score = 0.7 # Neutral default if no specific quality metrics provided
        else:
            quality_score = sum(quality_vals) / len(quality_vals)
            
        if quality_score < 0.6:
            reasons.append("Low signal quality from primary scan (e.g. blurry OCR)")

        # 3. Dissonance (20%) - Do the models agree?
        # Calculate standard deviation of scores. High std dev = low confidence.
        if len(available_inputs) > 1:
            score_vals = [sub_scores[k] for k in available_inputs]
            std_dev = float(np.std(score_vals))
            # If std dev is high (e.g. 0.4 - one model says 0, another says 0.8), penalize
            dissonance_penalty = min(0.3, std_dev * 0.5)
            if std_dev > 0.3:
                reasons.append("Significant conflict between different fraud signals")
        else:
            dissonance_penalty = 0.1 # Penalty for having only one point of view
            reasons.append("Verdict based on a single point of view")

        # 4. History Bonus
        history_bonus = 0.1 if has_history else 0.0
        if not has_history:
            reasons.append("First-time entity: no historical reputation available")

        # Final Weighted Formula
        final_score = (density_score * 0.5) + (quality_score * 0.3) - dissonance_penalty + history_bonus
        final_score = max(0.0, min(1.0, final_score))
        
        # Determine Level
        if final_score >= 0.7:
            level = "high"
        elif final_score >= 0.4:
            level = "medium"
        else:
            level = "low"
            
        if not reasons:
            reasons.append("High correlation across all available signals")

        return ConfidenceResult(
            score=round(final_score, 4),
            level=level,
            reasons=reasons
        )
