from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional
from sqlmodel import SQLModel, Field

class CaseBase(SQLModel):
    external_id: str = Field(index=True, description="Original ID from the source platform")
    status: str = Field(default="pending", description="pending, processing, analyzed, flagging_required")
    final_score: float = Field(default=0.0, index=True)
    final_label: Optional[str] = Field(default=None, index=True)

class Case(CaseBase, table=True):
    __tablename__ = "cases"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
