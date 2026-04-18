import pytest
from app.services.entities.extractor import EntityExtractor, EntityType

@pytest.fixture
def extractor():
    return EntityExtractor()

def test_normalize_phone(extractor):
    assert extractor.normalize_phone("+1-(555)-123-4567") == "+15551234567"
    assert extractor.normalize_phone("555.999.0000") == "5559990000"
    assert extractor.normalize_phone("1-800-CONTACT") == "1800" # We strip non-digits

def test_normalize_company(extractor):
    assert extractor.normalize_company("Google Inc.") == "google"
    assert extractor.normalize_company("Big Scam LLC") == "big scam"
    assert extractor.normalize_company("Tech Corp") == "tech"
    assert extractor.normalize_company("Private Pvt. Ltd.") == "private"

def test_extract_all_functionality(extractor):
    user_text = "Contact me at scammer@gmail.com or call +1-234-567-8901"
    ocr_text = "Visit my site at www.scampage.com for more info"
    company = "Bad Company LLC"
    
    collection = extractor.extract_all(
        user_text=user_text,
        ocr_text=ocr_text,
        company_name=company
    )
    
    entities = collection.entities
    values = [e.value for e in entities]
    types = [e.type for e in entities]
    
    assert "scammer@gmail.com" in values
    assert "+12345678901" in values
    assert "scampage.com" in values
    assert "bad company" in values
    
    assert EntityType.EMAIL in types
    assert EntityType.PHONE in types
    assert EntityType.DOMAIN in types
    assert EntityType.COMPANY in types

def test_deduplication(extractor):
    # Same email in multiple sources
    text = "Send mail to help@scam.com"
    ocr = "HELP@SCAM.COM"
    
    collection = extractor.extract_all(user_text=text, ocr_text=ocr)
    
    # Should only have one email entity
    emails = [e for e in collection.entities if e.type == EntityType.EMAIL]
    assert len(emails) == 1
    assert emails[0].value == "help@scam.com"
