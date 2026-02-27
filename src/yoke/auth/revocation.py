"""Token revocation by jti."""
from __future__ import annotations


class RevocationList:
    def __init__(self) -> None:
        self._revoked: set[str] = set()

    def revoke(self, jti: str) -> None:
        self._revoked.add(jti)

    def is_revoked(self, jti: str) -> bool:
        return jti in self._revoked

    def all(self) -> list[str]:
        return sorted(self._revoked)
