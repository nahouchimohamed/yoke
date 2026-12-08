"""Gateway session with simulated robot/operator pieces."""
from yoke.clock import FakeClock
from yoke.gateway.control_loop import ControlLoop
from yoke.gateway.registry import Registry
from yoke.protocol.messages import Capabilities, Hello, Box
from yoke.session.leases import LeaseManager
from yoke.session.models import Session
from yoke.sim.robot_agent import RobotAgent
from yoke.sim.operator_agent import OperatorAgent


def test_control_loop_shapes():
    reg = Registry()
    leases = LeaseManager()
    clock = FakeClock()
    hello = Hello(
        robot_id="r1",
        capabilities=Capabilities(base=True, arm=True),
        workspace_box=Box(xmin=0,ymin=0,zmin=0,xmax=1,ymax=1,zmax=1),
    )
    conn = reg.add_robot(hello, ws=None, codec="json")
    session = Session.create("alice", "r1", "site-a", clock.now_ns())
    leases.claim(session, clock.now_ns())
    conn.supervisor.on_hb(clock.now_ns())
    conn.supervisor.on_cmd(clock.now_ns(), __import__("yoke.protocol.messages", fromlist=["BaseCmd"]).BaseCmd(vx=0.5), __import__("yoke.protocol.messages", fromlist=["ArmCmd"]).ArmCmd())
    loop = ControlLoop(reg, leases, clock, hz=50)
    out = loop.step(clock.now_ns())
    assert out and out[0]["msg"]["type"] == "cmd"


def test_sim_agents_move():
    robot = RobotAgent()
    op = OperatorAgent(vx=0.4)
    cmd = op.command(0)
    robot.set_cmd(cmd.base)
    before = robot.pose.x
    robot.step(0.1)
    assert robot.pose.x != before or robot.vx != 0
