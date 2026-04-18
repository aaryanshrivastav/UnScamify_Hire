from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from uuid import UUID

from app.db.session import get_session
from app.schemas.evaluation import EvaluationCreate, EvaluationResult, FeedbackCreate
from app.services.feedback.ingestion import FeedbackIngestionService
from app.services.orchestration.analysis_orchestrator import FraudAnalysisOrchestrator

router = APIRouter()

orchestrator = FraudAnalysisOrchestrator()
feedback_service = FeedbackIngestionService()

@router.post("/", response_model=EvaluationResult, status_code=status.HTTP_201_CREATED)
def create_evaluation(
    *, session: Session = Depends(get_session), data: EvaluationCreate
):
    try:
        return orchestrator.analyze(session, data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.get("/{case_id}", response_model=EvaluationResult)
def get_evaluation(
    *, session: Session = Depends(get_session), case_id: UUID
):
    """Retrieves full analysis result for a specific case."""
    try:
        return orchestrator.load_case_result(session, case_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Case not found")

@router.post("/{case_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
def submit_feedback(
    *, session: Session = Depends(get_session), case_id: UUID, data: FeedbackCreate
):
    """Submits human verification result for a case."""
    feedback_service.ingest(session, case_id, data)
    return None
