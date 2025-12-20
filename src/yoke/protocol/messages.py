"""Operator, robot and gateway message models."""
from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, field_validator

MAX_MSG_BYTES = 64 * 1024


class Envelope(BaseModel):
    v: Literal[1] = 1
    type: str


class Claim(BaseModel):
    v: Literal[1] = 1
    type: Literal["claim"] = "claim"
    robot_id: str
    mode: Literal["direct", "shared", "supervisory"] = "direct"


class Release(BaseModel):
    v: Literal[1] = 1
    type: Literal["release"] = "release"


class BaseCmd(BaseModel):
    vx: float = 0.0
    wz: float = 0.0


class ArmCmd(BaseModel):
    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0
    wz: float = 0.0


class ToolCmd(BaseModel):
    action: str
    action_seq: int
    force: float = 0.0


class Cmd(BaseModel):
    v: Literal[1] = 1
    type: Literal["cmd"] = "cmd"
    seq: int
    sent_at_ns: int
    base: BaseCmd = Field(default_factory=BaseCmd)
    arm: ArmCmd = Field(default_factory=ArmCmd)
    tool: ToolCmd | None = None


class Hb(BaseModel):
    v: Literal[1] = 1
    type: Literal["hb"] = "hb"
    seq: int


class Ping(BaseModel):
    v: Literal[1] = 1
    type: Literal["ping"] = "ping"
    id: str
    t0_ns: int


class Resume(BaseModel):
    v: Literal[1] = 1
    type: Literal["resume"] = "resume"


class Estop(BaseModel):
    v: Literal[1] = 1
    type: Literal["estop"] = "estop"


class Goal(BaseModel):
    v: Literal[1] = 1
    type: Literal["goal"] = "goal"
    x: float
    y: float
    theta: float


class ProposalResponse(BaseModel):
    v: Literal[1] = 1
    type: Literal["proposal_response"] = "proposal_response"
    id: str
    decision: Literal["approve", "reject", "takeover"]


class AssistAccept(BaseModel):
    v: Literal[1] = 1
    type: Literal["assist_accept"] = "assist_accept"
    request_id: str


class AssistResolve(BaseModel):
    v: Literal[1] = 1
    type: Literal["assist_resolve"] = "assist_resolve"
    request_id: str
    outcome: str = "resolved"


class Transfer(BaseModel):
    v: Literal[1] = 1
    type: Literal["transfer"] = "transfer"
    to_operator: str


class ModeMsg(BaseModel):
    v: Literal[1] = 1
    type: Literal["mode"] = "mode"
    mode: Literal["direct", "shared", "supervisory"]


class EpisodeStart(BaseModel):
    v: Literal[1] = 1
    type: Literal["episode_start"] = "episode_start"
    label: str = ""


class EpisodeEnd(BaseModel):
    v: Literal[1] = 1
    type: Literal["episode_end"] = "episode_end"
    outcome: str = "ok"


class CameraCap(BaseModel):
    id: int
    name: str
    width: int
    height: int
    fps: float = 5.0


class Capabilities(BaseModel):
    base: bool = True
    arm: bool = False
    cameras: list[CameraCap] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    max_speed: float = 1.0


class Box(BaseModel):
    xmin: float
    ymin: float
    zmin: float
    xmax: float
    ymax: float
    zmax: float


class Hello(BaseModel):
    v: Literal[1] = 1
    type: Literal["hello"] = "hello"
    robot_id: str
    robot_type: str = "amr"
    site: str = "site-a"
    workspace_box: Box | None = None
    keepout_boxes: list[Box] = Field(default_factory=list)
    capabilities: Capabilities = Field(default_factory=Capabilities)
    codecs: list[str] = Field(default_factory=lambda: ["json"])


class Pose(BaseModel):
    x: float = 0.0
    y: float = 0.0
    theta: float = 0.0


class Telemetry(BaseModel):
    v: Literal[1] = 1
    type: Literal["telemetry"] = "telemetry"
    t_ns: int
    pose: Pose = Field(default_factory=Pose)
    vx: float = 0.0
    wz: float = 0.0
    arm_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0)
    obstacle_distance: float | None = None
    battery: float | None = None
    predicted_pose: Pose | None = None


