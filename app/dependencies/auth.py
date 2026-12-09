from fastapi import Depends, HTTPException, Cookie, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select
import jwt

from app.dependencies.database import get_db
from app.core.security import decode_access_token
from app.core.config import settings
from app.exceptions.token import InvalidRefreshToken
from app.models.users import User
from app.schemas.user import RefreshRequest
from app.services.auth import refresh_tokens


def get_current_user(
    response: Response,
    access_token: str | None = Cookie(default=None),
    refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> User:
    try:
        if access_token is None:
            raise jwt.InvalidTokenError
        payload = decode_access_token(access_token)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        if refresh_token is None:
            raise HTTPException(status_code=401, detail="Not authenticated")

        try:
            tokens = refresh_tokens(db, RefreshRequest(refresh_token=refresh_token))
        except InvalidRefreshToken:
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        response.set_cookie(
            key="access_token",
            value=tokens["access_token"],
            httponly=True,
            samesite="lax",
            max_age=settings.access_token_expire_minutes * 60,
        )
        response.set_cookie(
            key="refresh_token",
            value=tokens["refresh_token"],
            httponly=True,
            samesite="lax",
            max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        )
        payload = decode_access_token(tokens["access_token"])
        user_id = int(payload["sub"])
    
    user = db.scalar(select(User).where(User.id == user_id))

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    return user
