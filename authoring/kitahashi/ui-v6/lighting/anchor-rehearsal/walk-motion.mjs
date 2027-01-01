// A mild, distance-driven head oscillation in render space only.
// Player physics and audio use the unmodified capsule and eye height.
const TAU=2*Math.PI,clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const zero=()=>({phase:0,amount:0,side:0,vertical:0,pitch:0,speed:0});
export function createWalkMotion(){
 let s=zero();
 function reset(){s=zero();return {...s};}
 function advance(distance,dt,{enabled=true,crouched=false,running=false}={}){
  if(!enabled)return reset();
  dt=clamp(Number.isFinite(dt)?dt:0,0,.12);
  const d=Math.max(0,Number.isFinite(distance)?distance:0);
  const stride=crouched?.52:running?.91:.74;
  s.phase=(s.phase+d/stride*TAU)%(2*TAU);
  const speed=dt>0?d/dt:0;
  const goal=clamp(speed/(crouched?.9:running?3.65:1.83),0,1);
  const blend=1-Math.exp(-(goal>s.amount?8:12)*dt);
  s.amount+=(goal-s.amount)*blend;s.speed=speed;
  if(s.amount<1e-4)s.amount=0;
  const vertical=crouched?.010:running?.027:.018,side=crouched?.006:running?.020:.012;
  // A complete lateral weight transfer takes two footsteps; vertical
  // elevation and small stabilized head pitch repeat at each footstep.
  s.vertical=vertical*s.amount*Math.sin(s.phase);
  s.side=side*s.amount*Math.sin(s.phase*.5);
  s.pitch=(crouched?.0018:running?.005:.0035)*s.amount*Math.cos(s.phase);
  return {...s};
 }
 function view(p,blocks=()=>false){
  const x=p.x+Math.cos(p.yaw)*s.side,z=p.z+Math.sin(p.yaw)*s.side;
  const safe=!blocks(x,z);
  return {...p,x:safe?x:p.x,z:safe?z:p.z,y:p.y+s.vertical,pitch:clamp(p.pitch+s.pitch,-1.28,1.23)};
 }
 return {advance,view,reset,state:()=>({...s})};
}
