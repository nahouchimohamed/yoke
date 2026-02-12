"""Latched emergency stop with supervisor reset."""
from __future__ import annotations


class Estop:
    def __init__(self) -> None:
        self.latched = False
        self.reason = ""

    def trigger(self, reason: str = "operator") -> None:
        self.latched = True
        self.reason = reason

    def reset(self, supervisor: bool = False) -> bool:
        if not supervisor:
            return False
        self.latched = False
        self.reason = ""
        return True
