from uuid import UUID
from sqlmodel import Session, select, func
from typing import List, Dict, Any, Optional
from app.models.entity import Entity, EntityCase
from app.models.case import Case
from app.services.entities.schemas import ExtractedEntity

class EntityDBService:
    """
    Handles persistence and historical risk computation for entities.
    """
    
    @staticmethod
    def upsert_entity(session: Session, entity_type: str, value: str) -> Entity:
        """
        Finds or creates an entity.
        """
        statement = select(Entity).where(Entity.type == entity_type, Entity.value == value)
        entity = session.exec(statement).first()
        
        if not entity:
            entity = Entity(type=entity_type, value=value)
            session.add(entity)
            session.commit()
            session.refresh(entity)
            
        return entity

    @staticmethod
    def link_entity_to_case(session: Session, entity_id: UUID, case_id: UUID, role: str = "subject"):
        """
        Links an entity to a specific case evaluation.
        """
        # Check if link already exists to avoid unique constraint errors
        statement = select(EntityCase).where(
            EntityCase.entity_id == entity_id, 
            EntityCase.case_id == case_id
        )
        existing = session.exec(statement).first()
        
        if not existing:
            link = EntityCase(entity_id=entity_id, case_id=case_id, role=role)
            session.add(link)
            session.commit()

    @staticmethod
    def get_historical_risk(session: Session, entity_type: str, value: str) -> float:
        """
        Computes risk = (scam_cases / total_cases).
        Returns 0.0 if never seen before.
        """
        # 1. Find the entity
        statement = select(Entity).where(Entity.type == entity_type, Entity.value == value)
        entity = session.exec(statement).first()
        
        if not entity:
            return 0.0
            
        # 2. Total Cases for this entity
        total_stmt = select(func.count(EntityCase.case_id)).where(EntityCase.entity_id == entity.id)
        total_count = session.exec(total_stmt).one()
        
        if total_count == 0:
            return 0.0
            
        # 3. Scam Cases (where final_label is high_risk/scam)
        # Note: We join EntityCase with Case to check the final_label
        scam_stmt = (
            select(func.count(EntityCase.case_id))
            .join(Case, EntityCase.case_id == Case.id)
            .where(
                EntityCase.entity_id == entity.id,
                Case.final_label.in_(["high_risk", "scam"])
            )
        )
        scam_count = session.exec(scam_stmt).one()
        
        return round(float(scam_count) / float(total_count), 4)

    @classmethod
    def calculate_max_historical_risk(cls, session: Session, entities: List[ExtractedEntity]) -> float:
        """
        Given a list of entities in a NEW posting, find the maximum historical risk.
        A single highly-risky email 'taints' the entire posting.
        """
        max_risk = 0.0
        for ent in entities:
            risk = cls.get_historical_risk(session, ent.type.value, ent.value)
            if risk > max_risk:
                max_risk = risk
        return max_risk
