import pytest
from app.services.validation.engine import ValidationEngine

@pytest.fixture
def engine():
    return ValidationEngine()

def test_url_validation(engine):
    # Valid URL
    res = engine.url_v.validate("https://google.com")
    assert res.is_pass == True
    assert res.quality_score == 1.0

    # Punycode / Suspicious
    res = engine.url_v.validate("https://xn--e1afmkfd.xn--p1ai")
    assert res.is_pass == True
    assert res.quality_score < 1.0
    assert "PUNYCODE_DOMAIN" in res.flags

    # Malformed
    res = engine.url_v.validate("not-a-url")
    assert res.is_pass == False

def test_text_validation(engine):
    # Good text
    text = "This is a very long and detailed job description for a software engineer role."
    res = engine.desc_v.validate(text)
    assert res.is_pass == True
    assert res.quality_score == 1.0

    # Short title
    res = engine.title_v.validate("abc")
    assert "SHORT_TEXT" in res.flags
    assert res.quality_score < 1.0

    # Spam
    res = engine.desc_v.validate("aaaaa bbbbb ccccc ddddd eeeee fffff ggggg hhhhh")
    assert "CHARACTER_REPETITION_SPAM" in res.flags

def test_company_validation(engine):
    # Valid
    res = engine.company_v.validate("Apple Inc.")
    assert res.is_pass == True
    
    # Generic
    res = engine.company_v.validate("Company LLC")
    assert "GENERIC_COMPANY_NAME" in res.flags

def test_engine_orchestration(engine):
    data = {
        "title": "Software Engineer",
        "description": "Short desc",
        "company": "Startup",
        "url": "https://google.com"
    }
    
    results = engine.validate_input(data)
    assert "title" in results
    assert "description" in results
    assert "company" in results
    assert "url" in results
    
    confidence = engine.get_aggregate_confidence(results)
    assert 0 < confidence < 1.0  # Quality is reduced due to 'Short desc' and 'Startup'
