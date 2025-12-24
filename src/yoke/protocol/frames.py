"""Binary camera frame header."""
from __future__ import annotations

import struct
from dataclasses import dataclass

HEADER = struct.Struct("!2sBBIQHH")
MAGIC = b"YF"
VERSION = 1


@dataclass(frozen=True)
class FrameHeader:
    camera_id: int
    frame_seq: int
    captured_at_ns: int
    width: int
    height: int


def encode_frame(header: FrameHeader, payload: bytes) -> bytes:
    head = HEADER.pack(
        MAGIC,
        VERSION,
        header.camera_id & 0xFF,
        header.frame_seq & 0xFF,
        header.captured_at_ns & 0xFFFFFFFFFFFFFFFF,
        header.width & 0xFFFF,
        header.height & 0xFFFF,
    )
    return head + payload


def decode_frame(data: bytes) -> tuple[FrameHeader, bytes]:
    if len(data) < HEADER.size:
        raise ValueError("frame too short")
    magic, ver, cam, seq, ts, w, h = HEADER.unpack_from(data)
    if magic != MAGIC:
        raise ValueError("bad magic")
    if ver != VERSION:
        raise ValueError("bad version")
    return (
        FrameHeader(camera_id=cam, frame_seq=seq, captured_at_ns=ts, width=w, height=h),
        data[HEADER.size :],
    )
