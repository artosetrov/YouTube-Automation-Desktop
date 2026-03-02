from datetime import datetime
from uuid import UUID

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from backend.services.supabase_client import get_supabase

SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/drive.file",
]


def get_credentials(user_id: UUID) -> Credentials:
    supabase = get_supabase()
    row = (
        supabase.table("youtube_tokens")
        .select("*")
        .eq("user_id", str(user_id))
        .maybe_single()
        .execute()
    )
    data = row.data
    if not data:
        raise ValueError("YouTube not connected. Complete OAuth in settings.")

    creds = Credentials(
        token=data["access_token"],
        refresh_token=data["refresh_token"],
        token_uri=data["token_uri"],
        client_id=data["client_id"],
        client_secret=data["client_secret"],
        scopes=data.get("scopes") or SCOPES,
    )
    if data.get("expiry"):
        creds.expiry = datetime.fromisoformat(data["expiry"].replace("Z", "+00:00"))

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        supabase.table("youtube_tokens").upsert(
            {
                "user_id": str(user_id),
                "access_token": creds.token,
                "refresh_token": creds.refresh_token or data["refresh_token"],
                "token_uri": creds.token_uri,
                "client_id": data["client_id"],
                "client_secret": data["client_secret"],
                "scopes": list(creds.scopes) if creds.scopes else SCOPES,
                "expiry": creds.expiry.isoformat() if creds.expiry else None,
            },
            on_conflict="user_id",
        ).execute()

    return creds


def get_authenticated_service(user_id: UUID):
    creds = get_credentials(user_id)
    return build("youtube", "v3", credentials=creds)
