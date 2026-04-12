"""Synthetic camera frames with capture timestamps."""
from __future__ import annotations

from yoke.protocol.frames import FrameHeader, encode_frame


def make_frame(
    camera_id: int,
    frame_seq: int,
    captured_at_ns: int,
    width: int = 64,
    height: int = 48,
    seed: int = 0,
) -> bytes:
    # tiny synthetic RGB payload
    payload = bytes(((seed + i) % 256) for i in range(width * height * 3))
    return encode_frame(
        FrameHeader(camera_id, frame_seq, captured_at_ns, width, height),
        payload,
    )
