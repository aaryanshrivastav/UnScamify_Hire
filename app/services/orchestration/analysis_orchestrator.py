from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlmodel import Session

from app.core.config import settings
from app.ml.extractors.url_extractor import URLExtractor
from app.ml.services.meta_model_service import MetaModelService
from app.ml.services.text_model_service import TextModelService
from app.models.audit import EvaluationInput, EvaluationScore
from app.models.case import Case
from app.schemas.evaluation import (
    AnalysisTraceEntry,
    EvaluationCreate,
    EvaluationResult,
    RiskSignal,
)
from app.services.entities.db_service import EntityDBService
from app.services.entities.extractor import EntityExtractor
from app.services.entities.schemas import EntityType, ExtractedEntity
from app.services.scoring.company_consistency import CompanyConsistencyEngine
from app.services.scoring.confidence_engine import ConfidenceEngine
from app.services.scoring.explanation_engine import ExplanationEngine
from app.services.scoring.schemas import (
    CaseExplanation,
    ConfidenceResult,
    MLScoringResult,
    ScoringResult,
)
from app.services.scoring.text_rules import TextRuleEngine
from app.services.scoring.url_rules import URLRuleEngine
from app.services.validation.engine import ValidationEngine
from app.services.validation.schemas import ValidationResult


@dataclass
class _OrchestrationOutcome:
    case: Case
    validation_results: Dict[str, ValidationResult]
    sub_scores: Dict[str, float]
    signals: List[RiskSignal]
    trace: List[AnalysisTraceEntry]
    confidence: ConfidenceResult
    explanation: CaseExplanation
    analysis_method: Optional[str]


