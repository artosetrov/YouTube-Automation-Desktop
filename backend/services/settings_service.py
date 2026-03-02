import logging
from pathlib import Path
from uuid import UUID

from backend.models.schemas import Settings
from backend.services.supabase_client import get_supabase
from fastapi import HTTPException

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def load_settings(user_id: UUID) -> Settings:
    try:
        supabase = get_supabase()
        row = (
            supabase.table("user_settings")
            .select("*")
            .eq("user_id", str(user_id))
            .maybe_single()
            .execute()
        )
    except Exception as e:
        logger.exception("load_settings failed: %s", e)
        raise HTTPException(
            status_code=503,
            detail="Database unavailable. Check SUPABASE_URL and migrations.",
        ) from e
    if not row.data:
        return Settings()
    data = row.data
    return Settings(
        anthropic_api_key=data.get("anthropic_api_key") or "",
        google_drive_folder_id=data.get("google_drive_folder_id") or "",
        google_client_id=data.get("google_client_id") or "",
        google_client_secret=data.get("google_client_secret") or "",
    )


def save_settings(user_id: UUID, settings: Settings) -> None:
    try:
        supabase = get_supabase()
        supabase.table("user_settings").upsert(
            {
                "user_id": str(user_id),
                "anthropic_api_key": settings.anthropic_api_key,
                "google_drive_folder_id": settings.google_drive_folder_id,
                "google_client_id": settings.google_client_id,
                "google_client_secret": settings.google_client_secret,
            },
            on_conflict="user_id",
        ).execute()
    except Exception as e:
        logger.exception("save_settings failed: %s", e)
        raise HTTPException(
            status_code=503,
            detail="Database unavailable. Check SUPABASE_URL and migrations.",
        ) from e
