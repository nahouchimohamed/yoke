# Hazard analysis

| Hazard | Cause | Mitigation | Code | Test |
|--------|-------|------------|------|------|
| Link loss | Network drop | Deadman hold | safety/watchdog.py | test_outage_holds |
| Stale command | High latency | Neutral after cmd_stale_ms | gateway/operator_ws.py | test_watchdog_hold_and_resume |
| Duplicate operators | Race on claim | Single lease | session/leases.py | test_single_controller |
| Runaway velocity | Large step | Shaper accel limits | safety/shaper.py | test_shaper_respects_accel |
| Mode switch step | Mode change mid-motion | Require neutral | session/modes.py | test_mode_no_velocity_step_on_switch |
| E-stop not latched | Accidental clear | Supervisor reset only | safety/estop.py | test_estop_latched |
| Operator unavailable | Assist unanswered | Offer timeout + escalate | assist/queue.py | test_offer_timeout_and_escalation |
| Gateway restart | Process crash | Recover leases held | store/base.py | test_memory_and_sqlite |
| Slow consumer | Spectator lag | Drop-oldest + eviction | gateway/fanout.py | (fanout unit) |
| Malformed flood | Bad client | Rate limiter close | safety/rate_limit.py | (limiter) |
| Token replay | Stolen JWT | jti revocation | auth/revocation.py | test_revocation |
| Keep-out violation | Arm toward fixture | Virtual fixtures | safety/fixtures.py | test_fixtures_block_keepout_entry |
