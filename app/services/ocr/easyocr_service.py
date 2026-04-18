import easyocr
import numpy as np
from typing import List
from .base import BaseOCRService
from .schemas import OCRResult

class EasyOCRService(BaseOCRService):
    def __init__(self, languages: List[str] = ["en"], gpu: bool = False):
        """
        Initializes the EasyOCR reader. 
        Note: The first time this runs, it will download model weights.
        """
        self.reader = easyocr.Reader(languages, gpu=gpu)

    def extract_text(self, image_path: str) -> OCRResult:
        try:
            # reader.readtext returns List of [bbox, text, confidence]
            results = self.reader.readtext(image_path)
            
            full_text = " ".join([res[1] for res in results])
            confidences = [res[2] for res in results]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
            
            return OCRResult(
                text=full_text,
                confidence=avg_confidence,
                metadata={"raw_results": results}
            )
        except Exception as e:
            # For MVP, we'll return a result with 0 confidence on error
            return OCRResult(
                text="",
                confidence=0.0,
                metadata={"error": str(e)}
            )
