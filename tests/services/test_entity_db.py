import pytest
from sqlmodel import Session, SQLModel, create_engine
from app.services.entities.db_service import EntityDBService
from app.models.entity import Entity, EntityCase
from app.models.case import Case

@pytest.fixture
def session():
    # Setup in-memory SQLite for testing
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session

def test_entity_historical_risk_calculation(session):
    # 1. Create a persistent entity
    email_val = "scammer@evil.com"
    entity = EntityDBService.upsert_entity(session, "email", email_val)
    
    # 2. Create 3 cases: 2 scam, 1 clear
    c1 = Case(external_id="ext_1", final_label="high_risk")
    c2 = Case(external_id="ext_2", final_label="scam") # both should count
    c3 = Case(external_id="ext_3", final_label="clear")
    
    session.add(c1)
    session.add(c2)
    session.add(c3)
    session.commit()
    
    # 3. Link entity to these cases
    EntityDBService.link_entity_to_case(session, entity.id, c1.id)
    EntityDBService.link_entity_to_case(session, entity.id, c2.id)
    EntityDBService.link_entity_to_case(session, entity.id, c3.id)
    
    # 4. Verify risk: expect 2/3 = 0.6667
    risk = EntityDBService.get_historical_risk(session, "email", email_val)
    assert risk == 0.6667

def test_max_historical_risk_tainting(session):
    # One bad email, one new phone
    bad_email = "bad@scam.com"
    new_phone = "123456789"
    
    # Setup bad email in DB
    ent_bad = EntityDBService.upsert_entity(session, "email", bad_email)
    case_bad = Case(external_id="bad_1", final_label="high_risk")
    session.add(case_bad)
    session.commit()
    EntityDBService.link_entity_to_case(session, ent_bad.id, case_bad.id)
    
    # Score a list of entities
    from app.services.entities.schemas import ExtractedEntity, EntityType
    entities = [
        ExtractedEntity(type=EntityType.EMAIL, value=bad_email, raw_value=bad_email, source="test"),
        ExtractedEntity(type=EntityType.PHONE, value=new_phone, raw_value=new_phone, source="test")
    ]
    
    max_risk = EntityDBService.calculate_max_historical_risk(session, entities)
    
    # Max risk should be 1.0 (bad_email is always in a scam case so far)
    assert max_risk == 1.0
