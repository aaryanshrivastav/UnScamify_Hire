import pytest
from app.services.scoring.url_rules import URLRuleEngine
from app.ml.extractors.url_extractor import URLExtractor

@pytest.fixture
def engine():
    return URLRuleEngine()

@pytest.fixture
def extractor():
    return URLExtractor()

def test_score_safe_url(engine, extractor):
    # Google is safe
    features = extractor.extract("https://www.google.com")
    result = engine.score(features)
    
    assert result.total_score < 0.1
    assert result.label == "clear"
    assert len(result.hits) == 0

def test_score_fraud_ip(engine, extractor):
    # IP netloc is high risk
    features = extractor.extract("http://192.168.0.1/login")
    result = engine.score(features)
    
    assert result.total_score >= 0.8
    assert result.label == "high_risk"
    # Should have IP_NETLOC and NO_HTTPS and SUSPICIOUS_KEYWORDS (login)
    rule_ids = [h.rule_id for h in result.hits]
    assert "IP_NETLOC" in rule_ids
    assert "NO_HTTPS" in rule_ids

def test_score_dga_shortener(engine, extractor):
    # Shortener + funny domain
    features = extractor.extract("http://bit.ly/asjdkasjdlj-secure")
    result = engine.score(features)
    
    assert result.total_score >= 0.5
    assert result.label == "high_risk" or result.label == "suspicious"
    
    rule_ids = [h.rule_id for h in result.hits]
    assert "URL_SHORTENER" in rule_ids
    assert "SUSPICIOUS_KEYWORDS" in rule_ids
