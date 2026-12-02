import asyncio
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from core.logging import get_logger
from core.security import verify_api_key
from models import HistoryItem
from services.database import fetch_history_by_user

logger = get_logger(__name__)
router = APIRouter(tags=["history"])


@router.get("/history", response_model=List[HistoryItem])
async def get_history(
    request: Request,
    user_id: Optional[int] = Query(default=None, gt=0),
    _: str = Depends(verify_api_key),
):
    try:
        rows = await asyncio.to_thread(fetch_history_by_user, user_id)
    except Exception:
        logger.exception("Gagal mengambil riwayat dari database")
        raise HTTPException(status_code=500, detail="Gagal mengambil riwayat.")

    base_url = request.app.state.settings.storage_base_url
    return [
        {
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
        }
        for row in rows
    ]
