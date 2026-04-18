import pytest
from app.services.scoring.company_consistency import CompanyConsistencyEngine

@pytest.fixture
def engine():
    return CompanyConsistencyEngine()

def test_company_consistency_perfect_match(engine):
    # Company "Google" with "google.com" domain
    result = engine.score(
        company_name="Google Inc.",
        domains=["google.com"],
        emails=["hr@google.com"]
    )
    
    # Impact -0.5, total 0.0
    assert result.total_score == 0.0
    assert any(h.rule_id == "DOMAIN_AFFINITY" for h in result.hits)

def test_company_consistency_provider_mismatch(engine):
    # Known company using Gmail
    result = engine.score(
        company_name="Apple",
        emails=["apple-recruiter@gmail.com"],
        domains=["gmail.com"]
    )
    
    # Apple doesn't match gmail.com (mismatch +0.6)
    # Generic provider used (+0.6)
    # Total capped at 1.0
    assert result.total_score == 1.0
    rule_ids = [h.rule_id for h in result.hits]
    assert "DOMAIN_MISMATCH" in rule_ids
    assert "PROVIDER_MISMATCH" in rule_ids

def test_company_consistency_ocr_mismatch(engine):
    # Metadata says Google, but OCR text is for Amazon
    result = engine.score(
        company_name="Google",
        ocr_text="Amazon is hiring for warehouse roles"
    )
    
    assert result.total_score == 0.4
    assert any(h.rule_id == "OCR_ABSENCE" for h in result.hits)

def test_partial_domain_match(engine):
    # "Apple" matching "apple-career.net"
    result = engine.score(
        company_name="Apple",
        domains=["apple-career.net"]
    )
    
    # normalized "Apple" is in "apple-career.net"
    assert result.total_score == 0.0
    assert any(h.rule_id == "DOMAIN_AFFINITY" for h in result.hits)
