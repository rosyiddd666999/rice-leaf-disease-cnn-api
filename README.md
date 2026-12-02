# Rice Leaf Disease CNN API

FastAPI backend for rice-leaf disease prediction. It runs an ONNX image classifier, generates treatment advice with Gemini, uploads images to MinIO, and stores users and prediction history in PostgreSQL.

Repository: `rld_api`

## Overview

This service is a small Backend-for-Frontend (BFF) used by the PadiCare client. It exposes protected prediction, authentication, profile, and history endpoints, plus public health/observability endpoints.

Key behavior:

- ONNX Runtime inference on CPU, model loaded once at startup.
- Indonesian treatment advice from Gemini, with a safe fallback when Gemini is unavailable.
- Image upload and history persistence are **non-fatal**: a prediction still succeeds if either fails.
- Request validation, API-key authentication, per-IP rate limiting, structured JSON logs, and Prometheus metrics.

## Features

- Rice-leaf disease classification with 7 classes (including `unknown`).
- Multipart image upload with MIME, size, and integrity validation.
- Pydantic request/response validation.
- API-key authentication via `X-API-Key`.
- Google-based user creation, profile read/update, and location fields.
- In-memory sliding-window rate limiting.
- JSON structured logging with request IDs.
- Prometheus metrics at `/metrics`.
- Liveness (`/health`) and readiness (`/ready`) probes.
- PostgreSQL-backed users and prediction history.
- MinIO (S3-compatible) image upload with filename sanitization.
- Full test suite with mocked external services.

## Tech Stack

| Component | Technology |
| --- | --- |
| Web framework | FastAPI |
| ASGI server | Uvicorn |
| Settings | pydantic-settings |
| Inference | ONNX Runtime |
| Image processing | Pillow |
| Advice generation | Google Generative AI (Gemini) |
| Database | PostgreSQL (`psycopg2`) |
| Storage | MinIO / S3-compatible |
| Metrics | prometheus-client |
| Tests | pytest + FastAPI TestClient |

## Project Structure

```text
.
├── main.py                 # create_app() factory, lifespan, middleware wiring
├── config.py               # Pydantic Settings and get_settings()
├── models.py               # Request/response models
├── core/
│   ├── errors.py           # Exception handlers
│   ├── logging.py          # JSON logging and request-id context
│   ├── metrics.py          # Prometheus counters and histograms
│   ├── middleware.py       # Request ID, timing, access logging
│   ├── rate_limit.py       # Sliding-window rate limiter
│   ├── security.py         # API-key dependency
│   └── validation.py       # Form and image validation
├── routers/
│   ├── health.py           # /, /health, /ready, /metrics
│   ├── predict.py          # POST /predict
│   ├── history.py          # GET /history
│   └── profile.py          # /auth, GET /profile, POST /profile
├── services/
│   ├── ai_engine.py        # ONNX model loading and inference
│   ├── database.py         # PostgreSQL queries
│   ├── gemini_logic.py     # Gemini advice
│   └── storage.py          # MinIO upload (AWS Signature V4)
├── tests/                  # pytest suite
├── db/
│   └── init.sql            # DDL for users and history_prediksi (self-hosted)
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # Runtime + test dependencies
├── Dockerfile
├── .dockerignore
├── docker-compose.yml      # homelab/Traefik
├── docker-compose.deploy.yml # self-hosted: PostgreSQL + MinIO + Cloudflare Tunnel
├── railway.toml
└── pytest.ini
```

## Requirements

- Python 3.11 or newer.
- PostgreSQL with the `users` and `history_prediksi` tables.
- MinIO or any S3-compatible storage.
- An ONNX model file, or a reachable `MODEL_URL` to download it.
- Optional: a Gemini API key for generated treatment advice.

## Installation

