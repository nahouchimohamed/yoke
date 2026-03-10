"""Hash-chained audit log for privileged actions."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


def _canonical(entry: dict[str, Any]) -> str:
    return json.dumps(entry, sort_keys=True, separators=(",", ":"))


@dataclass
class AuditEntry:
    seq: int
    ts: float
    actor: str
    action: str
    target: str
    detail: dict[str, Any]
    prev_hash: str
    hash: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "ts": self.ts,
            "actor": self.actor,
            "action": self.action,
            "target": self.target,
            "detail": self.detail,
            "prev_hash": self.prev_hash,
            "hash": self.hash,
        }


class AuditLog:
    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def append(
        self,
        actor: str,
        action: str,
        target: str,
        detail: dict[str, Any] | None = None,
        ts: float | None = None,
    ) -> AuditEntry:
        import time

        prev = self._entries[-1].hash if self._entries else "0" * 64
        seq = len(self._entries) + 1
        body = {
            "seq": seq,
            "ts": ts if ts is not None else time.time(),
            "actor": actor,
            "action": action,
            "target": target,
            "detail": detail or {},
            "prev_hash": prev,
        }
        digest = hashlib.sha256((_canonical(body) + prev).encode("utf-8")).hexdigest()
        # hash over canonical without hash field, chained with prev_hash as specified
        body_no_hash = dict(body)
        digest = hashlib.sha256((prev + _canonical(body_no_hash)).encode("utf-8")).hexdigest()
        entry = AuditEntry(hash=digest, **body_no_hash)  # type: ignore[arg-type]
        self._entries.append(entry)
        return entry

    def verify(self) -> tuple[bool, str]:
        prev = "0" * 64
        for e in self._entries:
            body = {
                "seq": e.seq,
                "ts": e.ts,
                "actor": e.actor,
                "action": e.action,
                "target": e.target,
                "detail": e.detail,
                "prev_hash": e.prev_hash,
            }
            if e.prev_hash != prev:
                return False, f"prev_hash break at seq {e.seq}"
            expect = hashlib.sha256((prev + _canonical(body)).encode("utf-8")).hexdigest()
            if e.hash != expect:
                return False, f"hash mismatch at seq {e.seq}"
            prev = e.hash
        return True, "ok"

    def entries(self) -> list[AuditEntry]:
        return list(self._entries)
