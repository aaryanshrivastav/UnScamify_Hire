# Testing Strategy

This project should keep testing practical for the MVP: fast unit tests for scoring and validation behavior, focused integration tests for request lifecycles, and a small number of model artifact checks so releases can move without guesswork.

## 1. Test Layers

Unit tests should cover deterministic logic with no database, network, OCR engine download, or long model training. These are the first line of defense for validation regressions, feature extraction drift, and scoring rule changes.

Service integration tests should cover modules that collaborate across boundaries, using in-memory SQLite and mocked model/OCR services where possible. These tests prove that orchestration, entity history, feedback ingestion, and result persistence still fit together.

API/contract tests should cover the public endpoints and response shapes. Keep them few, but make them representative: one successful analysis, one lookup, one feedback submission, one not-found path, and one validation error.

Model pipeline smoke tests should stay small and synthetic. They should prove that training produces loadable artifacts, registry resolution works, and inference returns the expected keys. Detailed ML quality evaluation belongs in batch retraining reports, not the normal MVP test suite.

Frontend smoke tests should verify the app route and assets exist. Browser-level tests can wait until the UI flow grows more complex or a CI browser runner is added.

## 2. Unit Tests To Prioritize

Validation layer:
- Missing optional URL returns a soft validation result, while malformed supplied URL fails.
- Short or spammy text lowers quality and exposes stable flags.
- Generic or empty company names produce expected quality/flag behavior.
- Aggregate validation confidence changes when inputs degrade.

Feature extraction:
- URL extractor handles HTTPS, raw IPs, shorteners, digit ratio, entropy, and suspicious keywords.
- Entity extractor normalizes email, phone, domain, and company consistently.
- Text preprocessing keeps model-facing normalization stable for obvious scam terms.

Scoring modules:
- Text rules fire for urgency, payment bait, off-platform redirects, low-entry claims, and excessive punctuation.
- URL rules score raw IP, no HTTPS, high entropy, suspicious keywords, and shorteners.
- Company consistency distinguishes domain affinity, domain mismatch, public email provider use, and OCR mismatch.
- Confidence engine reacts to low density, poor source quality, and signal disagreement.
- Explanation engine ranks strongest signals and includes confidence context.

Feedback:
- Feedback label normalization accepts only `fraud`, `suspicious`, and `clear`.
- Feedback stores predicted score, predicted label, actual label, model version, reviewer note, and timestamps.
- Re-submitting feedback for the same case updates the existing row.

## 3. Integration Tests To Prioritize

Analysis orchestration:
- A full request creates a case, stores raw input, runs available modalities, skips missing modalities, persists scores, and returns traceable output.
- A request without URL/OCR still completes and records skipped steps.
- Model unavailable paths fall back cleanly without failing the case.
- `GET /evaluations/{case_id}` reloads stored analysis details.

API endpoints:
- `POST /api/v1/evaluations/` returns `case_id`, `final_score`, `final_label`, `signals`, `confidence`, `explanation`, and `analysis_trace`.
- `GET /api/v1/evaluations/{case_id}` returns 404 for unknown cases.
- `POST /api/v1/evaluations/{case_id}/feedback` stores feedback for known cases and returns 404 for unknown cases.
- Invalid feedback labels and out-of-range predicted scores return validation errors.

Persistence:
- Entity history risk is computed from prior labeled cases.
- Entity links are idempotent for repeated case/entity pairs.
- Feedback rows are retraining-friendly and join cleanly to cases.

Model registry:
- Direct `.joblib` paths remain loadable for local smoke tests.
- Registry directories resolve active model artifacts.
- Missing registry artifacts fall back predictably.

## 4. Sample Pytest Structure

```text
tests/
  conftest.py
  test_frontend.py
  api/
    test_evaluations_api.py
    test_feedback_api.py
  ml/
    test_text_preprocessor.py
    test_url_extractor.py
    test_model_pipeline.py
    test_model_registry.py
    test_inference_explainability.py
    test_meta_model.py
  services/
    test_validation.py
    test_text_rules.py
    test_url_rules.py
    test_company_consistency.py
    test_confidence_engine.py
    test_explanation_engine.py
    test_entity_extractor.py
    test_entity_db.py
    test_feedback_ingestion.py
    test_orchestration.py
    test_ocr.py
```

Recommended fixtures:

```python
import pytest
from sqlmodel import SQLModel, Session, create_engine


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def sample_request_payload():
    return {
        "external_id": "job-123",
        "title": "URGENT remote assistant needed",
        "company": "Acme Corp",
        "description": "Daily pay available after Telegram onboarding. No experience needed.",
        "location": "Remote",
        "url": "https://acme-careers.example/job-offer",
        "emails": ["recruiter@gmail.com"],
        "domains": ["acme-careers.example"],
        "metadata": {"source": "pytest"},
    }
```

Release confidence rule:
- Run all unit and service integration tests on every change.
- Run model pipeline smoke tests before model artifact or registry changes.
- Add an API contract test whenever a request/response schema changes.
- Add a regression test before changing any fraud signal threshold or label mapping.
