from datetime import datetime
from uuid import UUID
from typing import Optional
from sqlmodel import SQLModel, Field

class Feedback(SQLModel, table=True):
    __tablename__ = "feedback"
    
    case_id: UUID = Field(foreign_key="cases.id", primary_key=True)
    predicted_score: float = Field(description="Model score returned for the case at feedback time")
    predicted_label: Optional[str] = Field(default=None, description="Model label returned for the case at feedback time")
    actual_label: str = Field(description="fraud, clear, suspicious")
    model_version: Optional[str] = Field(default=None, description="Version of the model that generated the prediction")
    comment: Optional[str] = Field(default=None)
    user_id: Optional[str] = Field(default=None, description="Identifier for the reviewer")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
