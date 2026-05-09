# Yoke

Remote-operation gateway for warehouse robots. Operators claim a robot, stream
control commands, and receive telemetry and low-rate camera frames. The gateway
enforces safety limits, arbitrates control leases, and keeps an audit trail.

Simulation and software safety only — a hardware e-stop is still required on any
physical robot.


## Quick start

```bash
pip install -e .[dev]
yoke serve
yoke token --sub alice --roles operator --sites site-a
```
