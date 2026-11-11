"""Load test smoke."""
from yoke.loadtest import run_loadtest


def test_load_lte_smoke():
    result = run_loadtest(robots=5, operators=5, duration_s=1.0, profile="lte")
    assert result.robots == 5
    assert 0 <= result.command_loss <= 1
