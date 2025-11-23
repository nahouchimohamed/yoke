"""Layered settings from YAML and environment."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class SafetySettings(BaseModel):
    control_hz: float = 50.0
    hb_timeout_ms: int = 300
    cmd_stale_ms: int = 200
    max_vx: float = 1.0
    max_wz: float = 1.5
    max_accel: float = 2.0
    max_angular_accel: float = 3.0
    max_arm_speed: float = 0.25
    max_arm_accel: float = 1.0
    governor_rtt_full_ms: float = 120.0
    governor_rtt_min_ms: float = 400.0
    governor_min_scale: float = 0.25
    governor_hold_ms: float = 500.0
    lease_ttl_s: float = 2.0
    resume_neutral_ticks: int = 3
    resume_hb_fresh_ms: int = 100
    rate_cmd_per_s: float = 100.0
    rate_cmd_burst: float = 150.0
    rate_other_per_s: float = 20.0
    rate_other_burst: float = 40.0
    rate_violation_s: float = 5.0
    shared_d_near: float = 0.3
    shared_d_far: float = 1.0
    fixture_horizon_s: float = 0.1


class AuthSettings(BaseModel):
    jwt_secret: str = Field(default="dev-only-change-me-please-32chars!!")
    jwt_alg: str = "HS256"
    token_ttl_s: int = 3600


class StoreSettings(BaseModel):
    backend: str = "memory"
    sqlite_path: str = "data/yoke.db"


class SiteLimits(BaseModel):
    max_sessions: int = 20
    max_spectators: int = 50


class AssistSettings(BaseModel):
    offer_timeout_s: float = 15.0
    sla_s: float = 60.0


class RecordingSettings(BaseModel):
    root: str = "recordings"
    retain_days: int = 14


class Settings(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8080
    site: str = "site-a"
    safety: SafetySettings = Field(default_factory=SafetySettings)
    auth: AuthSettings = Field(default_factory=AuthSettings)
    store: StoreSettings = Field(default_factory=StoreSettings)
    assist: AssistSettings = Field(default_factory=AssistSettings)
    recording: RecordingSettings = Field(default_factory=RecordingSettings)
    site_limits: dict[str, SiteLimits] = Field(default_factory=dict)


def _set_path(data: dict[str, Any], parts: list[str], value: str) -> None:
    cur: Any = data
    for p in parts[:-1]:
        cur = cur.setdefault(p.lower(), {})
    key = parts[-1].lower()
    if value.lower() in {"true", "false"}:
        cur[key] = value.lower() == "true"
        return
    try:
        if "." in value:
            cur[key] = float(value)
        else:
            cur[key] = int(value)
        return
    except ValueError:
        cur[key] = value


def load_settings(path: str | Path | None = None) -> Settings:
    data: dict[str, Any] = {}
    if path is None:
        path = os.environ.get("YOKE_CONFIG", "yoke.yaml")
    p = Path(path)
    if p.is_file():
        loaded = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ValueError("config root must be a mapping")
        data.update(loaded)
    for key, value in os.environ.items():
        if not key.startswith("YOKE_") or key == "YOKE_CONFIG":
            continue
        parts = key[len("YOKE_") :].split("__")
        _set_path(data, parts, value)
    return Settings.model_validate(data)
