import pytest
from app.services.scoring.text_rules import TextRuleEngine

@pytest.fixture
def engine():
    return TextRuleEngine()

def test_score_safe_job(engine):
    title = "Software Engineer"
    desc = "We are looking for a passionate developer with 3 years of experience in Python. Great benefits."
    result = engine.score(title, desc)
    
    assert result.total_score < 0.1
    assert result.label == "clear"
    assert len(result.hits) == 0

def test_score_scam_job(engine):
    title = "URGENT HIRING!!! "
    desc = "Contact us on Telegram. No experience needed!! Daily pay!! $$$"
    result = engine.score(title, desc)
    
    assert result.total_score >= 0.8
    assert result.label == "high_risk"
    
    rule_ids = [h.rule_id for h in result.hits]
    assert "ALL_CAPS_TITLE" in rule_ids
    assert "COMM_REDIRECT" in rule_ids
    assert "LOW_BAR" in rule_ids
    assert "EXCESSIVE_PUNCTUATION" in rule_ids

def test_score_borderline_job(engine):
    title = "Data Entry Assistant"
    desc = "Work from home data entry. Must be available immediately."
    
    result = engine.score(title, desc)
    assert result.total_score >= 0.2
    
    rule_ids = [h.rule_id for h in result.hits]
    assert "URGENCY_SPAM" in rule_ids
    assert "LOW_BAR" in rule_ids
