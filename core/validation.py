import io
from typing import NoReturn

from fastapi import Form, HTTPException, UploadFile
from fastapi.exceptions import RequestValidationError
from PIL import Image
from pydantic import ValidationError

from config import Settings
from models import AuthForm, PredictionForm, ProfileUpdateForm


def _raise_validation_error(exc: ValidationError) -> NoReturn:
    raise RequestValidationError(exc.errors()) from exc


def parse_prediction_form(
    google_id: str = Form(..., min_length=1, max_length=255),
    email: str = Form(...),
    name: str = Form(..., min_length=1, max_length=255),
    alamat: str | None = Form(None, max_length=500),
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
) -> PredictionForm:
    try:
        return PredictionForm(
            google_id=google_id,
            email=email,
            name=name,
            alamat=alamat,
            latitude=latitude,
            longitude=longitude,
        )
    except ValidationError as exc:
        _raise_validation_error(exc)


def parse_auth_form(
    google_id: str = Form(..., min_length=1, max_length=255),
    email: str = Form(...),
    name: str = Form(..., min_length=1, max_length=255),
) -> AuthForm:
    try:
        return AuthForm(google_id=google_id, email=email, name=name)
    except ValidationError as exc:
        _raise_validation_error(exc)


def parse_profile_form(
    google_id: str = Form(..., min_length=1, max_length=255),
    alamat: str | None = Form(None, max_length=500),
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
) -> ProfileUpdateForm:
    try:
        return ProfileUpdateForm(
            google_id=google_id,
            alamat=alamat,
            latitude=latitude,
            longitude=longitude,
        )
    except ValidationError as exc:
        _raise_validation_error(exc)


def validate_image_upload(file: UploadFile, content: bytes, settings: Settings) -> None:
    if not content:
        raise HTTPException(status_code=400, detail="File gambar kosong.")

    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Ukuran file melebihi batas {settings.max_upload_mb} MB.",
        )

    content_type = (file.content_type or "").lower()
    if content_type not in settings.allowed_image_types_set:
        raise HTTPException(
            status_code=415,
            detail=f"Tipe file tidak didukung: {content_type or 'tidak diketahui'}.",
        )

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="File bukan gambar yang valid.") from exc
