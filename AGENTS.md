# AGENTS.md

FastAPI "BFF" for rice-leaf disease prediction. Single small service, not a monorepo.

## Run

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env             # API_KEY wajib; DB_*, MINIO_*, GEMINI_API_KEY untuk fitur penuh
uvicorn main:app --reload        # http://127.0.0.1:8000
```

## Test

```bash
.venv/bin/python -m pytest       # 47 tests, no model/DB/MinIO/Gemini needed (all mocked)
.venv/bin/python -m pytest tests/test_predict.py::test_predict_success  # single test
```

No lint/typecheck config exists. Tests use `fastapi.testclient`; `PRELOAD_MODEL=false` is set in `tests/conftest.py` so the ONNX model is never loaded.

## Architecture

- `main.py` — `create_app()` factory, lifespan, middleware wiring, exception handlers. Module-level `app = create_app()` requires `API_KEY` at import time.
- `config.py` — Pydantic Settings (`pydantic-settings`). `API_KEY` is required; everything else has defaults. `get_settings()` is `lru_cache`d.
- `core/` — cross-cutting: JSON logging + request-id context, request metrics middleware, in-memory sliding-window rate limiter, API-key auth, error handlers, form/image validation.
- `routers/` — `predict`, `history`, `profile` (`/auth`, `/profile`), `health` (`/`, `/health`, `/ready`, `/metrics`).
- `services/ai_engine.py` — ONNX Runtime inference (`MobileNetV2_RiceLeaf.onnx`), lazy-loaded and guarded by a thread lock. `is_model_loaded()` drives `/ready`.
- `services/gemini_logic.py` — Indonesian advice. `healthy` returns a constant; missing key or Gemini failure returns a fallback string, never raises.
- `services/database.py` — **PostgreSQL** (`psycopg2`) with a connection context manager. Requires existing tables `users` (google_id, email, name, alamat, latitude, longitude) and `history_prediksi` (+ latitude/longitude). No migrations in repo. `ping()` backs `/ready`.
- `services/storage.py` — **MinIO** upload using AWS Signature V4. Sanitizes filenames, returns a generated object name, and never raises.
- `models.py` — Pydantic v2 models: `PredictionForm`, `AuthForm`, `ProfileUpdateForm`, responses, `HistoryItem`, `ProfileResponse`.

## Contracts & gotchas

- All endpoints require header `X-API-Key` equal to `API_KEY` env except `/`, `/health`, `/ready`, `/metrics`, and docs.
- `POST /predict` is `multipart/form-data`: `file`, `google_id`, `email`, `name`, optional `alamat`, `latitude`, `longitude`. Validation order: form (422) -> image type/size/integrity (415/413/400).
- `predicted_class == "unknown"` returns early with a fixed message; no user creation and no history save.
- Upload and history DB save are intentionally **non-fatal** (logged, prediction still 200). Gemini/user-creation failure and model failure return 500.
- Blocking I/O (Gemini, PostgreSQL, MinIO, inference) is wrapped in `asyncio.to_thread`; preserve that pattern.
- Rate limiting is in-memory and **per process** — not shared across uvicorn workers/replicas. Exempt paths are in `core/rate_limit.py`.
- Observability: JSON logs to stdout, `X-Request-ID` (honors incoming header), `X-Process-Time-Ms`, Prometheus metrics at `/metrics`. Request path labels use route templates, not raw URLs.
- Model format is ONNX. `railway.toml` downloads `$MODEL_URL` to `.onnx` at build; the Dockerfile also downloads via `ARG MODEL_URL`. `.env.example` uses `MODEL_PATH`/`MODEL_URL`. Do not commit model binaries (`*.onnx`, `*.keras`, `*.h5` are gitignored).
- `services/ai_engine.py` no longer imports TensorFlow/Keras; `CUDA_VISIBLE_DEVICES`/`TF_CPP_MIN_LOG_LEVEL` are not set anywhere. Trust `requirements.txt`, not old `.h5` references.
- `docker-compose.yml` targets the external `homelab-network` and Traefik; not used by tests.
- User-facing strings and comments are Indonesian.

## Conventions

- Response/request models live in `models.py` (Pydantic v2).
- New I/O must be non-blocking (`asyncio.to_thread`) and failures logged with `core.logging.get_logger`.
- When adding an endpoint, decide whether it needs `Depends(verify_api_key)` and whether it should be rate-limit exempt.
- Tests patch service functions at the router module level, e.g. `monkeypatch.setattr("routers.predict.predict_image", ...)`.
