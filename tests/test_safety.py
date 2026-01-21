"""Safety stack tests."""
import random

from yoke.clock import FakeClock
from yoke.config import SafetySettings
from yoke.protocol.messages import ArmCmd, BaseCmd, Box
from yoke.safety.fixtures import project_arm
from yoke.safety.shaper import CommandShaper, ShaperConfig
from yoke.safety.supervisor import SafetySupervisor
from yoke.safety.watchdog import DeadmanWatchdog


def test_shaper_respects_accel():
    rng = random.Random(7)
    sh = CommandShaper(ShaperConfig(max_accel=2.0, max_angular_accel=3.0, dt_s=0.02))
    prev = 0.0
    for _ in range(200):
        target = rng.uniform(-2, 2)
        out, _ = sh.step(BaseCmd(vx=target, wz=0))
        assert abs(out.vx - prev) <= 2.0 * 0.02 + 1e-9
        prev = out.vx


def test_watchdog_hold_and_resume():
    clock = FakeClock()
    wd = DeadmanWatchdog()
    wd.on_hb(clock.now_ns())
    clock.advance(400_000_000)
    assert wd.tick(clock.now_ns()).value == "held"
    wd.request_resume()
    for _ in range(3):
        clock.advance(10_000_000)
        wd.on_hb(clock.now_ns())
        wd.on_cmd(clock.now_ns(), True)
        wd.tick(clock.now_ns())
    assert wd.state.value == "ok"


def test_resume_rejects_non_neutral():
    clock = FakeClock()
    wd = DeadmanWatchdog()
    wd.trip("test")
    wd.request_resume()
    clock.advance(10_000_000)
    wd.on_hb(clock.now_ns())
    wd.on_cmd(clock.now_ns(), False)
    wd.tick(clock.now_ns())
    assert wd.state.value == "held"


def test_estop_latched():
    s = SafetySupervisor()
    s.trigger_estop("op")
    out = s.step(0)
    assert out.state == "estop" and out.base.vx == 0
    assert not s.reset_estop(supervisor=False)
    assert s.reset_estop(supervisor=True)


def test_fixtures_block_keepout_entry():
    box = Box(xmin=0.4, ymin=-0.1, zmin=-0.1, xmax=0.6, ymax=0.1, zmax=0.1)
    cmd = project_arm((0.3, 0.0, 0.0), ArmCmd(vx=1.0), None, [box], 0.1)
    assert cmd.vx == 0.0


def test_governor_scales():
    s = SafetySupervisor(SafetySettings())
    s.on_hb(0)
    s.on_cmd(0, BaseCmd(vx=1.0), ArmCmd())
    out = s.step(0, rtt_p95_ms=260)
    assert 0.25 < out.speed_scale < 1.0
