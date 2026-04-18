import pytest
from unittest.mock import MagicMock, patch
from app.services.ocr.easyocr_service import EasyOCRService
from app.services.ocr.schemas import OCRResult

@pytest.fixture
def mock_reader():
    with patch("easyocr.Reader") as mock:
        yield mock

def test_easyocr_extract_text_success(mock_reader):
    # Setup mock reader behavior
    instance = mock_reader.return_value
    instance.readtext.return_value = [
        ([0, 0], "URGENT HIRING", 0.95),
        ([0, 10], "Salary: $5000/week", 0.85)
    ]
    
    service = EasyOCRService()
    result = service.extract_text("fake_path.png")
    
    assert isinstance(result, OCRResult)
    assert "URGENT HIRING" in result.text
    assert "Salary" in result.text
    assert result.confidence == pytest.approx(0.9)  # (0.95 + 0.85) / 2
    assert "raw_results" in result.metadata

def test_easyocr_extract_text_failure(mock_reader):
    instance = mock_reader.return_value
    instance.readtext.side_effect = Exception("OCR Engine failure")
    
    service = EasyOCRService()
    result = service.extract_text("invalid_path.png")
    
    assert result.text == ""
    assert result.confidence == 0.0
    assert "error" in result.metadata
