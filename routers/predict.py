import asyncio

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from core.logging import get_logger
from core.metrics import PREDICTIONS
from core.security import verify_api_key
from core.validation import parse_prediction_form, validate_image_upload
from models import PredictionForm, PredictionResponse
from services.ai_engine import predict_image
from services.database import get_or_create_user, save_prediction
from services.gemini_logic import get_rice_feedback
from services.storage import sanitize_filename, upload_to_minio

logger = get_logger(__name__)
router = APIRouter(tags=["predict"])

UNKNOWN_FEEDBACK = (
    "Maaf, sistem tidak mendeteksi bahwa ini adalah daun padi. "
    "Mohon periksa kembali foto yang diunggah."
)


@router.post("/predict", response_model=PredictionResponse)
async def predict(
    request: Request,
    file: UploadFile = File(...),
    form: PredictionForm = Depends(parse_prediction_form),
    _: str = Depends(verify_api_key),
):
    settings = request.app.state.settings

    content = await file.read(settings.max_upload_bytes + 1)
    validate_image_upload(file, content, settings)

    try:
        result = await asyncio.to_thread(predict_image, content)
    except Exception:
        logger.exception("Prediksi model gagal")
        raise HTTPException(status_code=500, detail="Gagal memproses gambar.")

    safe_name = sanitize_filename(file.filename)
    try:
        image_name = await asyncio.to_thread(
            upload_to_minio,
            safe_name,
            content,
            file.content_type,
        )
    except Exception:
        logger.exception("Upload gambar gagal, memakai nama file asli")
        image_name = safe_name

    image_url = f"{settings.storage_base_url}/{image_name}"
    PREDICTIONS.labels(predicted_class=result["predicted_class"]).inc()

    if result["predicted_class"] == "unknown":
        return {
            **result,
            "feedback": UNKNOWN_FEEDBACK,
            "image_url": image_url,
        }

    try:
        feedback_task = asyncio.to_thread(get_rice_feedback, result["predicted_class"])
        user_task = asyncio.to_thread(
            get_or_create_user, form.google_id, form.email, form.name
        )
        feedback, user_id = await asyncio.gather(feedback_task, user_task)
    except Exception:
        logger.exception("Gagal menjalankan Gemini atau membuat user")
        raise HTTPException(
            status_code=500,
            detail="Gagal memproses prediksi atau data pengguna.",
        )

    try:
        await asyncio.to_thread(
            save_prediction,
            user_id,
            image_name,
            result,
            feedback,
            form.alamat,
            form.latitude,
            form.longitude,
        )
    except Exception:
        logger.exception("Gagal menyimpan history ke database")

    return {
        **result,
        "feedback": feedback,
        "image_url": image_url,
    }
