from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional
from sqlmodel import SQLModel, Field

class EntityBase(SQLModel):
    type: str = Field(index=True, description="email, company, phone, domain, ip")
    value: str = Field(index=True, description="The actual identifier, e.g. scammer@gmail.com")
    risk_multiplier: float = Field(default=1.0)
    is_blacklisted: bool = Field(default=False)

class Entity(EntityBase, table=True):
    __tablename__ = "entities"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class EntityCase(SQLModel, table=True):
    __tablename__ = "entity_cases"
    
    entity_id: UUID = Field(foreign_key="entities.id", primary_key=True)
    case_id: UUID = Field(foreign_key="cases.id", primary_key=True)
    role: str = Field(default="subject", description="poster, contact, registrant")
    created_at: datetime = Field(default_factory=datetime.utcnow)