class AssistRequest(BaseModel):
    v: Literal[1] = 1
    type: Literal["assist_request"] = "assist_request"
    reason: Literal[
        "grasp_failed", "obstructed", "localization_lost", "unknown_item", "other"
    ]
    priority: int = Field(ge=1, le=5, default=3)
    context: dict[str, Any] = Field(default_factory=dict)


class Proposal(BaseModel):
    v: Literal[1] = 1
    type: Literal["proposal"] = "proposal"
    id: str
    kind: str
    details: dict[str, Any] = Field(default_factory=dict)
    expires_ms: int = 5000


class ToolAck(BaseModel):
    v: Literal[1] = 1
    type: Literal["tool_ack"] = "tool_ack"
    action_seq: int
    ok: bool = True


class Pong(BaseModel):
    v: Literal[1] = 1
    type: Literal["pong"] = "pong"
    id: str
    t0_ns: int
    t1_ns: int | None = None
    t2_ns: int | None = None


class Welcome(BaseModel):
    v: Literal[1] = 1
    type: Literal["welcome"] = "welcome"
    features: list[str] = Field(default_factory=list)
    codec: str = "json"


class Claimed(BaseModel):
    v: Literal[1] = 1
    type: Literal["claimed"] = "claimed"
    session_id: str
    robot_id: str


class Denied(BaseModel):
    v: Literal[1] = 1
    type: Literal["denied"] = "denied"
    reason: str


class SafetyMsg(BaseModel):
    v: Literal[1] = 1
    type: Literal["safety"] = "safety"
    state: str
    reason: str = ""
    speed_scale: float = 1.0


class AssistOffer(BaseModel):
    v: Literal[1] = 1
    type: Literal["assist_offer"] = "assist_offer"
    request_id: str
    robot_id: str
    reason: str
    priority: int


class ModeChanged(BaseModel):
    v: Literal[1] = 1
    type: Literal["mode_changed"] = "mode_changed"
    mode: str


class EventMsg(BaseModel):
    v: Literal[1] = 1
    type: Literal["event"] = "event"
    name: str
    detail: dict[str, Any] = Field(default_factory=dict)


class Hold(BaseModel):
    v: Literal[1] = 1
    type: Literal["hold"] = "hold"
    reason: str = ""


OperatorMessage = Annotated[
    Claim
    | Release
    | Cmd
    | Hb
    | Ping
    | Resume
    | Estop
    | Goal
    | ProposalResponse
    | AssistAccept
    | AssistResolve
    | Transfer
    | ModeMsg
    | EpisodeStart
    | EpisodeEnd,
    Field(discriminator="type"),
]

RobotMessage = Annotated[
    Hello | Telemetry | AssistRequest | Proposal | ToolAck | Pong,
    Field(discriminator="type"),
]

_TYPE_MAP: dict[str, type[BaseModel]] = {
    m.model_fields["type"].default: m  # type: ignore[attr-defined]
    for m in (
        Claim, Release, Cmd, Hb, Ping, Resume, Estop, Goal, ProposalResponse,
        AssistAccept, AssistResolve, Transfer, ModeMsg, EpisodeStart, EpisodeEnd,
        Hello, Telemetry, AssistRequest, Proposal, ToolAck, Pong,
        Welcome, Claimed, Denied, SafetyMsg, AssistOffer, ModeChanged, EventMsg, Hold,
    )
}


def parse_message(data: dict[str, Any]) -> BaseModel:
    if not isinstance(data, dict):
        raise ValueError("message must be an object")
    if data.get("v") != 1:
        raise ValueError("unsupported version")
    t = data.get("type")
    cls = _TYPE_MAP.get(t)  # type: ignore[arg-type]
    if cls is None:
        raise ValueError(f"unknown type: {t}")
    return cls.model_validate(data)


def dump_message(msg: BaseModel) -> dict[str, Any]:
    return msg.model_dump(mode="json")
