from datetime import datetime
from uuid import UUID, uuid4
from typing import Dict, Any
from sqlmodel import SQLModel, Field, Column, JSON

class EvaluationInput(SQLModel, table=True):
    __tablename__ = "evaluation_inputs"
    
    case_id: UUID = Field(foreign_key="cases.id", primary_key=True)
    payload: Dict[str, Any] = Field(sa_column=Column(JSON), description="Raw input data")
    created_at: datetime = Field(default_factory=datetime.utcnow)

class EvaluationScore(SQLModel, table=True):
    __tablename__ = "evaluation_scores"
    
    case_id: UUID = Field(foreign_key="cases.id", primary_key=True)
    rule_score: float = Field(default=0.0)
    ml_score: float = Field(default=0.0)
    rule_details: Dict[str, Any] = Field(sa_column=Column(JSON), description="Which rules fired")
    ml_details: Dict[str, Any] = Field(sa_column=Column(JSON), description="ML feature importance/probs")
    created_at: datetime = Field(default_factory=datetime.utcnow)
