# MVP Deployment Setup

This deployment path is intentionally small: one FastAPI container, one PostgreSQL container, a persistent database volume, and optional mounted model artifacts. It is enough for an MVP release without introducing queues, workers, Kubernetes, object stores, or distributed serving.

## 1. Deployment Architecture

Runtime services:

- `web`: FastAPI app serving the API and static MVP frontend at `/app`.
- `db`: PostgreSQL 16 with a named Docker volume for persistent data.
- `models`: local `./app/ml/models` directory mounted read-only into the container.

Request flow:

```text
Browser or API client
  -> FastAPI web container
  -> SQLModel service layer
  -> PostgreSQL container
```

OCR is disabled by default. For the MVP, screenshot text can be supplied as `ocr_text` from the client. If server-side OCR is required later, build with `REQUIREMENTS_FILE=requirements-ocr.txt` and set `ENABLE_OCR=true`.

## 2. Environment Setup

Copy the example environment file:

```bash
cp .env.example .env
```

Minimum production values:

```env
ENVIRONMENT=production
SECRET_KEY=replace-with-a-long-random-value
POSTGRES_USER=scamhire
POSTGRES_PASSWORD=replace-with-a-strong-password
POSTGRES_DB=fraud_db
APP_PORT=8000
ENABLE_OCR=false
ML_MODEL_PATH=./app/ml/models
META_MODEL_PATH=./app/ml/models
```

For Docker Compose, `DATABASE_URL` is set automatically for the `web` service. For a managed PostgreSQL database, set `DATABASE_URL` directly to the provider connection string and remove or ignore the `db` service.

## 3. Docker Deploy Plan

Local or single-VM MVP deployment:

```bash
docker compose up --build -d
```

Open:

```text
http://localhost:8000/app
http://localhost:8000/health
http://localhost:8000/api/v1/openapi.json
```

Stop:

```bash
docker compose down
```

Stop and delete database volume:

```bash
docker compose down -v
```

Enable optional OCR dependencies:

```bash
REQUIREMENTS_FILE=requirements-ocr.txt ENABLE_OCR=true docker compose up --build -d
```

Database initialization:

- The MVP container runs `python -m app.db.init_db` before starting Uvicorn.
- This creates SQLModel tables if they do not exist.
- When the schema becomes more stable, replace this startup initializer with Alembic migrations.

Model artifacts:

- The app can run without model binaries because model services have deterministic fallbacks.
- For real scoring, place versioned artifacts in `app/ml/models`.
- Keep `app/ml/models/registry.json` pointed at the active versions.
- Compose mounts `./app/ml/models` read-only at runtime.

## 4. Production Checklist

Before first production launch:

- Set `ENVIRONMENT=production`.
- Replace `SECRET_KEY`.
- Replace the default PostgreSQL username and password.
- Confirm `/health` returns `{"status": "healthy"}`.
- Confirm `/app` loads the MVP frontend.
- Confirm `POST /api/v1/evaluations/` creates a case.
- Confirm feedback submission writes to PostgreSQL.
- Back up the PostgreSQL volume or use a managed PostgreSQL backup policy.
- Keep `ENABLE_OCR=false` unless the OCR runtime has been explicitly tested.
- Mount or bake in only approved model artifacts.
- Store `.env` outside source control.
- Put the app behind HTTPS using the host platform, reverse proxy, or load balancer.
- Restrict database network access to the app host/container.
- Review logs after the first real analysis request.

Rollback:

- App rollback: redeploy the previous image or git revision.
- Model rollback: point `app/ml/models/registry.json` to the previous artifact and restart `web`.
- Database rollback: restore from PostgreSQL backup if schema/data migration caused the issue.

Suggested first production target:

- A single small VM or container platform instance running Docker Compose.
- PostgreSQL can run in Compose for the MVP, but managed PostgreSQL is the first upgrade if reliability matters.
