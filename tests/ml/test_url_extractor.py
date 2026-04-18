import pytest
from app.ml.extractors.url_extractor import URLExtractor

@pytest.fixture
def extractor():
    return URLExtractor()

def test_extract_basic_features(extractor):
    url = "https://www.google.com/search?q=test"
    features = extractor.extract(url)
    
    assert features["is_https"] == 1
    assert features["dot_count"] == 2
    assert features["domain_len"] == 14  # www.google.com
    assert features["has_ip"] == 0
    assert features["has_suspicious_keywords"] == 0

def test_extract_fraudulent_features(extractor):
    # IP based with suspicious keywords in path
    url = "http://192.168.1.1/hr-portal/login-secure"
    features = extractor.extract(url)
    
    assert features["has_ip"] == 1
    assert features["is_https"] == 0
    assert features["has_suspicious_keywords"] == 1
    assert features["suspicious_keyword_count"] >= 2 # hr, portal, login, secure

def test_entropy_high(extractor):
    # Randomly generated lookalike domain
    url = "https://ajshd123asdjkl-secure.com"
    features = extractor.extract(url)
    
    # Entropy for random strings is typically > 3.0
    assert features["domain_entropy"] > 3.0

def test_entropy_low(extractor):
    # Simple dictionary word domain
    url = "https://apple.com"
    features = extractor.extract(url)
    
    # Simple words have lower entropy
    assert features["domain_entropy"] < 3.0

def test_shortener_detection(extractor):
    url = "https://bit.ly/3xYz"
    features = extractor.extract(url)
    assert features["is_shortened"] == 1
