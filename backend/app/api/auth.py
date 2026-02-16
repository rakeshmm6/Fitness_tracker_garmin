"""
Auth Router
===========
Handles Google OAuth 2.0 sign-in flow.
Client sends the authorization code → backend exchanges for tokens → creates/updates user → returns JWT.
"""

import logging
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.schemas import AuthResponse, GoogleAuthRequest

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/google", response_model=AuthResponse)
async def google_auth(
    body: GoogleAuthRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Exchange a Google OAuth authorization code for app JWT.

    Flow:
    1. Client completes Google Sign-In and sends auth code
    2. Backend exchanges code for Google access + refresh tokens
    3. Fetches user profile from Google
    4. Creates or updates local user record
    5. Returns a signed JWT for subsequent API calls
    """
    # 1. Exchange auth code for tokens
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": body.code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": body.redirect_uri or settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )

    if token_resp.status_code != 200:
        logger.error(f"Google token exchange failed: {token_resp.text}")
        raise HTTPException(status_code=401, detail="Google authentication failed")

    tokens = token_resp.json()
    google_access_token = tokens["access_token"]
    google_refresh_token = tokens.get("refresh_token")
    expires_in = tokens.get("expires_in", 3600)

    # 2. Fetch user profile
    async with httpx.AsyncClient() as client:
        profile_resp = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {google_access_token}"},
        )

    if profile_resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Failed to fetch Google profile")

    profile = profile_resp.json()
    google_id = profile["id"]
    email = profile["email"]
    display_name = profile.get("name")
    avatar_url = profile.get("picture")

    # 3. Upsert user
    result = await db.execute(
        select(User).where(User.google_id == google_id)
    )
    user = result.scalar_one_or_none()

    if user:
        user.access_token = google_access_token
        if google_refresh_token:
            user.refresh_token = google_refresh_token
        user.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        user.display_name = display_name
        user.avatar_url = avatar_url
    else:
        user = User(
            google_id=google_id,
            email=email,
            display_name=display_name,
            avatar_url=avatar_url,
            access_token=google_access_token,
            refresh_token=google_refresh_token,
            token_expires_at=datetime.now(timezone.utc) + timedelta(seconds=expires_in),
        )
        db.add(user)

    await db.flush()

    # 4. Create app JWT
    jwt_token = create_access_token(str(user.id))

    return AuthResponse(
        access_token=jwt_token,
        user_id=user.id,
        display_name=user.display_name,
        email=user.email,
    )
