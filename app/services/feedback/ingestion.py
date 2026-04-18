from __future__ import annotations

from datetime import datetime
from typing import Dict, Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlmodel import Session

from app.models.case import Case
from app.models.feedback import Feedback
from app.schemas.evaluation import FeedbackCreate


class FeedbackIngestionService:
    """
    Persists reviewer feedback in a retraining-friendly form.

    The row keeps both the human label and the model prediction context so
    later jobs can join feedback directly to the analyzed case.
    """

    VALID_LABELS = {"fraud", "clear", "suspicious"}

    def ingest(self, session: Session, case_id: UUID, data: FeedbackCreate) -> Dict[str, Any]:
        case = session.get(Case, case_id)
        if not case:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")

        normalized_label = self._normalize_label(data.actual_label)
        self._validate_label(normalized_label)
        
        # Retroactively update case label so entity memory system learns from it
        case.final_label = normalized_label

        feedback = session.get(Feedback, case_id)
        if feedback:
            feedback.predicted_score = data.predicted_score
            feedback.predicted_label = case.final_label
            feedback.actual_label = normalized_label
            feedback.model_version = data.model_version
            feedback.comment = data.comment
            feedback.user_id = data.user_id
            feedback.updated_at = datetime.utcnow()
        else:
            feedback = Feedback(
                case_id=case_id,
                predicted_score=data.predicted_score,
                predicted_label=case.final_label,
                actual_label=normalized_label,
                model_version=data.model_version,
                comment=data.comment,
                user_id=data.user_id,
            )
            session.add(feedback)

        session.commit()
        session.refresh(feedback)
        session.refresh(case)

        return {
            "case_id": str(case_id),
            "predicted_score": feedback.predicted_score,
            "predicted_label": feedback.predicted_label,
            "actual_label": feedback.actual_label,
            "model_version": feedback.model_version,
            "created_at": feedback.created_at,
            "updated_at": feedback.updated_at,
        }

    def _normalize_label(self, label: str) -> str:
        return label.strip().lower()

    def _validate_label(self, label: str) -> None:
        if label not in self.VALID_LABELS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"actual_label must be one of: {', '.join(sorted(self.VALID_LABELS))}",
            )
