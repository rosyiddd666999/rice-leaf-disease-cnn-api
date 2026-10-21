import os
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import asyncio
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Header, Form
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv

from models import PredictionResponse, HistoryItem, ProfileResponse
from services.ai_engine import predict_image, get_model
from services.gemini_logic import get_rice_feedback
from services.database import get_or_create_user, save_prediction, fetch_history_by_user, update_user_profile, get_user_profile
from services.storage import upload_to_minio

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_model()
    yield


app = FastAPI(title="PadiCare AI BFF", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_key(x_api_key: str = Header(...)):
    if x_api_key != os.getenv("API_KEY"):
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return x_api_key


@app.get("/")
async def root():
    return {"message": "PadiCare AI BFF is Running"}


@app.post("/auth", response_model=ProfileResponse)
async def auth(
    google_id: str = Form(...),
    email: str = Form(...),
    name: str = Form(...),
    api_key: str = Depends(verify_key),
):
    try:
        user_id = await asyncio.to_thread(get_or_create_user, google_id, email, name)
        row = await asyncio.to_thread(get_user_profile, google_id)
        if not row:
            raise HTTPException(status_code=404, detail="User not found after insert")
        return row
    except HTTPException:
        raise
    except Exception as e:
        print(f"[Auth] Error: {e}")
        raise HTTPException(status_code=500, detail="Gagal autentikasi")


@app.post("/predict", response_model=PredictionResponse)
async def predict(
    file: UploadFile = File(...),
    google_id: str = Form(...),
    email: str = Form(...),
    name: str = Form(...),
    alamat: str = Form(None),
    latitude: float = Form(None),
    longitude: float = Form(None),
    api_key: str = Depends(verify_key),
):
    # 1. Baca file
    content = await file.read()

    # 2. Upload ke MinIO secara synchronous di thread terpisah
    try:
        image_name = await asyncio.to_thread(
            upload_to_minio,
            file.filename,
            content,
            file.content_type or "image/jpeg",
        )
    except Exception as e:
        print(f"[Upload] Error: {e}")
        image_name = file.filename

    # 3. Rakit URL publik MinIO
    base_url = os.getenv("STORAGE_BASE_URL", "https://storage-api-lab.abdulrosyid.my.id/rld-storage")
    image_url = f"{base_url}/{image_name}"

    # 4. Prediksi AI
    result = predict_image(content)

    # Jika tidak mengenali daun padi, tetep balikin image_url yang udah diupload
    if result["predicted_class"] == "unknown":
        return {
            "predicted_class": "unknown",
            "confidence": result["confidence"],
            "all_probabilities": result["all_probabilities"],
            "feedback": "Maaf, sistem tidak mendeteksi bahwa ini adalah daun padi. Mohon periksa kembali foto yang diunggah.",
            "image_url": image_url,
        }

    # 5. Gemini & User Task
    try:
        feedback_task = asyncio.to_thread(get_rice_feedback, result["predicted_class"])
        user_task = asyncio.to_thread(get_or_create_user, google_id, email, name)

        feedback, user_id = await asyncio.gather(feedback_task, user_task)
    except Exception as e:
        print(f"[Predict] Gagal Gemini/User: {e}")
        raise HTTPException(status_code=500, detail="Gagal memproses prediksi.")

    # 6. Simpan History ke DB
    try:
        await asyncio.to_thread(save_prediction, user_id, image_name, result, feedback, alamat, latitude, longitude)
    except Exception as e:
        print(f"[Predict] Gagal simpan DB: {e}")

    return {
        **result,
        "feedback": feedback,
        "image_url": image_url,
    }


@app.get("/history", response_model=List[HistoryItem])
async def get_history(
    user_id: Optional[int] = None,
    api_key: str = Depends(verify_key),
):
    try:
        rows = await asyncio.to_thread(fetch_history_by_user, user_id)
    except Exception as e:
        print(f"[History] Gagal fetch dari DB: {e}")
        raise HTTPException(status_code=500, detail="Gagal mengambil riwayat.")

    base_url = os.getenv("STORAGE_BASE_URL", "https://storage-api-lab.abdulrosyid.my.id/rld-storage")
    history_list = []

    for row in rows:
        history_list.append({
            "id": row["id"],
            "user_id": row["user_id"],
            "user_name": row["user_name"],
            "image_url": f"{base_url}/{row['image_name']}",
            "predicted_class": row["predicted_class"],
            "confidence": row["confidence"],
            "feedback": row["feedback"],
            "alamat": row["alamat"],
            "latitude": row["latitude"],
            "longitude": row["longitude"],
            "created_at": str(row["created_at"]),
        })

    return history_list


@app.post("/profile", response_model=ProfileResponse)
async def update_profile(
    google_id: str = Form(...),
    alamat: str = Form(None),
    latitude: float = Form(None),
    longitude: float = Form(None),
    api_key: str = Depends(verify_key),
):
    try:
        row = await asyncio.to_thread(update_user_profile, google_id, alamat, latitude, longitude)
        if not row:
            raise HTTPException(status_code=404, detail="User not found")
        return row
    except HTTPException:
        raise
    except Exception as e:
        print(f"[Profile] Update error: {e}")
        raise HTTPException(status_code=500, detail="Gagal update profil")


@app.get("/profile", response_model=ProfileResponse)
async def get_profile(
    google_id: str,
    api_key: str = Depends(verify_key),
):
    try:
        row = await asyncio.to_thread(get_user_profile, google_id)
        if not row:
            raise HTTPException(status_code=404, detail="User not found")
        return row
    except HTTPException:
        raise
    except Exception as e:
        print(f"[Profile] Fetch error: {e}")
        raise HTTPException(status_code=500, detail="Gagal mengambil profil")