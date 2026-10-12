"""Recording replay shape test."""
from pathlib import Path

from yoke.clock import FakeClock
from yoke.protocol.messages import BaseCmd
from yoke.recording.recorder import Recorder, replay_operator_msgs, export_csv
from yoke.safety.supervisor import SafetySupervisor


def test_replay_shaped_stream(tmp_path):
    rec = Recorder(tmp_path, "s1")
    clock = FakeClock()
    for i in range(5):
        rec.write(clock.now_ns(), "op", "gw", {"v": 1, "type": "cmd", "seq": i, "sent_at_ns": clock.now_ns(), "base": {"vx": 0.5, "wz": 0}, "arm": {"vx": 0, "vy": 0, "vz": 0, "wz": 0}})
        clock.advance(20_000_000)
    rec.close()
    sup = SafetySupervisor()
    shaped = []
    clock2 = FakeClock()
    for delay, msg in replay_operator_msgs(rec.path, speed=1000):
        base = BaseCmd(**msg["base"])
        sup.on_hb(clock2.now_ns())
        sup.on_cmd(clock2.now_ns(), base, __import__("yoke.protocol.messages", fromlist=["ArmCmd"]).ArmCmd())
        shaped.append(sup.step(clock2.now_ns()).base.vx)
        clock2.advance(20_000_000)
    # monotonic slew toward 0.5
    assert shaped[-1] > shaped[0]
    export_csv(rec.path, tmp_path / "out.csv")
    assert (tmp_path / "out.csv").exists()
