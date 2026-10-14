"""NDJSON session recorder, episodes, replay, retention, export."""
from __future__ import annotations

import csv
import gzip
import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


@dataclass
class Recorder:
    root: Path
    session_id: str
    _fh: Any = field(default=None, repr=False)

    def __post_init__(self) -> None:
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        path = self.root / day
        path.mkdir(parents=True, exist_ok=True)
        self.path = path / f"{self.session_id}.ndjson"
        self._fh = self.path.open("a", encoding="utf-8")

    def write(self, t_ns: int, src: str, dst: str, msg: dict[str, Any]) -> None:
        self._fh.write(json.dumps({"t_ns": t_ns, "src": src, "dst": dst, "msg": msg}) + "\n")
        self._fh.flush()

    def episode_start(self, t_ns: int, label: str = "") -> None:
        self.write(t_ns, "op", "gw", {"v": 1, "type": "episode_start", "label": label})

    def episode_end(self, t_ns: int, outcome: str = "ok") -> None:
        self.write(t_ns, "op", "gw", {"v": 1, "type": "episode_end", "outcome": outcome})

    def close(self) -> None:
        if self._fh:
            self._fh.close()
            self._fh = None


def iter_recording(path: Path) -> Iterator[dict[str, Any]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def replay_operator_msgs(path: Path, speed: float = 1.0):
    """Yield (delay_s, msg) for operator→gateway messages."""
    last_t = None
    for row in iter_recording(path):
        if row.get("src") != "op":
            continue
        t = row["t_ns"]
        delay = 0.0 if last_t is None else max(0.0, (t - last_t) / 1e9 / speed)
        last_t = t
        yield delay, row["msg"]


def rotate_and_prune(root: Path, retain_days: int = 14) -> None:
    import time

    now = time.time()
    for p in root.rglob("*.ndjson"):
        age_days = (now - p.stat().st_mtime) / 86400
        if age_days > 1 and not str(p).endswith(".gz"):
            gz = p.with_suffix(p.suffix + ".gz")
            with p.open("rb") as f_in, gzip.open(gz, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out)
            p.unlink()
        if age_days > retain_days:
            target = p if p.exists() else p.with_suffix(p.suffix + ".gz")
            if target.exists():
                target.unlink()


def export_csv(path: Path, out_csv: Path) -> None:
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["t_ns", "src", "dst", "type"])
        for row in iter_recording(path):
            w.writerow([row["t_ns"], row["src"], row["dst"], row["msg"].get("type")])