class FraudAnalysisOrchestrator:
    """
    Runs the full fraud analysis pipeline synchronously.

    The service keeps each stage isolated so that skipped modalities,
    validation failures, and score contributions are easy to trace.
    """

    def __init__(
        self,
        *,
        validation_engine: Optional[ValidationEngine] = None,
        entity_extractor: Optional[EntityExtractor] = None,
        url_extractor: Optional[URLExtractor] = None,
        text_rule_engine: Optional[TextRuleEngine] = None,
        url_rule_engine: Optional[URLRuleEngine] = None,
        company_engine: Optional[CompanyConsistencyEngine] = None,
        confidence_engine: Optional[ConfidenceEngine] = None,
        explanation_engine: Optional[ExplanationEngine] = None,
        text_model_service: Optional[TextModelService] = None,
        meta_model_service: Optional[MetaModelService] = None,
    ):
        self.validation_engine = validation_engine or ValidationEngine()
        self.entity_extractor = entity_extractor or EntityExtractor()
        self.url_extractor = url_extractor or URLExtractor()
        self.text_rule_engine = text_rule_engine or TextRuleEngine()
        self.url_rule_engine = url_rule_engine or URLRuleEngine()
        self.company_engine = company_engine or CompanyConsistencyEngine()
        self.confidence_engine = confidence_engine or ConfidenceEngine()
        self.explanation_engine = explanation_engine or ExplanationEngine()
        self.text_model_service = text_model_service or TextModelService(settings.ML_MODEL_PATH)
        self.meta_model_service = meta_model_service or MetaModelService(settings.META_MODEL_PATH)

    def analyze(self, session: Session, request: EvaluationCreate) -> EvaluationResult:
        outcome = self._run_pipeline(session, request)
        self._persist_outcome(session, request, outcome)
        return self._build_result(outcome)

    def load_case_result(self, session: Session, case_id: UUID) -> EvaluationResult:
        case = session.get(Case, case_id)
        if not case:
            raise ValueError("Case not found")

        score_row = session.get(EvaluationScore, case_id)
        input_row = session.get(EvaluationInput, case_id)

        trace = [
            AnalysisTraceEntry(
                step="case_lookup",
                status="ok",
                detail="Loaded case from persistence",
                data={
                    "case_id": str(case.id),
                    "status": case.status,
                    "created_at": case.created_at.isoformat(),
                },
            )
        ]

        signals: List[RiskSignal] = []
        sub_scores: Dict[str, float] = {}
        validation_results: Dict[str, ValidationResult] = {}
        confidence = ConfidenceResult(score=0.0, level="low", reasons=["No analysis artifacts were stored yet"])
        explanation = CaseExplanation(summary="No analysis artifacts were stored yet.", primary_signals=[])
        analysis_method: Optional[str] = None

        if score_row:
            trace.append(
                AnalysisTraceEntry(
                    step="score_lookup",
                    status="ok",
                    detail="Loaded stored analysis summary",
                    data={
                        "rule_details": score_row.rule_details,
                        "ml_details": score_row.ml_details,
                    },
                )
            )
            for entry in score_row.rule_details.get("trace", []):
                trace.append(AnalysisTraceEntry.model_validate(entry))
            sub_scores = {
                "url": score_row.rule_details.get("sub_scores", {}).get("url", 0.0),
                "text_rule": score_row.rule_details.get("sub_scores", {}).get("text_rule", 0.0),
                "text_ml": score_row.rule_details.get("sub_scores", {}).get("text_ml", 0.0),
                "entity": score_row.rule_details.get("sub_scores", {}).get("entity", 0.0),
                "company": score_row.rule_details.get("sub_scores", {}).get("company", 0.0),
            }
            validation_results = {}
            for key, payload in score_row.rule_details.get("validation_results", {}).items():
                validation_results[key] = ValidationResult.model_validate(payload)

            signals = [
                RiskSignal(**signal)
                for signal in score_row.rule_details.get("signals", [])
            ]
            confidence = ConfidenceResult.model_validate(score_row.rule_details.get("confidence", confidence.model_dump()))
            explanation = CaseExplanation.model_validate(score_row.rule_details.get("explanation", explanation.model_dump()))
            analysis_method = score_row.rule_details.get("analysis_method")
        elif input_row:
            trace.append(
                AnalysisTraceEntry(
                    step="request_lookup",
                    status="warning",
                    detail="Stored request was found but no scoring artifact existed yet",
                    data={"payload": input_row.payload},
                )
            )

        return EvaluationResult(
            case_id=case.id,
            status=case.status,
            final_score=case.final_score,
            final_label=case.final_label,
            signals=signals,
            created_at=case.created_at,
            confidence=confidence,
            explanation=explanation,
            analysis_trace=trace,
            sub_scores=sub_scores,
            validation_results=validation_results,
            analysis_method=analysis_method,
            requires_human_review=case.status == "flagging_required",
        )

    def _run_pipeline(self, session: Session, request: EvaluationCreate) -> _OrchestrationOutcome:
        trace: List[AnalysisTraceEntry] = []

        def add_trace(step: str, status: str, detail: str, **data: Any) -> None:
            trace.append(
                AnalysisTraceEntry(
                    step=step,
                    status=status,
                    detail=detail,
                    data=data,
                )
            )

        payload = request.model_dump()
        case = Case(
            external_id=request.external_id,
            status="processing",
            final_score=0.0,
            final_label="pending",
        )
        session.add(case)
        session.commit()
        session.refresh(case)
        add_trace("case_created", "ok", "Created case record", case_id=str(case.id))

        session.add(EvaluationInput(case_id=case.id, payload=payload))
        session.commit()
        add_trace("request_stored", "ok", "Stored raw request payload")

        validation_results = self.validation_engine.validate_input(payload)
        aggregate_confidence = self.validation_engine.get_aggregate_confidence(validation_results)
        add_trace(
            "validation",
            "ok",
            "Validated request fields",
            aggregate_confidence=aggregate_confidence,
            fields={
                name: {
                    "is_pass": result.is_pass,
                    "quality_score": result.quality_score,
                    "flags": result.flags,
                    "error_message": result.error_message,
                }
                for name, result in validation_results.items()
            },
        )

        title = request.title or ""
        description = request.description or ""
        user_text = request.user_text or request.metadata.get("user_text", "")
        ocr_text = request.ocr_text or request.metadata.get("ocr_text", "")
        company = request.company or ""
        url = request.url or request.metadata.get("url")
        if not url:
            urls = request.metadata.get("urls") or []
            url = urls[0] if urls else None

        score_inputs: Dict[str, float] = {}
        source_confidences: Dict[str, float] = {}

        # Text rule scoring is the primary modality for this product.
        if title or description:
            text_rule_result = self.text_rule_engine.score(title, description)
            score_inputs["text_rule"] = text_rule_result.total_score
            source_confidences["text_rule"] = aggregate_confidence or 0.0
            add_trace(
                "text_rules",
                "ok",
                "Computed deterministic text risk",
                total_score=text_rule_result.total_score,
                hits=[hit.model_dump() for hit in text_rule_result.hits],
            )
        else:
            text_rule_result = None
            add_trace("text_rules", "skipped", "No title or description supplied")

        text_ml_result = None
        combined_text = " ".join(part for part in [title, description, user_text] if part).strip()
        if combined_text:
            ml_output = self.text_model_service.predict_explainable(combined_text)
            if "error" not in ml_output:
                text_ml_result = MLScoringResult(
                    ml_score=ml_output["ml_score"],
                    is_scam=ml_output["is_scam"],
                    confidence=ml_output["confidence"],
                    top_features=[
                        {"feature": item["feature"], "contribution_score": item["contribution_score"]}
                        for item in ml_output.get("top_features", [])
                    ],
                )
                score_inputs["text_ml"] = text_ml_result.ml_score
                source_confidences["text_ml"] = text_ml_result.confidence
                add_trace(
                    "text_ml",
                    "ok",
                    "Computed ML text risk",
                    ml_score=text_ml_result.ml_score,
                    confidence=text_ml_result.confidence,
                    top_features=[feature.model_dump() for feature in text_ml_result.top_features],
                )
            else:
                add_trace("text_ml", "skipped", "Text model unavailable", error=ml_output.get("error"))
        else:
            add_trace("text_ml", "skipped", "No text was available for ML scoring")

        url_result = None
        if url:
            url_validation = self.validation_engine.url_v.validate(url)
            add_trace(
                "url_validation",
                "ok" if url_validation.is_pass else "warning",
                "Validated URL input",
                quality_score=url_validation.quality_score,
                flags=url_validation.flags,
                cleaned_value=url_validation.cleaned_value,
            )
            if url_validation.is_pass and url_validation.cleaned_value:
                url_features = self.url_extractor.extract(url_validation.cleaned_value)
                url_result = self.url_rule_engine.score(url_features)
                score_inputs["url"] = url_result.total_score
                source_confidences["url"] = url_validation.quality_score
                add_trace(
                    "url_rules",
                    "ok",
                    "Computed URL risk",
                    total_score=url_result.total_score,
                    hits=[hit.model_dump() for hit in url_result.hits],
                    features=url_features,
                )
            else:
                add_trace("url_rules", "skipped", "URL was present but failed validation")
        else:
            add_trace("url_rules", "skipped", "No URL supplied")

        extracted_entities = self.entity_extractor.extract_all(
            user_text=" ".join(part for part in [title, description, user_text] if part),
            ocr_text=ocr_text,
            company_name=company,
            urls=[url] if url else None,
        )
        entity_result = None
        if extracted_entities.entities:
            entity_result = self._score_entities(session, case.id, extracted_entities.entities)
            score_inputs["entity"] = entity_result["historical_risk"]
            source_confidences["entity"] = 1.0 if entity_result["historical_risk"] > 0 else aggregate_confidence or 0.5
            add_trace(
                "entity_history",
                "ok",
                "Computed historical entity risk",
                historical_risk=entity_result["historical_risk"],
                entities=[entity.model_dump() for entity in extracted_entities.entities],
            )
        else:
            add_trace("entity_history", "skipped", "No entities could be extracted")

        domains = self._collect_values(request.domains, extracted_entities.entities, EntityType.DOMAIN)
        emails = self._collect_values(request.emails, extracted_entities.entities, EntityType.EMAIL)
        company_result = None
        if company:
            company_result = self.company_engine.score(
                company_name=company,
                domains=domains,
                emails=emails,
                ocr_text=ocr_text,
            )
            score_inputs["company"] = company_result.total_score
            source_confidences["company"] = validation_results["company"].quality_score
            add_trace(
                "company_consistency",
                "ok",
                "Computed company consistency risk",
                total_score=company_result.total_score,
                hits=[hit.model_dump() for hit in company_result.hits],
                domains=domains,
                emails=emails,
            )
        else:
            add_trace("company_consistency", "skipped", "No company supplied")

        final_result = self.meta_model_service.predict_final_risk(
            url_score=score_inputs.get("url", 0.0),
            text_rule_score=score_inputs.get("text_rule", 0.0),
            text_ml_score=score_inputs.get("text_ml", 0.0),
            entity_score=score_inputs.get("entity", 0.0),
            company_score=score_inputs.get("company", 0.0),
            available_features=list(score_inputs.keys()),
        )

        final_score = float(final_result.get("final_score", 0.0))
        if "error" in final_result:
            final_score = self._weighted_average(score_inputs)
            analysis_method = "weighted_average_fallback"
        else:
            analysis_method = final_result.get("method")

        if final_score >= 0.7:
            final_label = "high_risk"
        elif final_score >= 0.3:
            final_label = "suspicious"
        else:
            final_label = "clear"

        confidence = self.confidence_engine.calculate(
            sub_scores=score_inputs,
            source_confidences=source_confidences,
            has_history=bool(entity_result and entity_result["historical_risk"] > 0),
        )

        explanation = self.explanation_engine.generate(
            final_score=final_score,
            url_result=url_result,
            text_rule_result=text_rule_result,
            text_ml_result=text_ml_result,
            company_result=company_result,
            entity_score=score_inputs.get("entity", 0.0),
            confidence_result=confidence,
        )

        signals = self._build_signals(
            url_result=url_result,
            text_rule_result=text_rule_result,
            company_result=company_result,
            text_ml_result=text_ml_result,
            entity_score=score_inputs.get("entity", 0.0),
        )

        requires_human_review = final_label == "high_risk"
        case.status = "flagging_required" if requires_human_review else "analyzed"
        case.final_score = round(final_score, 4)
        case.final_label = final_label
        case.updated_at = datetime.utcnow()

        return _OrchestrationOutcome(
            case=case,
            validation_results=validation_results,
            sub_scores=score_inputs,
            signals=signals,
            trace=trace,
            confidence=confidence,
            explanation=explanation,
            analysis_method=analysis_method,
        )

    def _persist_outcome(self, session: Session, request: EvaluationCreate, outcome: _OrchestrationOutcome) -> None:
        session.add(outcome.case)
        session.commit()
        session.refresh(outcome.case)

        session.add(
            EvaluationScore(
                case_id=outcome.case.id,
                rule_score=outcome.sub_scores.get("text_rule", 0.0),
                ml_score=outcome.sub_scores.get("text_ml", 0.0),
                rule_details={
                    "validation_results": {
                        key: value.model_dump() for key, value in outcome.validation_results.items()
                    },
                    "sub_scores": outcome.sub_scores,
                    "signals": [signal.model_dump() for signal in outcome.signals],
                    "confidence": outcome.confidence.model_dump(),
                    "explanation": outcome.explanation.model_dump(),
                    "analysis_method": outcome.analysis_method,
                    "trace": [entry.model_dump() for entry in outcome.trace],
                },
                ml_details={
                    "final_score": outcome.case.final_score,
                    "final_label": outcome.case.final_label,
                },
            )
        )
        session.commit()

    def _build_result(self, outcome: _OrchestrationOutcome) -> EvaluationResult:
        return EvaluationResult(
            case_id=outcome.case.id,
            status=outcome.case.status,
            final_score=outcome.case.final_score,
            final_label=outcome.case.final_label,
            signals=outcome.signals,
            created_at=outcome.case.created_at,
            confidence=outcome.confidence,
            explanation=outcome.explanation,
            analysis_trace=outcome.trace,
            sub_scores=outcome.sub_scores,
            validation_results=outcome.validation_results,
            analysis_method=outcome.analysis_method,
            requires_human_review=outcome.case.status == "flagging_required",
        )

    def _score_entities(self, session: Session, case_id: UUID, entities: List[ExtractedEntity]) -> Dict[str, Any]:
        historical_risk = EntityDBService.calculate_max_historical_risk(session, entities)
        for entity in entities:
            db_entity = EntityDBService.upsert_entity(session, entity.type.value, entity.value)
            EntityDBService.link_entity_to_case(session, db_entity.id, case_id)
        return {
            "historical_risk": historical_risk,
            "entities": [entity.model_dump() for entity in entities],
        }

    def _collect_values(
        self,
        supplied_values: List[str],
        entities: List[ExtractedEntity],
        entity_type: EntityType,
    ) -> List[str]:
        values = [value.strip().lower() for value in supplied_values if value and value.strip()]
        values.extend(entity.value for entity in entities if entity.type == entity_type)
        deduped: List[str] = []
        for value in values:
            if value not in deduped:
                deduped.append(value)
        return deduped

    def _build_signals(
        self,
        *,
        url_result: Optional[ScoringResult],
        text_rule_result: Optional[ScoringResult],
        company_result: Optional[ScoringResult],
        text_ml_result: Optional[MLScoringResult],
        entity_score: float,
    ) -> List[RiskSignal]:
        signals: List[RiskSignal] = []

        for result in [url_result, text_rule_result, company_result]:
            if not result:
                continue
            for hit in result.hits:
                signals.append(
                    RiskSignal(
                        code=hit.rule_id,
                        score=abs(hit.impact),
                        description=hit.description,
                    )
                )

        if text_ml_result and text_ml_result.is_scam:
            for feature in text_ml_result.top_features[:3]:
                signals.append(
                    RiskSignal(
                        code=f"ML_{feature.feature.upper()}",
                        score=min(1.0, abs(feature.contribution_score)),
                        description=f"ML feature contribution from '{feature.feature}'",
                    )
                )

        if entity_score > 0:
            signals.append(
                RiskSignal(
                    code="ENTITY_HISTORY",
                    score=entity_score,
                    description="Historical entity risk found in the case database.",
                )
            )

        return signals[:10]

    def _weighted_average(self, scores: Dict[str, float]) -> float:
        if not scores:
            return 0.0
        weights = {
            "url": 0.15,
            "text_rule": 0.25,
            "text_ml": 0.2,
            "entity": 0.2,
            "company": 0.2,
        }
        numerator = 0.0
        denominator = 0.0
        for key, score in scores.items():
            weight = weights.get(key, 0.0)
            numerator += score * weight
            denominator += weight
        if denominator <= 0.0:
            return 0.0
        return round(max(0.0, min(1.0, numerator / denominator)), 4)
