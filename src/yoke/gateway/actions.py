"""Reliable ordered tool actions with acknowledgements."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PendingTool:
    action: str
    action_seq: int
    force: float
    last_sent_ns: int = 0
    retries: int = 0


@dataclass
class ToolQueue:
    max_pending: int = 8
    retry_ns: int = 100_000_000
    pending: list[PendingTool] = field(default_factory=list)
    acked: set[int] = field(default_factory=set)

    def enqueue(self, action: str, action_seq: int, force: float = 0.0) -> bool:
        if action_seq in self.acked:
            return False
        if any(p.action_seq == action_seq for p in self.pending):
            return False
        if len(self.pending) >= self.max_pending:
            return False
        self.pending.append(PendingTool(action, action_seq, force))
        return True

    def ack(self, action_seq: int, ok: bool = True) -> None:
        self.acked.add(action_seq)
        self.pending = [p for p in self.pending if p.action_seq != action_seq]

    def due(self, now_ns: int) -> list[PendingTool]:
        out: list[PendingTool] = []
        for p in self.pending:
            if p.last_sent_ns == 0 or now_ns - p.last_sent_ns >= self.retry_ns:
                p.last_sent_ns = now_ns
                p.retries += 1
                out.append(p)
        return out
