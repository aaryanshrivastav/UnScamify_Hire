from pydantic import BaseModel, Field
from typing import List, Any, Optional

class ValidationResult(BaseModel):
    is_pass: bool = Field(default=True, description="Hard pass/fail for usability")
    quality_score: float = Field(default=1.0, description="Confidence/reliability of input (0.0 to 1.0)")
    flags: List[str] = Field(default_factory=list, description="Reason codes (e.g. SHORT_TEXT, RAW_IP)")
    cleaned_value: Any = Field(None, description="Normalized or sanitized version of the input")
    error_message: Optional[str] = None
