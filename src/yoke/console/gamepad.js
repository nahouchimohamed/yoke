// Gamepad mapping with deadzone
export function readGamepad(deadzone=0.12){
  const gp = navigator.getGamepads && navigator.getGamepads()[0];
  if(!gp) return {vx:0,wz:0};
  let vx = -gp.axes[1], wz = -gp.axes[0];
  if(Math.abs(vx)<deadzone) vx=0;
  if(Math.abs(wz)<deadzone) wz=0;
  return {vx, wz};
}
