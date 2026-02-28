"""Session lease and mode tests."""
from yoke.clock import FakeClock
from yoke.protocol.messages import BaseCmd
from yoke.session.leases import LeaseManager
from yoke.session.modes import apply_mode_scale, can_switch_mode, shared_scale
from yoke.session.models import ControlMode, Session


def test_single_controller():
    clock = FakeClock()
    lm = LeaseManager(ttl_s=2)
    s1 = Session.create("a", "r1", "site-a", clock.now_ns())
    s2 = Session.create("b", "r1", "site-a", clock.now_ns())
    assert lm.claim(s1, clock.now_ns()) is not None
    assert lm.claim(s2, clock.now_ns()) is None


def test_mode_no_velocity_step_on_switch():
    assert can_switch_mode(True)
    assert not can_switch_mode(False)
    base = BaseCmd(vx=1.0, wz=0.5)
    assert apply_mode_scale(ControlMode.SUPERVISORY, base, None).vx == 0
    assert abs(shared_scale(0.65) - 0.5) < 1e-9
