"""State store interface with memory and sqlite backends."""
from __future__ import annotations

import json
import sqlite3
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class StateStore(ABC):
    @abstractmethod
    def put_lease(self, robot_id: str, data: dict[str, Any]) -> None: ...
    @abstractmethod
    def get_leases(self) -> dict[str, dict[str, Any]]: ...
    @abstractmethod
    def delete_lease(self, robot_id: str) -> None: ...
    @abstractmethod
    def put_assist(self, assist_id: str, data: dict[str, Any]) -> None: ...
    @abstractmethod
    def update_assist(self, assist_id: str, data: dict[str, Any]) -> None: ...
    @abstractmethod
    def list_assists(self) -> list[dict[str, Any]]: ...
    @abstractmethod
    def put_operator(self, op_id: str, data: dict[str, Any]) -> None: ...
    @abstractmethod
    def list_operators(self) -> list[dict[str, Any]]: ...
    @abstractmethod
    def put_revoked(self, jti: str) -> None: ...
    @abstractmethod
    def list_revoked(self) -> list[str]: ...


class MemoryStore(StateStore):
    def __init__(self) -> None:
        self.leases: dict[str, dict] = {}
        self.assists: dict[str, dict] = {}
        self.operators: dict[str, dict] = {}
        self.revoked: set[str] = set()

    def put_lease(self, robot_id: str, data: dict[str, Any]) -> None:
        self.leases[robot_id] = data

    def get_leases(self) -> dict[str, dict[str, Any]]:
        return dict(self.leases)

    def delete_lease(self, robot_id: str) -> None:
        self.leases.pop(robot_id, None)

    def put_assist(self, assist_id: str, data: dict[str, Any]) -> None:
        self.assists[assist_id] = data

    def update_assist(self, assist_id: str, data: dict[str, Any]) -> None:
        self.assists.setdefault(assist_id, {}).update(data)

    def list_assists(self) -> list[dict[str, Any]]:
        return list(self.assists.values())

    def put_operator(self, op_id: str, data: dict[str, Any]) -> None:
        self.operators[op_id] = data

    def list_operators(self) -> list[dict[str, Any]]:
        return list(self.operators.values())

    def put_revoked(self, jti: str) -> None:
        self.revoked.add(jti)

    def list_revoked(self) -> list[str]:
        return sorted(self.revoked)


class SqliteStore(StateStore):
    def __init__(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS leases(robot_id TEXT PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS assists(id TEXT PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS operators(id TEXT PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS revoked(jti TEXT PRIMARY KEY);
            """
        )
        self.conn.commit()

    def put_lease(self, robot_id: str, data: dict[str, Any]) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO leases(robot_id, data) VALUES (?, ?)",
            (robot_id, json.dumps(data)),
        )
        self.conn.commit()

    def get_leases(self) -> dict[str, dict[str, Any]]:
        rows = self.conn.execute("SELECT robot_id, data FROM leases").fetchall()
        return {r: json.loads(d) for r, d in rows}

    def delete_lease(self, robot_id: str) -> None:
        self.conn.execute("DELETE FROM leases WHERE robot_id=?", (robot_id,))
        self.conn.commit()

    def put_assist(self, assist_id: str, data: dict[str, Any]) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO assists(id, data) VALUES (?, ?)",
            (assist_id, json.dumps(data)),
        )
        self.conn.commit()

    def update_assist(self, assist_id: str, data: dict[str, Any]) -> None:
        cur = self.conn.execute("SELECT data FROM assists WHERE id=?", (assist_id,)).fetchone()
        base = json.loads(cur[0]) if cur else {}
        base.update(data)
        self.put_assist(assist_id, base)

    def list_assists(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT data FROM assists").fetchall()
        return [json.loads(r[0]) for r in rows]

    def put_operator(self, op_id: str, data: dict[str, Any]) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO operators(id, data) VALUES (?, ?)",
            (op_id, json.dumps(data)),
        )
        self.conn.commit()

    def list_operators(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT data FROM operators").fetchall()
        return [json.loads(r[0]) for r in rows]

    def put_revoked(self, jti: str) -> None:
        self.conn.execute("INSERT OR IGNORE INTO revoked(jti) VALUES (?)", (jti,))
        self.conn.commit()

    def list_revoked(self) -> list[str]:
        return [r[0] for r in self.conn.execute("SELECT jti FROM revoked").fetchall()]


def recover_leases(store: StateStore, leases) -> list[str]:
    """Mark recovered sessions; robots stay held until resume."""
    recovered = []
    for robot_id, data in store.get_leases().items():
        recovered.append(robot_id)
        # caller marks supervisors HELD / sessions RECOVERED
    return recovered
