import os
from typing import Optional
from uuid import UUID

import jwt
from fastapi import HTTPException, Request
from supabase import create_client, Client

_supabase: Optional[Client] = None

JWT_SECRET_ENV = "SUPABASE_JWT_SECRET"


def get_supabase() -> Client:
    global _supabase
    if _supabase is None:
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if not url or not key:
            raise HTTPException(
                status_code=503,
                detail="Server misconfiguration: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set",
            )
        _supabase = create_client(url, key)
    return _supabase


async def get_current_user(request: Request) -> UUID:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Missing token")

    secret = os.environ.get(JWT_SECRET_ENV)
    if not secret:
        raise HTTPException(
            status_code=503,
            detail=f"Server misconfiguration: {JWT_SECRET_ENV} must be set for JWT verification",
        )

    try:
        payload = jwt.decode(
            token,
            secret,
            audience="authenticated",
            algorithms=["HS256"],
        )
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=401, detail="Invalid token") from e

    user_id_raw = payload.get("sub")
    if not user_id_raw:
        raise HTTPException(status_code=401, detail="Invalid token: no sub")
    try:
        return UUID(user_id_raw)
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=401, detail="Invalid token: invalid user id") from e
