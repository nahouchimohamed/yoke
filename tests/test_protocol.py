"""Protocol validation tests."""
import pytest
from pydantic import ValidationError

from yoke.protocol.codec import JsonCodec, MsgpackCodec, negotiate_codec
from yoke.protocol.frames import FrameHeader, decode_frame, encode_frame
from yoke.protocol.messages import Cmd, Hello, parse_message, MAX_MSG_BYTES


def test_parse_cmd():
    msg = parse_message({"v": 1, "type": "cmd", "seq": 1, "sent_at_ns": 0, "base": {"vx": 0.1, "wz": 0}})
    assert isinstance(msg, Cmd)
    assert msg.base.vx == 0.1


def test_reject_bad_version():
    with pytest.raises(ValueError):
        parse_message({"v": 2, "type": "hb", "seq": 1})


def test_reject_unknown_type():
    with pytest.raises(ValueError):
        parse_message({"v": 1, "type": "nope"})


def test_oversized_json():
    codec = JsonCodec()
    huge = Hello(robot_id="r" + "x" * (MAX_MSG_BYTES))
    with pytest.raises(ValueError):
        codec.encode(huge)


def test_msgpack_roundtrip():
    codec = MsgpackCodec()
    msg = Hello(robot_id="r1", codecs=["json", "msgpack"])
    raw = codec.encode(msg)
    back = codec.decode(raw)
    assert back.robot_id == "r1"


def test_frame_roundtrip():
    raw = encode_frame(FrameHeader(1, 2, 3, 4, 5), b"abc")
    h, payload = decode_frame(raw)
    assert h.camera_id == 1 and payload == b"abc"


def test_negotiate():
    assert negotiate_codec(["json"]) == "json"
    assert negotiate_codec(["msgpack", "json"]) == "msgpack"
