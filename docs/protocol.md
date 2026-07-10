# Protocol

Messages are JSON objects with `v: 1` and a `type` discriminator. MessagePack
may be negotiated through `hello.codecs` / `welcome.codec`.

## Operator → gateway

`claim`, `release`, `cmd`, `hb`, `ping`, `resume`, `estop`, `goal`,
`proposal_response`, `assist_accept`, `assist_resolve`, `transfer`, `mode`,
`episode_start`, `episode_end`.

## Robot → gateway

`hello`, `telemetry`, `assist_request`, `proposal`, `tool_ack`, `pong`.

## Camera frames

Binary header `struct "!2sBBIQHH"` with magic `YF`. Frame relay is a low-rate
proxy; production video belongs on WebRTC.
