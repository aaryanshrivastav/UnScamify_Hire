from pydantic import BaseModel, Field
from typing import List, Optional

class RuleHit(BaseModel):
    rule_id: str
    impact: float = Field(..., description="The amount this rule added to the total risk score")
    description: str = Field(..., description="Human-readable explanation of why the rule fired")

class ScoringResult(BaseModel):
    total_score: float = Field(default=0.0, ge=0.0, le=1.0)
    hits: List[RuleHit] = Field(default_factory=list)
    confidence: float = Field(default=1.0, description="Confidence in the scoring result based on input quality")

    @property
    def label(self) -> str:
        if self.total_score >= 0.7:
            return "high_risk"
        if self.total_score >= 0.3:
            return "suspicious"
        return "clear"

class FeatureContribution(BaseModel):
    feature: str
    contribution_score: float = Field(..., description="Weight of the feature on the final score")

class MLScoringResult(BaseModel):
    ml_score: float = Field(default=0.0, ge=0.0, le=1.0)
    is_scam: bool = False
    confidence: float = 0.0
    top_features: List[FeatureContribution] = Field(default_factory=list)

class ConfidenceResult(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0)
    level: str = Field(..., description="low, medium, high")
    reasons: List[str] = Field(default_factory=list)

class CaseExplanation(BaseModel):
    summary: str = Field(..., description="High-level summary of the verdict")
    primary_signals: List[str] = Field(default_factory=list, description="Top positive/negative factors")
    confidence_context: List[str] = Field(default_factory=list, description="Reasons for confidence level")
