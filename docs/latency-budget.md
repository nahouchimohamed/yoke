# Latency budget

Default control rate: 50 Hz.

| Path | Target |
|------|--------|
| Operator cmd → shaped robot cmd | < 40 ms local |
| Heartbeat timeout | 300 ms |
| Command stale → neutral | 200 ms |
| Governor full scale | RTT p95 ≤ 120 ms |
| Governor min scale / hold | RTT p95 ≥ 400 ms |

Numbers in the README come only from measured `yoke loadtest` / bench runs.
