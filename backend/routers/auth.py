from __future__ import annotations

import os
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow

from backend.services.settings_service import load_settings
from backend.services.supabase_client import get_supabase

router = APIRouter()

SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/drive.file",
]


def _resolve_google_credentials(user_id: UUID) -> tuple[str, str]:
    settings = load_settings(user_id)
    client_id = settings.google_client_id or os.environ.get("GOOGLE_CLIENT_ID", "")
    client_secret = settings.google_client_secret or os.environ.get("GOOGLE_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise HTTPException(
            status_code=400,
            detail="Google Client ID и Client Secret не настроены. Укажите их в Настройках.",
        )
    return client_id, client_secret


def _get_flow(redirect_uri: str, client_id: str, client_secret: str) -> Flow:
    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uris": [redirect_uri],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    return Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        redirect_uri=redirect_uri,
    )


def _get_user_id_from_request(request: Request) -> Optional[UUID]:
    """Get user_id from Authorization header or access_token query (for popup flow)."""
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()
    else:
        token = request.query_params.get("access_token")
    if not token:
        return None
    import jwt
    secret = os.environ.get("SUPABASE_JWT_SECRET")
    if not secret:
        return None
    try:
        payload = jwt.decode(token, secret, audience="authenticated", algorithms=["HS256"])
        return UUID(payload.get("sub", ""))
    except Exception:
        return None


@router.get("/auth/youtube")
def youtube_auth_start(
    request: Request,
):
    """Redirect to Google OAuth. Frontend opens this in popup; pass access_token in query for cross-origin."""
    user_id = _get_user_id_from_request(request)
    if not user_id:
        raise HTTPException(status_code=401, detail="Missing or invalid token (header or access_token query)")
    client_id, client_secret = _resolve_google_credentials(user_id)
    base_url = str(request.base_url).rstrip("/")
    redirect_uri = f"{base_url}/api/auth/youtube/callback"
    flow = _get_flow(redirect_uri, client_id, client_secret)
    authorization_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        state=str(user_id),
        prompt="consent",
    )
    return RedirectResponse(url=authorization_url, status_code=302)


@router.get("/auth/youtube/callback")
async def youtube_auth_callback(
    request: Request,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
):
    """Exchange code for tokens and save to DB. Redirect back to frontend."""
    frontend_url = os.environ.get("FRONTEND_URL", "http://localhost:3000")
    close_page_url = f"{frontend_url}/auth/youtube-done"

    if error:
        return RedirectResponse(
            url=f"{close_page_url}?error={error}",
            status_code=302,
        )
    if not code or not state:
        return RedirectResponse(
            url=f"{close_page_url}?error=missing_code_or_state",
            status_code=302,
        )
    try:
        user_id = UUID(state)
    except ValueError:
        return RedirectResponse(
            url=f"{close_page_url}?error=invalid_state",
            status_code=302,
        )

    client_id, client_secret = _resolve_google_credentials(user_id)

    base_url = str(request.base_url).rstrip("/")
    redirect_uri = f"{base_url}/api/auth/youtube/callback"
    flow = _get_flow(redirect_uri, client_id, client_secret)
    flow.fetch_token(code=code)

    creds = flow.credentials
    supabase = get_supabase()
    supabase.table("youtube_tokens").upsert(
        {
            "user_id": str(user_id),
            "access_token": creds.token,
            "refresh_token": creds.refresh_token or "",
            "token_uri": creds.token_uri,
            "client_id": client_id,
            "client_secret": client_secret,
            "scopes": list(creds.scopes) if creds.scopes else SCOPES,
            "expiry": creds.expiry.isoformat() if creds.expiry else None,
        },
        on_conflict="user_id",
    ).execute()

    return RedirectResponse(
        url=f"{close_page_url}?success=1",
        status_code=302,
    )
