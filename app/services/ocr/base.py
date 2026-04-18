from abc import ABC, abstractmethod
from .schemas import OCRResult

class BaseOCRService(ABC):
    """
    Interface for OCR engines (EasyOCR, Tesseract, etc.)
    """
    
    @abstractmethod
    def extract_text(self, image_path: str) -> OCRResult:
        """
        Extract text from an image file.
        """
        pass

    def name(self) -> str:
        return self.__class__.__name__
