from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db

from app.core.security import create_access_token

from app.modules.auth.oauth_service import OAuthService
from app.modules.auth.schema import GoogleOauthRequest

router = APIRouter(prefix="/auth", tags=["Auth"])
oauth = OAuthService.oauth_register()


@router.get("/google", response_model=GoogleOauthRequest)
async def google_login(request: Request):
    redirect_uri = request.url_for("google_auth_callback")
    redirect_response = await oauth.google.authorize_redirect(request, redirect_uri)
    auth_url = redirect_response.headers.get("location")
    return {
        "data": {"auth_url": auth_url},
    }


@router.get("/google/callback")
async def google_auth_callback(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        token = await oauth.google.authorize_access_token(request)
    except Exception:
        raise HTTPException(status_code=400, detail="OAuth Handshake Failed")

    user_info = token.get("userinfo")
    if not user_info:
        raise HTTPException(status_code=400, detail="Failed to get user info")

    user = await OAuthService.get_or_create_user(db, user_info)

    access_token = create_access_token(data={"sub": str(user.id)})

    return {"access_token": access_token, "token_type": "bearer", "user": user}
