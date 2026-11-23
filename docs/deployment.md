# Deployment

Docker Compose brings up the gateway. For production, put a TLS terminator in
front, rotate `YOKE_JWT_SECRET`, and use the SQLite or a future HA store.

## Roadmap

- WebRTC media path
- Multi-camera sync
- mTLS device certificates
- LeRobot dataset export
- Redis/Postgres HA store
