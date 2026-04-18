import pytest
from sqlmodel import SQLModel, Session, create_engine

from app.models import audit, case, entity, feedback  # noqa: F401
from app.schemas.evaluation import EvaluationCreate
from app.services.orchestration.analysis_orchestrator import FraudAnalysisOrchestrator
from app.services.scoring.company_consistency import CompanyConsistencyEngine
from app.services.scoring.confidence_engine import ConfidenceEngine
from app.services.scoring.explanation_engine import ExplanationEngine
from app.services.scoring.text_rules import TextRuleEngine
from app.services.scoring.url_rules import URLRuleEngine
from app.services.validation.engine import ValidationEngine


class FakeTextModelService:
    def predict_explainable(self, text: str, top_n: int = 5):
        return {
            "ml_score": 0.91,
            "is_scam": True,
            "confidence": 0.88,
            "top_features": [
                {"feature": "telegram", "contribution_score": 2.2},
                {"feature": "urgent", "contribution_score": 1.7},
            ],
        }


class FakeMetaModelService:
    def predict_final_risk(self, **kwargs):
        return {"final_score": 0.84, "is_scam": True, "method": "unit-test"}


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def orchestrator():
    return FraudAnalysisOrchestrator(
        validation_engine=ValidationEngine(),
        text_rule_engine=TextRuleEngine(),
        url_rule_engine=URLRuleEngine(),
        company_engine=CompanyConsistencyEngine(),
        confidence_engine=ConfidenceEngine(),
        explanation_engine=ExplanationEngine(),
        text_model_service=FakeTextModelService(),
        meta_model_service=FakeMetaModelService(),
    )


def test_orchestrator_produces_complete_analysis(session, orchestrator):
    request = EvaluationCreate(
        external_id="job-123",
        title="URGENT HIRING NOW!!!",
        company="Acme Corp",
        description=(
            "Join our remote team today. We offer daily pay, Telegram onboarding, "
            "and no experience needed for this urgent hiring opportunity."
        ),
        location="Remote",
        url="https://192.168.0.4/login-now",
        ocr_text="This posting mentions a different company entirely",
        emails=["recruiter@gmail.com"],
        domains=["random-careers.net"],
        metadata={"source": "unit-test"},
    )

    result = orchestrator.analyze(session, request)

    assert result.case_id is not None
    assert result.final_score == pytest.approx(0.84)
    assert result.final_label == "high_risk"
    assert result.status == "flagging_required"
    assert result.requires_human_review is True
    assert result.confidence is not None
    assert result.explanation is not None
    assert result.analysis_trace
    assert "text_rule" in result.sub_scores
    assert "company" in result.sub_scores
    assert any(signal.code == "PAYMENT_BAIT" for signal in result.signals)
    assert any(entry.step == "url_rules" for entry in result.analysis_trace)

    loaded = orchestrator.load_case_result(session, result.case_id)
    assert loaded.final_score == pytest.approx(0.84)
    assert loaded.final_label == "high_risk"
    assert loaded.signals
    assert loaded.analysis_trace
