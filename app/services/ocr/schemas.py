from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

class OCRResult(BaseModel):
    text: str = Field(..., description="The full extracted text string")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Average confidence score")
    language: str = Field(default="en", description="Detected language")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Bounding boxes, line data, etc.")
