"""JWT tokens with roles and site scopes."""
from __future__ import annotations

import time
import uuid
from typing import Any

import jwt

from yoke.auth.scopes import default_scopes_for_roles


class TokenError(Exception):
    pass


def issue_token(
    secret: str,
    sub: str,
    roles: list[str],
    sites: list[str],
    scopes: list[str] | None = None,
    ttl_s: int = 3600,
    alg: str = "HS256",
) -> str:
    if len(secret) < 32:
        raise TokenError("jwt secret must be at least 32 characters")
    now = int(time.time())
    payload = {
        "sub": sub,
        "roles": roles,
        "sites": sites,
        "scopes": scopes if scopes is not None else default_scopes_for_roles(roles),
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + ttl_s,
    }
    return jwt.encode(payload, secret, algorithm=alg)


def verify_token(token: str, secret: str, alg: str = "HS256") -> dict[str, Any]:
    try:
        return jwt.decode(token, secret, algorithms=[alg])
    except jwt.PyJWTError as e:
        raise TokenError(str(e)) from e
