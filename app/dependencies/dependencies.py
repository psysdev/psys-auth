import jwt

from fastapi import Depends, HTTPException , Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.service.jwt import verify_access_token
from typing import Annotated

from fastapi import Header, HTTPException
from typing import Annotated

from app.core.config import settings
from app.service.jwt import verify_access_token

import hmac

bearer_scheme = HTTPBearer()

def get_current_user_id(
    credentials: Annotated[
        HTTPAuthorizationCredentials,
        Depends(bearer_scheme)
    ]
) -> str:
    token = credentials.credentials

    try:
        payload = verify_access_token(token)
        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid token"
            )

        return user_id

    except jwt.InvalidTokenError as e:
        print(f"JWT ERROR: {type(e).__name__}: {e}")

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )


def require_consumer(x_consumer_key: Annotated[
    str | None,
    Header(alias="X-Consumer-Key")
    ] = None
    ) -> None:
    expected_secret = (settings.auth_internal_api_key.get_secret_value())
    if not x_consumer_key or not hmac.compare_digest(
        x_consumer_key,
        expected_secret
    ):
        raise HTTPException(
            status_code = 401,
            detail="Unauthorized consumer"
        )