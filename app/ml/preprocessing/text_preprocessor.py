import re
import unicodedata
from nltk.stem import PorterStemmer
from typing import List

class TextPreprocessor:
    """
    Lightweight text preprocessing pipeline for fraud detection.
    Optimized for TF-IDF + Logistic Regression.
    Preserves fraud signals like currency symbols and exclamation marks.
    """
    
    def __init__(self):
        self.stemmer = PorterStemmer()
        # Common money patterns (e.g., $500, USD 1000)
        self.money_pattern = re.compile(r'(\$\s?\d+[\d,]*)|(\bUSD\s?\d+[\d,]*)|(\bGBP\s?\d+[\d,]*)|(\bEUR\s?\d+[\d,]*)', re.IGNORECASE)
        # URL pattern
        self.url_pattern = re.compile(r'https?://\S+|www\.\S+')
        # Number pattern
        self.number_pattern = re.compile(r'\b\d+([\.,]\d+)?\b')

    def preprocess(self, text: str) -> str:
        if not text:
            return ""

        # 1. Unicode Normalization (NFC)
        text = unicodedata.normalize('NFC', text)
        
        # 2. Lowercasing
        text = text.lower()

        # 3. Masking high-interest signals
        text = self.url_pattern.sub(' __url__ ', text)
        text = self.money_pattern.sub(' __currency__ ', text)
        text = self.number_pattern.sub(' __number__ ', text)

        # 4. Cleaning - retain only alpha, exclamation marks, and our masks
        # Pad exclamation marks to ensure they are tokenized separately
        text = re.sub(r'(!+)', r' \1 ', text)
        text = re.sub(r'[^a-z0-9!\s_]', ' ', text)
        
        # 5. Tokenization & Stemming
        tokens = text.split()
        stemmed_tokens = [self.stemmer.stem(token) if not token.startswith("__") else token for token in tokens]

        # 6. Rejoin
        return " ".join(stemmed_tokens)

    def preprocess_batch(self, texts: List[str]) -> List[str]:
        return [self.preprocess(t) for t in texts]
