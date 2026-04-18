import pytest
from app.ml.preprocessing.text_preprocessor import TextPreprocessor

@pytest.fixture
def preprocessor():
    return TextPreprocessor()

def test_preprocess_basic(preprocessor):
    text = "Hiring now for URGENT position!"
    processed = preprocessor.preprocess(text)
    
    # hiring -> hire (porter stem)
    # urgent -> urgent
    assert "hire" in processed
    assert "urgent" in processed
    assert "!" in processed

def test_preprocess_masking(preprocessor):
    text = "Get paid $5000 at www.scam-jobs.com"
    processed = preprocessor.preprocess(text)
    
    assert "__currency__" in processed
    assert "__url__" in processed
    # 5000 should be masked by money pattern first or number pattern
    # In my implementation, money_pattern handles $5000
    assert "5000" not in processed

def test_preprocess_numbers(preprocessor):
    text = "Call 123456789 or 99.9% real"
    processed = preprocessor.preprocess(text)
    
    assert "__number__ % real" in processed or "__number__" in processed

def test_preprocess_ocr_junk(preprocessor):
    # OCR often adds extra spaces or weird chars
    text = "   URGENT!!! \n  Contact  US   "
    processed = preprocessor.preprocess(text)
    
    assert processed == "urgent !!! contact us"
