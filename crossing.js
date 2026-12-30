import {railPose} from './rail-pose.mjs';
// Fictional 2004 Japanese local railway in Yomichi. Simulation/visual/audio
// share a single clock. This is game logic, NOT a railway control system.
const clamp=(v,l,h)=>Math.min(h,Math.max(l,v));
const finite=(x,d=0)=>Number.isFinite(x)?x:d;
const BASE=Object.freeze({
  trackZ:-29.95,railY:.139,gauge:1.067,deckHalfWidth:3.45,roadCenterX:0,
  safeNearZ:-27.82,safeFarZ:-32.00,safeMargin:.34, // includes train envelope
  gatePivots:[[-3.5,1.15,-27.82],[3.6,1.15,-32]],
  fences:[[-27.82,-15.95,-3.82],[-27.82,3.82,15.95],[-31.65,3.82,15.95],[-31.65,-15.95,-10.80],[-31.65,-4.10,-3.77]],
  lampPositions:[[-4.01067,2.48,-27.18649],[4.11067,2.48,-32.62351]] /* source-equipment-lamps */,
  train:{carLength:17.30,gap:.48,speed:8.50,startDistance:138,endDistance:138,wheelRadius:.43,z:-29.95},
  firstWait:[32,52],between:[125,240],retry:[35,70],warn:5.4,lower:3.8,maxHold:24,preTrain:3.8,after:2.4,raise:3.6,pulse:.45,
});
export const DEFAULT_CROSSING=BASE;
function p2(q){if(Array.isArray(q))return{x:finite(q[0],NaN),z:finite(q.length===3?q[2]:q[1],NaN)};return{x:finite(q?.x,NaN),z:finite(q?.z,NaN)}}
function deepFreezeCfg(cfg){return Object.freeze({...BASE,...cfg,train:Object.freeze({...BASE.train,...(cfg?.train||{})})})}
export function createCrossing({cfg={},onEvent=()=>{},random=Math.random}={}){
 const C=deepFreezeCfg(cfg),T=C.train,len=T.carLength*2+T.gap;
 if(!(C.safeNearZ>C.safeFarZ&&C.warn>0&&C.lower>0&&C.raise>0&&C.pulse>0&&T.speed>0&&T.wheelRadius>0&&T.carLength>0&&T.startDistance>C.deckHalfWidth&&T.endDistance>C.deckHalfWidth))throw Error('Invalid crossing dimensions');
 const rand=(range)=>range[0]+(range[1]-range[0])*clamp(finite(random(),.5),0,1);
 const totalTrain=(T.startDistance+T.endDistance+len)/T.speed;
 const soundStart=(T.startDistance-60)/T.speed,soundDuration=(120+len)/T.speed;
 let phase='idle',age=0,sim=0,cycle=0,wait=rand(C.firstWait),heading=1,warningAge=0,hold=0,progress=0,prevPulse=-1,cancelled=false,motionActive=false,lastPos={x:0,z:0},otherOccupants=[],discardedForegroundSeconds=0;
 const zone=(p,r=.21)=>Number.isFinite(p.z)&&p.z>=C.safeFarZ-C.safeMargin-r&&p.z<=C.safeNearZ+C.safeMargin+r;
 const occupied=p=>zone(p)||otherOccupants.some(q=>zone(q));
 const emit=(type,detail={})=>{try{onEvent({type,cycle,phase,sim,...detail})}catch(e){console.warn('Crossing observer:',e)}};
 function switchPhase(p){phase=p;age=0;emit('phase',{name:p})}
 function idle(retry=false){phase='idle';age=0;hold=0;warningAge=0;progress=0;motionActive=false;prevPulse=-1;cancelled=retry;wait=rand(retry?C.retry:C.between);emit('phase',{name:'idle',nextIn:wait,cancelled:retry});}
 function warn(){++cycle;warningAge=0;prevPulse=-1;hold=0;cancelled=false;switchPhase('warning')}
 function danger(){return !['idle','warning','departing'].includes(phase)}
 // While lowering/closed/raising, do not let a swept segment enter the rail strip.
 // At open warning the player is allowed to finish crossing. If an unexpected
 // respawn/controller movement places them inside, allow movement out, never trap
 // or teleport. The real fence/boundary geometry remains the renderer's job.
 function blocksMove(from,to,r=.21){
   const a=p2(from),b=p2(to),n=C.safeNearZ+C.safeMargin+r,f=C.safeFarZ-C.safeMargin-r;
   if(![a.x,a.z,b.x,b.z].every(Number.isFinite))return true;
   // Physical cabinet boxes and flank fences shown by crossing-render.js.
   // The fences occupy only the deck flanks; actual open road remains usable.
   for(let pivot of C.gatePivots){for(let sign of [-1,1]){
     let cx=Math.abs(pivot[0])*sign,cz=pivot[2];
     if(Math.abs(b.x-cx)<.235+r&&Math.abs(b.z-cz)<.23+r&&Math.hypot(b.x-cx,b.z-cz)<=Math.hypot(a.x-cx,a.z-cz)+1e-5)return true
   }}
   for(let [z,left,right] of C.fences){
    let dx=b.x-a.x,dz=b.z-a.z,t=clamp((z-a.z)/(dz||1e-8),0,1),sx=a.x+t*dx;
    if(Math.abs(a.z+t*dz-z)<.04+r&&sx>=left-r&&sx<=right+r&&Math.abs(b.z-z)<=Math.abs(a.z-z)+1e-6)return true
   }
   // A lit warning also refuses new ingress; anyone already within the clear
   // zone can walk out, and the actual train never starts over an occupied way.
   if(!danger()&&phase!=='warning')return false;
   if(a.z>n)return b.z<=n;
   if(a.z<f)return b.z>=f;
   // Already in the strip because of externally supplied pose. Permit a clear
   // path out rather than insisting on an impossible gate/thickness check.
   return false;
 }
 function trainBounds(){
 const d=progress*T.speed,front=heading*(-T.startDistance+d),tail=front-heading*len;return{front,tail}
 }
 function adv(h,p){
 sim+=h;age+=h;if(phase!=='idle'&&phase!=='departing')warningAge+=h;
 if(motionActive){progress=Math.min(totalTrain,progress+h);if(progress>=totalTrain){motionActive=false;emit('train-end')}}
 if(phase==='idle'&&age>=wait)warn();
 else if(phase==='warning'&&age>=C.warn){
  if(occupied(p)){hold+=h;if(hold>=C.maxHold)idle(true)}
  else switchPhase('lowering');
 }else if(phase==='lowering'){
  if(occupied(p)){cancelled=true;raiseStart=clamp(age/C.lower,0,1);switchPhase('opening')}
  else if(age>=C.lower)switchPhase('closed');
 }else if(phase==='closed'){
  if(occupied(p)){cancelled=true;raiseStart=1;switchPhase('opening')}
  else if(age>=C.preTrain){progress=0;motionActive=true;switchPhase('passing');emit('train-start',{heading,duration:totalTrain})}
 }else if(phase==='passing'){
  // Release the road when the physical tail has cleared its deck envelope.
  // Do not wait for a car to reach the far portal, and don't pop it out of view.
  if(heading*trainBounds().tail>C.deckHalfWidth+1.15){switchPhase('clearing');emit('track-cleared')}
 }else if(phase==='clearing'&&age>=C.after){raiseStart=1;switchPhase('opening')}
 else if(phase==='opening'&&age>=C.raise){
   if(cancelled){idle(true)}else{switchPhase('departing');warningAge=0;prevPulse=-1;if(!motionActive){heading=-heading;idle(false)}}
 }else if(phase==='departing'&&!motionActive){heading=-heading;idle(false)}
 if(phase!=='idle'&&phase!=='departing'){
  let pulse=Math.floor(warningAge/C.pulse);
  if(pulse!==prevPulse){prevPulse=pulse;emit('signal',{pulse,light:pulse&1})}
 }
 }
 let raiseStart=1;
 function step(dt,player=lastPos,playing=true,occupants=[]){
   const p=p2(player);if(!playing)return snapshot();lastPos=p;otherOccupants=(Array.isArray(occupants)?occupants:[]).map(p2).filter(q=>Number.isFinite(q.z)&&Number.isFinite(q.x));
   // Active foreground clock takes the real elapsed time up to two seconds and substeps transitions.
   // A hidden tab/massive stall never silently advances the train across the player.
   let raw=Math.max(0,finite(dt));let remaining=clamp(raw,0,2);
   discardedForegroundSeconds+=Math.max(0,raw-2);
   while(remaining>1e-8){let h=Math.min(remaining,.025);adv(h,p);remaining-=h}return snapshot();
 }
 function coach(s,k,dist){
 const facing=k===0?heading:-heading;
 const A=railPose(s-5.17),B=railPose(s+5.17),dx=B.x-A.x,dz=B.z-A.z,L=Math.hypot(dx,dz)||1,axis=[facing*dx/L,facing*dz/L],O=[(A.x+B.x)/2,C.railY,(A.z+B.z)/2];
 const J=[-6.12,-4.22,4.22,6.12,-5.17,5.17].map((d,i)=>{
  let q=railPose(s+facing*d);return{pos:[q.x,C.railY+(i<4?T.wheelRadius:0),q.z],axis:[facing*q.dx,facing*q.dz],s:s+facing*d}
 });
 return {s,O,axis,heading:facing,roll:-dist/T.wheelRadius*facing*heading,joints:J};
 }
 function snapshot(){
 let r=phase==='lowering'?clamp(age/C.lower,0,1):phase==='opening'?raiseStart*(1-clamp(age/C.raise,0,1)):(['idle','warning','departing'].includes(phase)?0:1);
 const dist=progress*T.speed,{front,tail}=trainBounds(),centres=[front-heading*T.carLength/2,front-heading*(T.carLength+T.gap+T.carLength/2)];
 const pulse=['idle','departing'].includes(phase)?-1:Math.floor(warningAge/C.pulse),pulseSide=pulse&1,soundProgress=clamp(progress-soundStart,0,soundDuration),soundActive=motionActive&&progress>=soundStart&&progress<soundStart+soundDuration;
 const cars=centres.map((s,k)=>coach(s,k,dist));
 return{phase,time:sim,phaseTime:age,cycle,gate:dangerr(),entryAllowed:phase==='idle'||phase==='departing',barriers:[r,r],pivot:C.gatePivots.map(p=>[...p]),lamps:C.lampPositions.map(p=>[...p]),fences:C.fences.map(p=>[...p]),lights:[pulse>=0&&pulseSide===0,pulse>=0&&pulseSide===1],pulse,pulsePeriod:C.pulse,warningAge,warningRemaining:phase==='opening'?Math.max(0,C.raise-age):pulse<0?0:null,hold,cancelled,clock:{discardedForegroundSeconds},
  train:{visible:motionActive,centres,cars,z:T.z,yRail:C.railY,heading,speed:motionActive?T.speed:0,roll:heading*dist/T.wheelRadius,front,tail,length:len,progress,duration:totalTrain,soundActive,soundProgress,soundDuration}};
 }
 function dangerr(){return danger()?'closed':'open'}
 return Object.freeze({step,blocksMove,snapshot,get config(){return C}});
}
