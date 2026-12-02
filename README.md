# Rice Leaf Disease CNN API

FastAPI backend for rice-leaf disease prediction. It runs an ONNX image classifier, generates treatment advice with Gemini, uploads images to cPanel storage, and stores prediction history in MySQL.

Repository: `rld_api`

## Overview

This service is a small Backend-for-Frontend (BFF) used by the PadiCare client. It exposes a protected prediction endpoint, a prediction history endpoint, and public health/observability endpoints.

Key behavior:

- ONNX Runtime inference on CPU, model loaded once at startup.
- Indonesian treatment advice from Gemini, with a safe fallback when Gemini is unavailable.
- Image upload and history persistence are **non-fatal**: a prediction still succeeds if either fails.
- Request validation, API-key authentication, per-IP rate limiting, structured JSON logs, and Prometheus metrics.

## Features

- Rice-leaf disease classification with 6 classes.
- Multipart image upload with MIME, size, and integrity validation.
- Pydantic request/response validation.
- API-key authentication via `X-API-Key`.
- In-memory sliding-window rate limiting.
- JSON structured logging with request IDs.
- Prometheus metrics at `/metrics`.
- Liveness (`/health`) and readiness (`/ready`) probes.
- MySQL-backed prediction history.
- cPanel image upload with filename sanitization.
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
| Database | MySQL (`mysql-connector-python`) |
| Upload | cPanel HTTP endpoint (`requests`) |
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
│   └── history.py          # GET /history
├── services/
│   ├── ai_engine.py        # ONNX model loading and inference
│   ├── database.py         # MySQL queries
│   ├── gemini_logic.py     # Gemini advice
│   └── storage.py          # cPanel upload
├── tests/                  # pytest suite
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # Runtime + test dependencies
├── Dockerfile
├── railway.toml
└── pytest.ini
```

## Requirements

- Python 3.11 or newer.
- MySQL database with the `users` and `history_prediksi` tables.
- An ONNX model file, or a reachable `MODEL_URL` to download it.
- Optional: a Gemini API key for generated treatment advice.

## Installation

```bash
cp .env.example .env
# Edit .env and set at least API_KEY. Set DB_*, GEMINI_API_KEY, and model settings for full functionality.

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
| `CPANEL_UPLOAD_URL` | No | empty | cPanel upload endpoint. Upload is skipped if empty. |
| `CPANEL_UPLOAD_TIMEOUT` | No | `15` | Upload timeout in seconds. |
| `STORAGE_BASE_URL` | No | empty | Public base URL used to build `image_url`. |
| `MODEL_PATH` | No | `MobileNetV2_RiceLeaf.onnx` | Local model path. |
| `MODEL_URL` | No | empty | Download URL used when `MODEL_PATH` does not exist. |
| `PRELOAD_MODEL` | No | `true` | Load the model during application startup. |
| `GEMINI_API_KEY` | No | empty | Gemini API key. Without it, fallback advice is returned. |
| `GEMINI_MODEL` | No | `gemini-3.1-flash-lite-preview` | Gemini model name. |
| `DB_HOST` | No | empty | MySQL host. |
| `DB_USER` | No | empty | MySQL user. |
| `DB_PASSWORD` | No | empty | MySQL password. |
| `DB_NAME` | No | empty | MySQL database name. |
| `DB_CONNECT_TIMEOUT` | No | `10` | MySQL connection timeout in seconds. |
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

The container exposes port `8000` and includes a healthcheck against `/health`.

### Railway

`railway.toml` downloads `$MODEL_URL` to `MobileNetV2_RiceLeaf.onnx` during the build and starts Uvicorn on `$PORT`.

Required Railway variables: `API_KEY`, `MODEL_URL`, and any database/Gemini/upload variables you use.

## Database

The service expects two existing tables. There are no migrations in this repository.

- `users` — `id`, `google_id`, `email`, `name`
- `history_prediksi` — `id`, `user_id`, `image_name`, `predicted_class`, `confidence`, `all_probabilities`, `feedback`, `alamat`, `created_at`

The following DDL is an **example** based on the columns used by the code. Adjust types and constraints to match your environment.

