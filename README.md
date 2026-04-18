# UnScammify:Hire

UnScammify:Hire helps teams identify hiring scams and verify whether a company appears trustworthy before time, money, or candidate data is lost.

## What It Does

Given a job post (and optional URL, emails, domains, and screenshot OCR text), the platform returns:

- A trust risk score from 0 to 1
- A final label such as fraud, suspicious, or clear
- Confidence level for decision quality
- Human-readable top signals that explain why
- A feedback endpoint for continuous model improvement

## Why It Matters

Hiring scams are fast, adaptive, and expensive. UnScammify:Hire combines rules, machine learning, and explainability so recruiters and operations teams can quickly decide whether a company and posting look legitimate.

## Detection Pipeline

```
Raw Input (text, URL, company, screenshot)
         │
         ▼
   [Validation Layer]  ──────────── rejects malformed inputs early
         │
         ▼
   [OCR Extractor]  ─────────────── extracts text from screenshots
         │
         ▼
   [Entity Extractor]  ──────────── domains, emails, phones, company
         │
     ┌───┴────────────────────────────────────────────┐
     │                                                │
[Scoring Engines]                              [Entity Memory]
  ├── URL Risk Rules                           historical risk
  ├── Text Rule Engine                         from PostgreSQL
  ├── Text ML Scoring (TF-IDF + LR)
  └── Company Consistency Engine
     │
     ▼
[Meta-Model Aggregator]  ─────────── learns optimal signal weighting
     │
     ▼
[Confidence Engine]  ──────────────── data density + dissonance check
     │
     ▼
[Explanation Engine]  ─────────────── top-5 grounded human-readable signals
     │
     ▼
   Final Verdict: { final_score, confidence, label, explanation }
```

---

## Architecture

```
scamhire/
├── app/
│   ├── api/v1/            # FastAPI routers (cases, feedback, entities)
│   ├── core/              # Config, settings, DB session
│   ├── db/                # Database initialization helpers
│   ├── frontend/          # Static frontend (served via /app)
│   ├── ml/
│   │   ├── extractors/    # Entity extraction logic
│   │   ├── models/        # Serialized .joblib artifacts + registry.json
│   │   ├── pipelines/     # train_text_model.py, train_meta_model.py, export_feedback.py
│   │   ├── preprocessing/ # TextPreprocessor (normalization, tokenization)
│   │   └── services/      # TextModelService, MetaModelService
│   ├── models/            # SQLModel table definitions (Case, Feedback, Audit, Entity)
│   ├── schemas/           # Pydantic request/response schemas
│   └── services/
│       ├── entities/      # EntityExtractor, EntityDBService
│       ├── ocr/           # OCR pipeline (EasyOCR)
│       ├── orchestration/ # CaseEvaluator orchestrator
│       ├── scoring/       # URL, Text, Company, Confidence, Explanation engines
│       └── validation/    # Input validation layer
├── tests/
│   ├── ml/                # Model pipeline and registry tests
│   └── services/          # Scoring engine and entity service tests
├── .env.example
├── requirements.txt
└── TESTING_STRATEGY.md
```

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **API** | FastAPI 0.110 |
| **ORM / DB** | SQLModel + PostgreSQL |
| **Migrations** | Alembic |
| **ML** | Scikit-learn (TF-IDF + Logistic Regression) |
| **OCR** | EasyOCR + OpenCV |
| **NLP** | NLTK |
| **Serialization** | Joblib |
| **Testing** | Pytest |
| **Runtime** | Python 3.11 |

---

## Scoring Subsystems

| Engine | Signal | Output |
| :--- | :--- | :--- |
| **URL Risk** | IP hosts, suspicious TLDs, long paths | `url_score [0–1]` |
| **Text Rules** | Urgency keywords, payment requests | `text_rule_score [0–1]` |
| **Text ML** | TF-IDF + Logistic Regression on cleaned text | `text_ml_score [0–1]` + top features |
| **Company Consistency** | Domain affinity, generic providers, OCR cross-check | `company_score [0–1]` |
| **Entity Memory** | Historical scam ratio across cases | `entity_score [0–1]` |
| **Meta-Model** | Learned aggregation of all above scores | `final_score [0–1]` |
| **Confidence** | Data density + signal dissonance | `confidence [0–1]` + level |
| **Explanation** | Top-5 impact-ranked fraud signals | `CaseExplanation` |

---

## Getting Started

### 1. Clone & Set Up Environment

```bash
git clone https://github.com/aaryanshrivastav/UnScamify_Hire.git
cd UnScamify_Hire

python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your PostgreSQL credentials and settings
```

### 3. Set Up the Database

```bash
alembic upgrade head
```

### 4. (Optional) Bootstrap ML Models

Train the text classifier on your labeled data:
```bash
python -m app.ml.pipelines.train_text_model data/text_training_data.csv
```

Train the meta-model aggregator:
```bash
python -m app.ml.pipelines.train_meta_model data/meta_training_data.csv
```

Update `app/ml/models/registry.json` to point to the new versioned artifact files.

### 5. Run the API

```bash
uvicorn app.main:app --reload
```

- **API Docs**: http://localhost:8000/api/v1/docs
- **Frontend**: http://localhost:8000/app
- **Health Check**: http://localhost:8000/health

---

## Running Tests

```bash
pytest tests/
```

Test coverage spans entity extraction, all scoring engines, ML pipeline smoke tests, confidence logic, explanation generation, and model registry loading.

---

## MVP Deployment

The recommended MVP deployment path is Docker Compose with one FastAPI container and one PostgreSQL container:

```bash
cp .env.example .env
docker compose up --build -d
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for architecture, environment variables, OCR options, and the production checklist.

---

## Model Retraining Workflow

1. **Export labeled feedback from DB to CSV:**
   ```bash
   python -m app.ml.pipelines.export_feedback
   ```

2. **Retrain models (versioned timestamped artifacts are created automatically):**
   ```bash
   python -m app.ml.pipelines.train_text_model data/retraining/text_training_data.csv
   python -m app.ml.pipelines.train_meta_model data/retraining/meta_training_data.csv
   ```

3. **Promote new model by updating the registry:**
   ```json
   // app/ml/models/registry.json
   {
     "text_model": "text_model_v20260418_103022.joblib",
     "meta_model": "meta_model_v20260418_103055.joblib"
   }
   ```

4. **Rollback** by simply pointing the registry back at an older filename and restarting.

---

## Key Design Decisions

- **No online learning** — all retraining is manual, batch-triggered, and supervised to prevent drift from bad labels.
- **Linear models first** — Logistic Regression provides interpretable coefficients, auditable predictions, and robust performance at low data volumes. The pipeline is architected for LightGBM / XGBoost promotion.
- **Explainability by default** — every verdict includes `primary_signals` (grounded in actual rule hits and model feature weights), not LLM-generated summaries.
- **Confidence as a first-class citizen** — a low-data or high-dissonance case is flagged for mandatory human review regardless of risk score.

---

## License

See the [MIT License](LICENSE) for details.
