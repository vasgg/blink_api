from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import Settings

bearer_scheme = HTTPBearer(auto_error=False)


def _extract_token(
    bearer: HTTPAuthorizationCredentials | None,
    x_api_token: str | None,
) -> str | None:
    if bearer and bearer.credentials:
        return bearer.credentials
    if x_api_token:
        return x_api_token.strip() or None
    return None


def require_token(
    settings: Settings,
    bearer: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    x_api_token: Annotated[str | None, Header(default=None, alias="X-API-Token")],
) -> None:
    provided = _extract_token(bearer, x_api_token)
    if not provided or not secrets.compare_digest(provided, settings.api_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )
