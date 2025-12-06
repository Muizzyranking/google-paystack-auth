from pydantic import BaseModel

from app.core.schema import APIResponse


class GoogleOauthRequestData(BaseModel):
    auth_url: str


class GoogleOauthRequest(APIResponse[GoogleOauthRequestData]):
    pass
