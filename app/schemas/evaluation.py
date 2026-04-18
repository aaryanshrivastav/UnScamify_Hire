from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from app.services.scoring.schemas import CaseExplanation, ConfidenceResult
from app.services.validation.schemas import ValidationResult

# Shared signals for risk transparency
class RiskSignal(BaseModel):
    code: str = Field(..., description="Machine-readable signal code (e.g. HIGH_SALARY)")
    score: float = Field(..., description="Impact on the final score (0.0 to 1.0)")
    description: Optional[str] = None


class AnalysisTraceEntry(BaseModel):
    step: str = Field(..., description="Stage name in the orchestration pipeline")
    status: str = Field(..., description="ok, skipped, warning, or failed")
    detail: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)

# Evaluation Submission
class EvaluationCreate(BaseModel):
    external_id: str
    title: str
    company: str
    description: str
    location: str
    url: Optional[str] = None
    ocr_text: Optional[str] = None
    ocr_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    user_text: Optional[str] = None
    emails: List[str] = Field(default_factory=list)
    domains: List[str] = Field(default_factory=list)
    salary_range: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

# Evaluation Results
class EvaluationResult(BaseModel):
    case_id: UUID
    status: str
    final_score: float
    final_label: Optional[str]
    signals: List[RiskSignal] = Field(default_factory=list)
    created_at: datetime
    confidence: Optional[ConfidenceResult] = None
    explanation: Optional[CaseExplanation] = None
    analysis_trace: List[AnalysisTraceEntry] = Field(default_factory=list)
    sub_scores: Dict[str, float] = Field(default_factory=dict)
    validation_results: Dict[str, ValidationResult] = Field(default_factory=dict)
    analysis_method: Optional[str] = None
    requires_human_review: bool = False

# Feedback Submission
class FeedbackCreate(BaseModel):
    predicted_score: float = Field(..., ge=0.0, le=1.0, description="Model score for the case")
    actual_label: str = Field(..., description="fraud, clear, suspicious")
    model_version: Optional[str] = Field(default=None, description="Optional model version for training lineage")
    comment: Optional[str] = None
    user_id: Optional[str] = None

# Generic Error
class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None
