import io
import os

os.environ.setdefault("API_KEY", "test-api-key")
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("PRELOAD_MODEL", "false")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from config import Settings
from main import create_app

TEST_API_KEY = "test-api-key"
AUTH_HEADERS = {"X-API-Key": TEST_API_KEY}


def make_settings(**overrides) -> Settings:
    values = {
        "api_key": TEST_API_KEY,
        "environment": "test",
        "preload_model": False,
        "rate_limit_enabled": False,
        "storage_base_url": "https://storage.test/uploads",
        "db_host": "db.test",
        "db_port": 5432,
        "db_user": "user",
        "db_password": "pass",
        "db_name": "padicare",
        "minio_endpoint": "minio.test:9000",
        "minio_bucket": "rld-storage",
        "minio_access_key": "access",
        "minio_secret_key": "secret",
    }
    values.update(overrides)
    return Settings(**values)


def make_image_bytes(fmt: str = "PNG") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), color=(34, 139, 34)).save(buffer, format=fmt)
    return buffer.getvalue()


@pytest.fixture
def app_factory():
    def factory(**overrides):
        return create_app(make_settings(**overrides))

    return factory


@pytest.fixture
def app(app_factory):
    return app_factory()


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def predict_payload():
    return {
        "google_id": "google-123",
        "email": "petani@example.com",
        "name": "Pak Tani",
        "alamat": "Sleman",
    }


@pytest.fixture
def image_file():
    return ("daun.png", make_image_bytes(), "image/png")


@pytest.fixture
def predict_mocks(monkeypatch):
    calls = {"saved": [], "uploads": []}

    def fake_predict(content: bytes) -> dict:
        calls["predict_bytes"] = content
        return {
            "predicted_class": "leaf_blast",
            "confidence": 91.5,
            "all_probabilities": {
                "brown_spot": 3.0,
                "healthy": 1.0,
                "leaf_blast": 91.5,
                "rice_hispa": 2.0,
                "sheath_blight": 1.5,
                "tungro": 1.0,
            },
        }

    def fake_upload(name, content, content_type):
        calls["uploads"].append((name, content_type))
        return "saved_" + name

    def fake_save(*args, **kwargs):
        calls["saved"].append((args, kwargs))

    monkeypatch.setattr("routers.predict.predict_image", fake_predict)
    monkeypatch.setattr("routers.predict.get_rice_feedback", lambda cls: "Saran teknis.")
    monkeypatch.setattr("routers.predict.get_or_create_user", lambda gid, email, name: 7)
    monkeypatch.setattr("routers.predict.upload_to_minio", fake_upload)
    monkeypatch.setattr("routers.predict.save_prediction", fake_save)
    return calls
