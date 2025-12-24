"""JSON and MessagePack codecs."""
from __future__ import annotations

import json
from typing import Any, Protocol

import msgpack

from yoke.protocol.messages import MAX_MSG_BYTES, dump_message, parse_message
from pydantic import BaseModel


class Codec(Protocol):
    name: str

    def encode(self, msg: BaseModel) -> bytes: ...
    def decode(self, data: bytes) -> BaseModel: ...


class JsonCodec:
    name = "json"

    def encode(self, msg: BaseModel) -> bytes:
        raw = json.dumps(dump_message(msg), separators=(",", ":")).encode("utf-8")
        if len(raw) > MAX_MSG_BYTES:
            raise ValueError("message too large")
        return raw

    def decode(self, data: bytes) -> BaseModel:
        if len(data) > MAX_MSG_BYTES:
            raise ValueError("message too large")
        return parse_message(json.loads(data.decode("utf-8")))


class MsgpackCodec:
    name = "msgpack"

    def encode(self, msg: BaseModel) -> bytes:
        raw = msgpack.packb(dump_message(msg), use_bin_type=True)
        assert isinstance(raw, (bytes, bytearray))
        if len(raw) > MAX_MSG_BYTES:
            raise ValueError("message too large")
        return bytes(raw)

    def decode(self, data: bytes) -> BaseModel:
        if len(data) > MAX_MSG_BYTES:
            raise ValueError("message too large")
        obj = msgpack.unpackb(data, raw=False)
        if not isinstance(obj, dict):
            raise ValueError("msgpack root must be a map")
        return parse_message(obj)


def get_codec(name: str) -> Codec:
    if name == "msgpack":
        return MsgpackCodec()
    if name == "json":
        return JsonCodec()
    raise ValueError(f"unknown codec: {name}")


def negotiate_codec(robot_codecs: list[str], preferred: list[str] | None = None) -> str:
    order = preferred or ["msgpack", "json"]
    available = set(robot_codecs) | {"json"}
    for name in order:
        if name in available:
            return name
    return "json"
