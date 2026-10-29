async function tick(){
  try{
    const r = await fetch("/v1/robots");
    const s = await fetch("/v1/sessions");
    document.getElementById("snap").textContent = JSON.stringify({robots:await r.json(), sessions:await s.json()}, null, 2);
  }catch(e){ document.getElementById("snap").textContent = String(e); }
}
setInterval(tick, 500); tick();
