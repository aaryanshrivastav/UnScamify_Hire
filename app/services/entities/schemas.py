from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class EntityType(str, Enum):
    EMAIL = "email"
    PHONE = "phone"
    DOMAIN = "domain"
    COMPANY = "company"

class ExtractedEntity(BaseModel):
    type: EntityType
    value: str = Field(..., description="The normalized value of the entity")
    raw_value: str = Field(..., description="The original value found in text")
    source: str = Field(..., description="Where it was found (e.g., 'ocr', 'description')")

class EntityCollection(BaseModel):
    entities: List[ExtractedEntity] = Field(default_factory=list)
