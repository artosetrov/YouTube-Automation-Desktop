import logging
import os
from uuid import UUID

from backend.models.schemas import Settings
from backend.services.settings_service import load_settings, save_settings
from backend.services.supabase_client import get_current_user, get_supabase
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/settings", response_model=Settings)
def get_settings(user_id: UUID = Depends(get_current_user)):
    return load_settings(user_id)


@router.put("/settings", response_model=Settings)
def put_settings(settings: Settings, user_id: UUID = Depends(get_current_user)):
    save_settings(user_id, settings)
    return settings


class YouTubeStatusResponse(BaseModel):
    credentials_uploaded: bool
    token_exists: bool


@router.get("/youtube-status", response_model=YouTubeStatusResponse)
def get_youtube_status(user_id: UUID = Depends(get_current_user)):
    try:
        user_settings = load_settings(user_id)
        has_user_creds = bool(user_settings.google_client_id and user_settings.google_client_secret)
        has_env_creds = bool(
            os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET")
        )
        credentials_uploaded = has_user_creds or has_env_creds

        supabase = get_supabase()
        row = (
            supabase.table("youtube_tokens")
            .select("user_id")
            .eq("user_id", str(user_id))
            .maybe_single()
            .execute()
        )
    except Exception as e:
        logger.exception("get_youtube_status failed: %s", e)
        raise HTTPException(
            status_code=503,
            detail="Database unavailable. Check SUPABASE_URL and migrations.",
        ) from e
    token_exists = row.data is not None
    return YouTubeStatusResponse(
        credentials_uploaded=credentials_uploaded,
        token_exists=token_exists,
    )
