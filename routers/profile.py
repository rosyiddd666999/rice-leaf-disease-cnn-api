import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query

from core.logging import get_logger
from core.security import verify_api_key
from core.validation import parse_auth_form, parse_profile_form
from models import AuthForm, ProfileResponse, ProfileUpdateForm
from services.database import get_or_create_user, get_user_profile, update_user_profile

logger = get_logger(__name__)
router = APIRouter(tags=["profile"])


@router.post("/auth", response_model=ProfileResponse)
async def auth(
    form: AuthForm = Depends(parse_auth_form),
    _: str = Depends(verify_api_key),
):
    try:
        await asyncio.to_thread(
            get_or_create_user, form.google_id, form.email, form.name
        )
        row = await asyncio.to_thread(get_user_profile, form.google_id)
        if not row:
            raise HTTPException(status_code=404, detail="User not found after insert")
        return row
    except HTTPException:
        raise
    except Exception:
        logger.exception("Gagal autentikasi user")
        raise HTTPException(status_code=500, detail="Gagal autentikasi")


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    google_id: str = Query(..., min_length=1, max_length=255),
    _: str = Depends(verify_api_key),
):
    try:
        row = await asyncio.to_thread(get_user_profile, google_id)
    except Exception:
        logger.exception("Gagal mengambil profil user")
        raise HTTPException(status_code=500, detail="Gagal mengambil profil")

    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return row


@router.post("/profile", response_model=ProfileResponse)
async def update_profile(
    form: ProfileUpdateForm = Depends(parse_profile_form),
    _: str = Depends(verify_api_key),
):
    try:
        row = await asyncio.to_thread(
            update_user_profile,
            form.google_id,
            form.alamat,
            form.latitude,
            form.longitude,
        )
    except Exception:
        logger.exception("Gagal update profil user")
        raise HTTPException(status_code=500, detail="Gagal update profil")

    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return row
