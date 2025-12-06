from authlib.integrations.starlette_client import OAuth
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.config import settings
from app.modules.auth.models import User


class OAuthService:
    @classmethod
    async def get_or_create_user(cls, db: AsyncSession, user_info: dict) -> User:
        google_id = user_info.get("sub")
        email = user_info.get("email")
        name = user_info.get("name")
        picture = user_info.get("picture")

        stmt = select(User).where(User.google_id == google_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                google_id=google_id, email=email, name=name, profile_picture=picture
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
        else:
            if user.name != name or user.profile_picture != picture:
                user.name = name
                user.profile_picture = picture
                db.add(user)
                await db.commit()
                await db.refresh(user)

        return user

    @classmethod
    def oauth_register(cls):
        oauth = OAuth()
        oauth.register(
            name="google",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            # server_metadata_url=settings.GOOGLE_DISCOVERY_URL,
            client_kwargs={"scope": "openid email profile"},
        )
        return oauth
