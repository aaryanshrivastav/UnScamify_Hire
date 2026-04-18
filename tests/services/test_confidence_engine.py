import pytest
from app.services.scoring.confidence_engine import ConfidenceEngine

@pytest.fixture
def engine():
    return ConfidenceEngine()

def test_high_confidence(engine):
    # All signals agree, high quality, has history
    sub_scores = {
        "url": 0.9,
        "text_rule": 0.85,
        "text_ml": 0.95,
        "entity": 0.9,
        "company": 0.88
    }
    source_confidences = {"ocr": 0.9, "image": 0.9}
    
    result = engine.calculate(sub_scores, source_confidences, has_history=True)
    
    # 5/5 density = 1.0 (0.5 weight) = 0.5
    # Quality = 0.9 (0.3 weight) = 0.27
    # Std dev is tiny (~0.03), dissonance near 0
    # History bonus = +0.1
    # Very high score -> 'high' level
    assert result.score > 0.8
    assert result.level == "high"

def test_low_density_sparse_data(engine):
    # Only text available
    sub_scores = {"text_rule": 0.8}
    
    result = engine.calculate(sub_scores, has_history=False)
    
    # Density 1/5 = 0.2 (0.5 weight) = 0.1
    # Std dev 0 = default penalty applied for single source = -0.1
    assert result.score < 0.5
    assert result.level in ["low", "medium"]
    assert any("Low data density" in r for r in result.reasons)

def test_dissonance_penalty(engine):
    # High disagreement
    sub_scores = {
        "url": 0.0,
        "text_rule": 1.0,
        "entity": 0.1,
        "company": 0.9
    }
    
    result = engine.calculate(sub_scores, has_history=True)
    
    # Expect conflict reason
    assert any("conflict" in r.lower() for r in result.reasons)
