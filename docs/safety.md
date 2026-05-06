# Safety model

Software e-stop and watchdog **supplement and never replace** a hardware e-stop.

- Deadman: heartbeat timeout holds the robot; resume needs explicit `resume`,
  fresh heartbeats, and neutral commands for several ticks.
- Latency governor scales speed from RTT p95 (full below 120 ms, min at 400 ms).
- Virtual fixtures project arm velocity away from keep-out boxes.
- E-stop is latched until a supervisor resets it.

See also the latency budget document.
