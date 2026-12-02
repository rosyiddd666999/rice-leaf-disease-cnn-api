import io

from fastapi import Form, HTTPException, UploadFile
from fastapi.exceptions import RequestValidationError
from PIL import Image
from pydantic import ValidationError

from config import Settings
from models import PredictionForm


def parse_prediction_form(
    google_id: str = Form(..., min_length=1, max_length=255),
    email: str = Form(...),
    name: str = Form(..., min_length=1, max_length=255),
    alamat: str | None = Form(None, max_length=500),
) -> PredictionForm:
    try:
        return PredictionForm(google_id=google_id, email=email, name=name, alamat=alamat)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc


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
