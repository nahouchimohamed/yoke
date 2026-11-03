# Operations

1. Set `YOKE_JWT_SECRET` (≥ 32 chars).
2. `yoke serve`
3. `yoke token --sub alice --roles operator --sites site-a`
4. Open `/console`, paste token, claim a robot.
5. Supervisors use `/ops` for fleet and assist board.

Graceful shutdown sends hold to robots and closes sockets.
