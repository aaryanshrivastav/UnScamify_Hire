import pytest
from sqlmodel import SQLModel, Session, create_engine

from app.models.case import Case
from app.models.feedback import Feedback
from app.schemas.evaluation import FeedbackCreate
from app.services.feedback.ingestion import FeedbackIngestionService


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def case(session):
    db_case = Case(external_id="case-1", status="analyzed", final_score=0.82, final_label="high_risk")
    session.add(db_case)
    session.commit()
    session.refresh(db_case)
    return db_case


def test_feedback_ingestion_stores_prediction_and_label(session, case):
    service = FeedbackIngestionService()
    payload = FeedbackCreate(
        predicted_score=0.82,
        actual_label="Fraud",
        model_version="unit-test-v1",
        comment="Confirmed scam posting",
        user_id="reviewer-1",
    )

    result = service.ingest(session, case.id, payload)

    stored = session.get(Feedback, case.id)
    assert stored is not None
    assert stored.predicted_score == pytest.approx(0.82)
    assert stored.predicted_label == "high_risk"
    assert stored.actual_label == "fraud"
    assert stored.model_version == "unit-test-v1"
    assert result["case_id"] == str(case.id)


def test_feedback_ingestion_updates_existing_row(session, case):
    service = FeedbackIngestionService()

    service.ingest(
        session,
        case.id,
        FeedbackCreate(predicted_score=0.65, actual_label="clear", model_version="v1"),
    )

    service.ingest(
        session,
        case.id,
        FeedbackCreate(predicted_score=0.92, actual_label="suspicious", model_version="v2"),
    )

    stored = session.get(Feedback, case.id)
    assert stored is not None
    assert stored.predicted_score == pytest.approx(0.92)
    assert stored.actual_label == "suspicious"
    assert stored.model_version == "v2"