```bash
cp .env.example .env
# Edit .env and set at least API_KEY. Set DB_*, MINIO_*, GEMINI_API_KEY, and model settings for full functionality.

python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

For production, install only runtime dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

`API_KEY` is required. All other variables have defaults or are optional for specific features.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `API_KEY` | Yes | — | API key required in the `X-API-Key` header. |
| `APP_NAME` | No | `PadiCare AI BFF` | FastAPI application title. |
| `ENVIRONMENT` | No | `development` | Environment label. |
| `DEBUG` | No | `false` | FastAPI debug mode. |
| `LOG_LEVEL` | No | `INFO` | Root log level. |
| `CORS_ORIGINS` | No | `*` | `*` or a comma-separated list of allowed origins. |
| `STORAGE_BASE_URL` | No | empty | Public base URL used to build `image_url`. |
| `MODEL_PATH` | No | `MobileNetV2_RiceLeaf.onnx` | Local model path. |
| `MODEL_URL` | No | empty | Download URL used when `MODEL_PATH` does not exist. |
| `PRELOAD_MODEL` | No | `true` | Load the model during application startup. |
| `GEMINI_API_KEY` | No | empty | Gemini API key. Without it, fallback advice is returned. |
| `GEMINI_MODEL` | No | `gemini-3.1-flash-lite-preview` | Gemini model name. |
| `DB_HOST` | No | empty | PostgreSQL host. |
| `DB_PORT` | No | `5432` | PostgreSQL port. |
| `DB_USER` | No | empty | PostgreSQL user. |
| `DB_PASSWORD` | No | empty | PostgreSQL password. |
| `DB_NAME` | No | empty | PostgreSQL database name. |
| `DB_CONNECT_TIMEOUT` | No | `10` | PostgreSQL connection timeout in seconds. |
| `MINIO_ENDPOINT` | No | `storage-minio:9000` | MinIO host and port. |
| `MINIO_BUCKET` | No | `rld-storage` | MinIO bucket name. |
| `MINIO_ACCESS_KEY` | No | empty | MinIO access key. Upload is skipped if empty. |
| `MINIO_SECRET_KEY` | No | empty | MinIO secret key. Upload is skipped if empty. |
| `MINIO_REGION` | No | `us-east-1` | MinIO/S3 signing region. |
| `MINIO_SECURE` | No | `false` | Use HTTPS for MinIO when `true`. |
| `MINIO_TIMEOUT` | No | `10` | MinIO upload timeout in seconds. |
| `MAX_UPLOAD_BYTES` | No | `5242880` | Maximum image size (5 MB). |
| `ALLOWED_IMAGE_TYPES` | No | `image/jpeg,image/png,image/webp` | Accepted MIME types. |
| `RATE_LIMIT_ENABLED` | No | `true` | Enable or disable rate limiting. |
| `RATE_LIMIT_REQUESTS` | No | `60` | Allowed requests per window per client IP. |
| `RATE_LIMIT_WINDOW_SECONDS` | No | `60` | Rate-limit window length in seconds. |

## Running the Application

### Development

```bash
source .venv/bin/activate
uvicorn main:app --reload
```

The API is available at `http://127.0.0.1:8000`.

### Production

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Docker

```bash
docker build -t rice-leaf-api .
docker run --env-file .env -p 8000:8000 rice-leaf-api
```

The Dockerfile downloads the ONNX model during build using the `MODEL_URL` build argument when the model is not present in the build context. The container exposes port `8000` and includes a healthcheck against `/health`.

### Docker Compose (homelab)

`docker-compose.yml` runs the service behind Traefik on the external `homelab-network`:

```bash
docker compose up -d --build
```

It reads configuration from `.env`, routes `rld-lab.abdulrosyid.my.id`, and limits the container to 512 MB RAM / 1 CPU.

### Docker Compose (self-hosted + Cloudflare Tunnel)

`docker-compose.deploy.yml` runs the full stack on a single host without Traefik:

- `db` — PostgreSQL 16 with a persistent volume and `db/init.sql` applied on first start.
- `api` — this service, reachable internally as `api:8001`.
- `minio` — local MinIO with a persistent volume; `minio-init` creates the `rld-storage` bucket and grants public `GetObject` (listing stays private).
- `cloudflared` — Cloudflare Tunnel sidecar using `CLOUDFLARE_TUNNEL_TOKEN`.

```bash
docker compose -f docker-compose.deploy.yml up -d --build
```

In the Cloudflare Zero Trust dashboard, map the tunnel public hostnames:

| Hostname | Service |
| --- | --- |
| `api-rld.brancline.web.id` | `http://api:8001` |
| `storage-rld.brancline.web.id` | `http://minio:9000` |

Relevant `.env` values for this stack: `DB_HOST=db`, `MINIO_ENDPOINT=minio:9000`, `MINIO_SECURE=false`, `STORAGE_BASE_URL=https://storage-rld.brancline.web.id/rld-storage`, and `CLOUDFLARE_TUNNEL_TOKEN`.

The official MinIO images are no longer publicly pullable, so the compose file uses `bitnamilegacy/minio`, which includes both `minio` and `mc`.

### Railway

`railway.toml` downloads `$MODEL_URL` to `MobileNetV2_RiceLeaf.onnx` during the build and starts Uvicorn on `$PORT`.

Required Railway variables: `API_KEY`, `MODEL_URL`, PostgreSQL (`DB_*`), MinIO (`MINIO_*`), and any Gemini/upload variables you use.

## Database

The service expects two existing tables. There are no migrations in this repository.

- `users` — `id`, `google_id`, `email`, `name`, `alamat`, `latitude`, `longitude`
- `history_prediksi` — `id`, `user_id`, `image_name`, `predicted_class`, `confidence`, `all_probabilities`, `feedback`, `alamat`, `latitude`, `longitude`, `created_at`

The following PostgreSQL DDL is an **example** based on the columns used by the code. Adjust types and constraints to match your environment.

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    google_id VARCHAR(255) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    alamat VARCHAR(500),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION
);

CREATE TABLE history_prediksi (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    image_name VARCHAR(255) NOT NULL,
    predicted_class VARCHAR(50) NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    all_probabilities JSONB NOT NULL,
    feedback TEXT,
    alamat VARCHAR(500),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

`get_or_create_user` uses `ON CONFLICT (email) DO NOTHING`, so a unique constraint on `users.email` is required.

## Authentication

Protected endpoints require:

```http
X-API-Key: <API_KEY>
```

A missing or invalid key returns `401 Unauthorized`.

Public endpoints: `/`, `/health`, `/ready`, `/metrics`, and the interactive docs (`/docs`, `/redoc`, `/openapi.json`).

## API Reference

### `GET /`

Public root endpoint.

```json
{"message": "PadiCare AI BFF is Running"}
```

### `GET /health`

Public liveness probe. Always returns `200` while the process is running.

```json
{"status": "ok"}
```

### `GET /ready`

Public readiness probe. Checks that the model is loaded and PostgreSQL responds to `SELECT 1`.

Success (`200`):

```json
{
  "status": "ready",
  "checks": {"model": true, "database": true}
}
```

Failure (`503`):

```json
{
  "detail": {
    "status": "not_ready",
    "checks": {"model": false, "database": true}
  },
  "request_id": "..."
}
```

### `GET /metrics`

Public Prometheus metrics endpoint (`text/plain`).

Exposed metrics include:

- `padicare_http_requests_total`
- `padicare_http_request_duration_seconds`
- `padicare_predictions_total`
- `padicare_rate_limited_requests_total`

### `POST /predict`

Protected. Accepts `multipart/form-data`.

| Field | Type | Required | Validation |
| --- | --- | --- | --- |
| `file` | file | Yes | Allowed MIME type, non-empty, max `MAX_UPLOAD_BYTES`, valid image |
| `google_id` | string | Yes | 1–255 characters |
| `email` | string | Yes | Valid email address |
| `name` | string | Yes | 1–255 characters |
| `alamat` | string | No | Max 500 characters |
| `latitude` | float | No | Location latitude |
| `longitude` | float | No | Location longitude |

Validation order:

1. Form validation (`422`).
2. Image MIME type (`415`).
3. Image size (`413`).
4. Image content/integrity (`400`).

Example request:

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "X-API-Key: $API_KEY" \
  -F "file=@leaf.png;type=image/png" \
  -F "google_id=google-123" \
  -F "email=petani@example.com" \
  -F "name=Pak Tani" \
  -F "alamat=Sleman" \
  -F "latitude=-7.7956" \
  -F "longitude=110.3695"
```

Success response (`200`):

```json
{
  "predicted_class": "leaf_blast",
  "confidence": 91.5,
  "all_probabilities": {
    "brown_spot": 3.0,
    "healthy": 1.0,
    "leaf_blast": 91.5,
    "rice_hispa": 2.0,
    "sheath_blight": 1.5,
    "tungro": 1.0,
    "unknown": 0.0
  },
  "feedback": "1. Penyebab ...\n2. Gejala Utama ...\n3. Solusi Teknis ...",
  "image_url": "https://storage.example.com/rld-storage/abc123.png"
}
```

Notes:

- If the model returns `unknown`, the API returns early with a fixed message and does **not** create a user or save history.
- `feedback` comes from Gemini. For `healthy`, a constant message is returned. If Gemini is unavailable, a fallback message is returned instead.
- `image_url` is `STORAGE_BASE_URL` + the uploaded object name.
- Upload and history-save failures are logged but do not fail the request.

### `GET /history`

Protected. Returns prediction history, newest first.

| Query | Type | Required | Description |
| --- | --- | --- | --- |
| `user_id` | integer | No | Filter by Google ID (compared against `users.google_id`). |

Example request:

```bash
curl "http://127.0.0.1:8000/history?user_id=1234567890" \
  -H "X-API-Key: $API_KEY"
```

Success response (`200`):

```json
[
  {
    "id": 1,
    "user_id": 7,
    "user_name": "Pak Tani",
    "image_url": "https://storage.example.com/rld-storage/abc123.png",
    "predicted_class": "leaf_blast",
    "confidence": 91.5,
    "feedback": "Saran teknis.",
    "alamat": "Sleman",
    "latitude": -7.7956,
    "longitude": 110.3695,
    "created_at": "2026-01-02 03:04:05"
  }
]
```

### `POST /auth`

Protected. Creates or fetches a user, then returns their profile. Accepts `multipart/form-data` or form fields.

| Field | Type | Required |
| --- | --- | --- |
| `google_id` | string | Yes |
| `email` | string | Yes |
| `name` | string | Yes |

Response (`200`):

```json
{
  "id": 7,
  "name": "Pak Tani",
  "email": "petani@example.com",
  "alamat": null,
  "latitude": null,
  "longitude": null
}
```

### `GET /profile`

Protected. Requires query `google_id`.

```bash
curl "http://127.0.0.1:8000/profile?google_id=google-123" \
  -H "X-API-Key: $API_KEY"
```

Returns the same profile shape as `/auth`. Returns `404` when the user does not exist.

### `POST /profile`

Protected. Updates profile fields. Accepts form fields.

| Field | Type | Required |
| --- | --- | --- |
| `google_id` | string | Yes |
| `alamat` | string | No |
| `latitude` | float | No |
| `longitude` | float | No |

Returns the updated profile. Returns `404` when the user does not exist.

## Mobile App (Flutter) Configuration

The API is consumed by a Flutter client (Android/iOS). Only two values are required on the client:

| Value | Description |
| --- | --- |
| `API_BASE_URL` | Public base URL, e.g. `https://api-rld.brancline.web.id` |
| `API_KEY` | Sent in the `X-API-Key` header on every protected request |

Pass them at build/run time (avoid hardcoding the key):

```bash
flutter run \
  --dart-define=API_BASE_URL=https://api-rld.brancline.web.id \
  --dart-define=API_KEY=sk_live_xxx
```

```dart
const apiBaseUrl = String.fromEnvironment('API_BASE_URL');
const apiKey = String.fromEnvironment('API_KEY');
const headers = {'X-API-Key': apiKey};
```

No storage URL is needed on the client: `image_url` is returned as an absolute URL. If you need it manually, the base is `STORAGE_BASE_URL` (`https://storage-rld.brancline.web.id/rld-storage`).

Android: add the internet permission to `android/app/src/main/AndroidManifest.xml`:

```xml
<uses-permission android:name="android.permission.INTERNET"/>
```

iOS: no extra configuration (HTTPS is allowed by default).

### Client contract notes

| Endpoint | Content type | Notes |
| --- | --- | --- |
| `POST /auth` | `application/x-www-form-urlencoded` | `google_id`, `email`, `name`. Not JSON. |
| `POST /predict` | `multipart/form-data` | `file` plus `google_id`, `email`, `name`; optional `alamat`, `latitude`, `longitude`. |
| `GET /profile` | query | `google_id` |
| `POST /profile` | `application/x-www-form-urlencoded` | Replaces `alamat`, `latitude`, `longitude`; send all current values. |
| `GET /history` | query | `user_id` must be the numeric Google ID (`sub`), not the database ID. |

- Image uploads: `image/jpeg`, `image/png`, or `image/webp`, max 5 MB.
- `predicted_class` is one of `brown_spot`, `healthy`, `leaf_blast`, `rice_hispa`, `sheath_blight`, `tungro`, `unknown`.
- `unknown` returns `200` but does not create a user or save history.
- Use a client timeout of about 60 seconds (inference plus Gemini advice).
- Native Android/iOS are not subject to CORS. For Flutter Web, CORS is controlled by `CORS_ORIGINS` (default `*`).

## Error Format

Errors include the message and the request ID:

```json
{
  "detail": "Invalid or missing API Key",
  "request_id": "819c894bb547450b916968a17c3db850"
}
```

Validation errors (`422`) use FastAPI's standard `detail` list:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "input": "bukan-email"
    }
  ],
  "request_id": "..."
}
```

| Status | Meaning |
| --- | --- |
| `400` | Empty or corrupt image |
| `401` | Missing or invalid API key |
| `404` | User not found (profile endpoints) |
| `413` | Image exceeds `MAX_UPLOAD_BYTES` |
| `415` | Unsupported image MIME type |
| `422` | Invalid form fields or query parameters |
| `429` | Rate limit exceeded |
| `500` | Model inference, user creation, profile, or history failure |

## Rate Limiting

- Scope: per client IP.
- Algorithm: in-memory sliding window.
- Default: 60 requests per 60 seconds.
- Exempt paths: `/`, `/health`, `/ready`, `/metrics`, `/docs`, `/redoc`, `/openapi.json`.
- When limited, the API returns `429` with a `Retry-After` header.

**Important:** the limiter is stored in process memory. It is not shared across Uvicorn workers, containers, or replicas. For horizontal scaling, use a shared backend such as Redis.

## Observability

Every response includes:

- `X-Request-ID` — generated per request, or preserved from the incoming header.
- `X-Process-Time-Ms` — request duration in milliseconds.

Logs are emitted as JSON to stdout and include the request ID, method, route template, status code, duration, and client IP.

Example log line:

```json
{
  "timestamp": "2026-12-02T03:15:27.400162+00:00",
  "level": "INFO",
  "logger": "padicare.request",
  "message": "request completed",
  "request_id": "819c894bb547450b916968a17c3db850",
  "event": "request",
  "method": "GET",
  "path": "/health",
  "status_code": 200,
  "duration_ms": 0.71,
  "client": "127.0.0.1"
}
```

## Testing

Run the full suite:

```bash
.venv/bin/python -m pytest
```

Run a single test:

```bash
.venv/bin/python -m pytest tests/test_predict.py::test_predict_success
```

The tests mock the model, Gemini, PostgreSQL, and MinIO. No model file, database, or external API key is required. `tests/conftest.py` sets `PRELOAD_MODEL=false`.

Covered areas: authentication, form/image validation, prediction success and failure paths, unknown-class handling, non-fatal upload/DB failures, history mapping/filtering, profile endpoints, rate limiting, observability headers, and settings validation.

## Model Details

- Format: ONNX (`.onnx`).
- Runtime: ONNX Runtime, CPU execution provider.
- Input: RGB image resized to `224x224`, scaled to `[0, 1]`.
- Classes:
  - `brown_spot`
  - `healthy`
  - `leaf_blast`
  - `rice_hispa`
  - `sheath_blight`
  - `tungro`
  - `unknown`
- If `MODEL_PATH` is missing and `MODEL_URL` is set, the model is downloaded at startup.

Do not commit model binaries. `*.onnx`, `*.keras`, and `*.h5` are gitignored.

## Troubleshooting

| Problem | Cause / Fix |
| --- | --- |
| App fails at import with a validation error | `API_KEY` is missing. Set it in `.env` or the environment. |
| `401` on protected endpoints | Send the correct `X-API-Key` header. |
| `/ready` returns `503` with `model: false` | Model is not loaded. Check `MODEL_PATH`/`MODEL_URL` or set `PRELOAD_MODEL=true`. |
| `/ready` returns `503` with `database: false` | PostgreSQL is unreachable or `DB_*` is incomplete. |
| Prediction returns `500` | Model inference or user creation failed. Check logs by request ID. |
| `429 Too Many Requests` | Rate limit exceeded. Wait for `Retry-After` seconds or raise `RATE_LIMIT_REQUESTS`. |
| Gemini advice is always the fallback message | `GEMINI_API_KEY` is missing or the Gemini request failed. |
| `image_url` points to a generated filename but the image 404s | MinIO upload failed. Check `MINIO_*`, bucket existence, and network access. |
| `/profile` returns `404` | The `google_id` has not been created yet; call `POST /auth` first. |

## Limitations

- Rate limiting is per process and not shared across workers/replicas.
- No database migrations are included; tables must exist.
- `google-generativeai` is deprecated upstream; the project still uses it.
- Upload and history writes are best-effort by design.
