"""CLI: serve, token and sim-robot commands."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

from yoke import __version__
from yoke.auth.tokens import issue_token
from yoke.config import load_settings


def cmd_token(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    token = issue_token(
        settings.auth.jwt_secret,
        sub=args.sub,
        roles=args.roles.split(","),
        sites=args.sites.split(","),
        ttl_s=args.ttl,
    )
    print(token)
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from yoke.gateway.app import create_app

    settings = load_settings(args.config)
    app = create_app(settings)
    uvicorn.run(app, host=args.host or settings.host, port=args.port or settings.port)
    return 0


async def _sim_robot(url: str, robot_id: str) -> None:
    import websockets

    from yoke.protocol.messages import Hello, Telemetry, Pose, Capabilities
    from yoke.sim.robot_agent import RobotAgent

    agent = RobotAgent()
    async with websockets.connect(url) as ws:
        hello = Hello(robot_id=robot_id, capabilities=Capabilities(base=True, arm=True, tools=["vacuum"]))
        await ws.send(json.dumps(hello.model_dump()))
        await ws.recv()
        t = 0
        while True:
            state = agent.step(0.05)
            tel = Telemetry(
                t_ns=t,
                pose=state["pose"],
                vx=state["vx"],
                wz=state["wz"],
                arm_xyz=state["arm_xyz"],
                obstacle_distance=state["obstacle_distance"],
            )
            await ws.send(json.dumps(tel.model_dump(mode="json")))
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=0.05)
                msg = json.loads(raw)
                if msg.get("type") == "cmd":
                    from yoke.protocol.messages import BaseCmd, ArmCmd

                    b = msg.get("base", {})
                    a = msg.get("arm", {})
                    agent.set_cmd(BaseCmd(**b), ArmCmd(**a))
            except TimeoutError:
                pass
            t += 50_000_000


def cmd_sim_robot(args: argparse.Namespace) -> int:
    asyncio.run(_sim_robot(args.url, args.robot_id))
    return 0


def cmd_loadtest(args: argparse.Namespace) -> int:
    from yoke.loadtest import main_json

    print(
        main_json(
            robots=args.robots,
            operators=args.operators,
            duration_s=args.duration,
            profile=args.profile,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yoke")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--config", default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("serve")
    p.add_argument("--host", default=None)
    p.add_argument("--port", type=int, default=None)
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("token")
    p.add_argument("--sub", required=True)
    p.add_argument("--roles", default="operator")
    p.add_argument("--sites", default="site-a")
    p.add_argument("--ttl", type=int, default=3600)
    p.set_defaults(func=cmd_token)

    p = sub.add_parser("sim-robot")
    p.add_argument("--url", default="ws://127.0.0.1:8080/ws/robot")
    p.add_argument("--robot-id", default="r1")
    p.set_defaults(func=cmd_sim_robot)

    p = sub.add_parser("loadtest")
    p.add_argument("--robots", type=int, default=10)
    p.add_argument("--operators", type=int, default=10)
    p.add_argument("--duration", type=float, default=5.0)
    p.add_argument("--profile", default="lte", choices=["wifi", "lte", "lossy"])
    p.set_defaults(func=cmd_loadtest)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
