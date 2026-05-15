"""Scripted operator agent for tests and loadtest."""
from __future__ import annotations

from dataclasses import dataclass, field

from yoke.protocol.messages import BaseCmd, Cmd, Hb


@dataclass
class OperatorAgent:
    seq: int = 0
    hb_seq: int = 0
    vx: float = 0.0
    wz: float = 0.0

    def heartbeat(self) -> Hb:
        self.hb_seq += 1
        return Hb(seq=self.hb_seq)

    def command(self, now_ns: int) -> Cmd:
        self.seq += 1
        return Cmd(seq=self.seq, sent_at_ns=now_ns, base=BaseCmd(vx=self.vx, wz=self.wz))
