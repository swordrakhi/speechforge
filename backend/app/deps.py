"""Request dependencies: DB session and the authenticated user."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, WebSocket, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_db
from .models import User
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


async def current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    secret = request.app.state.settings.jwt_secret.get_secret_value()
    user_id = decode_access_token(creds.credentials, secret)
    user = await db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token",
                            headers={"WWW-Authenticate": "Bearer"})
    return user


async def websocket_user(ws: WebSocket, token: str | None) -> User | None:
    """Browsers cannot set headers on WebSocket requests, so the JWT arrives as ?token=."""
    if not token:
        return None
    user_id = decode_access_token(token, ws.app.state.settings.jwt_secret.get_secret_value())
    if user_id is None:
        return None
    async with ws.app.state.sessionmaker() as db:
        return await db.get(User, user_id)
