"""Netsim and deadman interaction."""
from yoke.clock import FakeClock
from yoke.netsim import ImpairedLink
from yoke.safety.watchdog import DeadmanWatchdog


def test_outage_holds():
    clock = FakeClock()
    link = ImpairedLink(clock, delay_ms=0, loss=1.0, seed=1)
    wd = DeadmanWatchdog()
    wd.on_hb(clock.now_ns())
    link.send("hb")
    assert link.recv_ready() == []
    clock.advance(400_000_000)
    assert wd.tick(clock.now_ns()).value == "held"


def test_resume_needs_neutral_and_hb():
    clock = FakeClock()
    wd = DeadmanWatchdog()
    wd.trip("outage")
    wd.request_resume()
    clock.advance(5_000_000)
    wd.on_hb(clock.now_ns())
    wd.on_cmd(clock.now_ns(), True)
    wd.on_cmd(clock.now_ns(), True)
    wd.on_cmd(clock.now_ns(), True)
    wd.tick(clock.now_ns())
    assert wd.state.value == "ok"
