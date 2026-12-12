"""Demo login: a seeded user id signed with HMAC. No passwords (no real accounts in the hackathon build)."""
from __future__ import annotations

import hashlib
import hmac

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from contracts.schemas import User

from .errors import ApiError, forbidden
from .store import Store


def make_token(user_id: str, secret: str) -> str:
    signature = hmac.new(secret.encode(), user_id.encode(), hashlib.sha256).hexdigest()
    return f"{user_id}.{signature}"


def read_token(token: str, secret: str) -> str | None:
    user_id, _, signature = token.rpartition(".")
    if not user_id or not hmac.compare_digest(make_token(user_id, secret), token):
        return None
    return user_id


def get_store(request: Request) -> Store:
    return request.app.state.store


# A declared bearer scheme (not a plain header parameter): the /docs page then shows an "Authorize" button and sends
# the token. Browsers and Swagger UI drop a header parameter named "Authorization", so that never reached the api.
bearer = HTTPBearer(auto_error=False, description="Paste the token from POST /auth/login (without 'Bearer').")


def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                 store: Store = Depends(get_store)) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApiError(401, "UNAUTHORIZED", "Missing bearer token; sign in with POST /auth/login")
    user_id = read_token(credentials.credentials.strip(), request.app.state.settings.token_secret)
    user = store.get_user(user_id) if user_id else None
    if user is None:
        raise ApiError(401, "UNAUTHORIZED", "Invalid token")
    return user


def brand_user(user: User = Depends(current_user)) -> User:
    if user.role != "BRAND":
        raise forbidden("Only brand accounts can do this")
    return user


def team_user(user: User = Depends(current_user)) -> User:
    if user.role != "ADMIN":
        raise forbidden("Only the HypeUp team can see platform analytics")
    return user


def influencer_user(user: User = Depends(current_user)) -> User:
    if user.role != "INFLUENCER":
        raise forbidden("Only influencer accounts can do this")
    return user