```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    google_id VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    UNIQUE KEY uq_users_email (email),
    UNIQUE KEY uq_users_google_id (google_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE history_prediksi (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    image_name VARCHAR(255) NOT NULL,
    predicted_class VARCHAR(50) NOT NULL,
    confidence DOUBLE NOT NULL,
    all_probabilities JSON NOT NULL,
    feedback TEXT,
    alamat VARCHAR(500) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_history_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## Authentication

Protected endpoints require:

```http
X-API-Key: <API_KEY>
```

A missing or invalid key returns `401 Unauthorized`.

Public endpoints: `/`, `/health`, `/ready`, `/metrics`, and the interactive docs (`/docs`, `/redoc`, `/openapi.json`).

## API Reference

### `GET /`

Public liveness-style root endpoint.

```json
{"message": "PadiCare AI BFF is Running"}
```

### `GET /health`

Public liveness probe. Always returns `200` while the process is running.

```json
{"status": "ok"}
```

### `GET /ready`

Public readiness probe. Checks that the model is loaded and the database responds to `SELECT 1`.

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
  -F "alamat=Sleman"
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
    "tungro": 1.0
  },
  "feedback": "1. Penyebab ...\n2. Gejala Utama ...\n3. Solusi Teknis ...",
  "image_url": "https://storage.example.com/uploads/leaf.png"
}
```

Notes:

- `feedback` comes from Gemini. For `healthy`, a constant message is returned. If Gemini is unavailable, a fallback message is returned instead.
- `image_url` is `STORAGE_BASE_URL` + the uploaded filename.
- Upload and history-save failures are logged but do not fail the request.

### `GET /history`

Protected. Returns prediction history, newest first.

| Query | Type | Required | Description |
| --- | --- | --- | --- |
| `user_id` | integer | No | Filter by user. Must be greater than `0`. |

Example request:

```bash
curl "http://127.0.0.1:8000/history?user_id=7" \
  -H "X-API-Key: $API_KEY"
```

Success response (`200`):

```json
[
  {
    "id": 1,
    "user_id": 7,
    "user_name": "Pak Tani",
    "image_url": "https://storage.example.com/uploads/leaf.png",
    "predicted_class": "leaf_blast",
    "confidence": 91.5,
    "feedback": "Saran teknis.",
    "alamat": "Sleman",
    "created_at": "2026-01-02 03:04:05"
  }
]
```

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
| `413` | Image exceeds `MAX_UPLOAD_BYTES` |
| `415` | Unsupported image MIME type |
| `422` | Invalid form fields or query parameters |
| `429` | Rate limit exceeded |
| `500` | Model inference, user creation, or history fetch failure |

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

The tests mock the model, Gemini, MySQL, and cPanel upload. No model file, database, or API key for external services is required. `tests/conftest.py` sets `PRELOAD_MODEL=false`.

Covered areas: authentication, form/image validation, prediction success and failure paths, non-fatal upload/DB failures, history mapping/filtering, rate limiting, observability headers, and settings validation.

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
- If `MODEL_PATH` is missing and `MODEL_URL` is set, the model is downloaded at startup.

Do not commit model binaries. `*.onnx`, `*.keras`, and `*.h5` are gitignored.

## Troubleshooting

| Problem | Cause / Fix |
| --- | --- |
| App fails at import with a validation error | `API_KEY` is missing. Set it in `.env` or the environment. |
| `401` on protected endpoints | Send the correct `X-API-Key` header. |
| `/ready` returns `503` with `model: false` | Model is not loaded. Check `MODEL_PATH`/`MODEL_URL` or set `PRELOAD_MODEL=true`. |
| `/ready` returns `503` with `database: false` | Database is unreachable or `DB_*` is incomplete. |
| Prediction returns `500` | Model inference or user creation failed. Check logs by request ID. |
| `429 Too Many Requests` | Rate limit exceeded. Wait for `Retry-After` seconds or raise `RATE_LIMIT_REQUESTS`. |
| Gemini advice is always the fallback message | `GEMINI_API_KEY` is missing or the Gemini request failed. |
| `image_url` points to the original filename | cPanel upload failed or `CPANEL_UPLOAD_URL` is empty. |

## Limitations

- Rate limiting is per process and not shared across workers/replicas.
- No database migrations are included; tables must exist.
- `google-generativeai` is deprecated upstream; the project still uses it.
- Upload and history writes are best-effort by design.
