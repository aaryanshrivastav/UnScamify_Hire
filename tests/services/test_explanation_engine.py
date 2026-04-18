import pytest
from app.services.scoring.explanation_engine import ExplanationEngine
from app.services.scoring.schemas import ScoringResult, RuleHit, MLScoringResult, FeatureContribution, ConfidenceResult

@pytest.fixture
def engine():
    return ExplanationEngine()

def test_explanation_generation_comprehensive(engine):
    url_res = ScoringResult(
        total_score=0.8,
        hits=[RuleHit(rule_id="IP_HOST", impact=0.8, description="URL uses an IP address instead of a domain.")]
    )
    
    text_ml_res = MLScoringResult(
        ml_score=0.9,
        is_scam=True,
        confidence=0.8,
        top_features=[
            FeatureContribution(feature="telegram", contribution_score=2.0),
            FeatureContribution(feature="__currency__", contribution_score=1.5)
        ]
    )
    
    comp_res = ScoringResult(
        total_score=0.6,
        hits=[RuleHit(rule_id="PROVIDER_MISMATCH", impact=0.6, description="Company 'Amazon' using public provider.")]
    )
    
    conf_res = ConfidenceResult(
        score=0.9,
        level="high",
        reasons=["High correlation across all available signals"]
    )
    
    explanation = engine.generate(
        final_score=0.85,
        url_result=url_res,
        text_ml_result=text_ml_res,
        company_result=comp_res,
        entity_score=0.6,
        confidence_result=conf_res
    )
    
    assert explanation.summary == "High risk of fraud detected based on aggregated scoring."
    
    assert len(explanation.primary_signals) > 0
    # Check prioritization (highest impact should be first, absolute value)
    assert "URL uses an IP address instead of a domain." in explanation.primary_signals[0]
    
    # Check ML feature mapping
    assert any("Language analysis found high-risk vocabulary" in s for s in explanation.primary_signals)
    assert any("telegram" in s for s in explanation.primary_signals)
    
    # Check entity mapping
    assert any("Identified contact information matches historical fraud records." in s for s in explanation.primary_signals)
    
    # Check confidence reasoning
    assert "High correlation across all available signals" in explanation.confidence_context
