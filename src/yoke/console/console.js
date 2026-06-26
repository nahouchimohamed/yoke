let ws;
const log = (m) => { document.getElementById("log").textContent += m + "\n"; };
document.getElementById("claim").onclick = () => {
  const token = document.getElementById("token").value;
  const robot = document.getElementById("robot").value;
  ws = new WebSocket(`ws://${location.host}/ws/operator?token=${encodeURIComponent(token)}`);
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === "safety") document.getElementById("safety").textContent = msg.state + " " + (msg.reason||"");
    log(ev.data);
  };
  ws.onopen = () => {
    ws.send(JSON.stringify({v:1, type:"claim", robot_id: robot, mode:"direct"}));
  };
};
document.getElementById("estop").onclick = () => {
  if (ws) ws.send(JSON.stringify({v:1, type:"estop"}));
};
window.addEventListener("keydown", (e) => {
  if (!ws || ws.readyState !== 1) return;
  let vx=0, wz=0;
  if (e.key === "ArrowUp") vx = 0.3;
  if (e.key === "ArrowDown") vx = -0.3;
  if (e.key === "ArrowLeft") wz = 0.5;
  if (e.key === "ArrowRight") wz = -0.5;
  ws.send(JSON.stringify({v:1,type:"cmd",seq:Date.now(),sent_at_ns:Date.now()*1e6,base:{vx,wz},arm:{vx:0,vy:0,vz:0,wz:0}}));
  ws.send(JSON.stringify({v:1,type:"hb",seq:Date.now()}));
});
