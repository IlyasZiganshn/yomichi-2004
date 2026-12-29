// Original small optional act at the physical Moriyama bicycle repair stand.
// Real model moves through a measured 0.19m stroke; no modal/inventory gate.
export const REPAIR=Object.freeze({pos:[-16.034,.76,-60.945],facing:[1,0,0],range:1.37,throw:.19,down:.65,bottom:.18,up:.55,required:3,duration:1.38,soundDuration:.69});
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export function createRepair({onEvent=()=>{}}={}){
 let count=0,active=false,t=0,offset=0,variant=0,cycleValid=true,lastStamp=null,phase='rest';
 function reachable(p,a){
   if(!p||!a||a.placeId!=='cycle-repair'||a.action!=='pump-tyre')return false;
   let dx=a.pos[0]-p.x,dz=a.pos[2]-p.z,d=Math.hypot(dx,dz);
   if(!Number.isFinite(d)||d>Math.min(REPAIR.range,a.range||REPAIR.range))return false;
   // Same actual facing convention as the first-person controller.
   if(d>.35&&(Math.sin(p.yaw)*dx-Math.cos(p.yaw)*dz)/d<.22)return false;
   return true;
 }
 function send(kind,more={}){onEvent({kind,pos:[...REPAIR.pos],count,...more})}
 function requestStroke(p,a,now=null){if(active||count>=REPAIR.required||!reachable(p,a))return false;
  active=true;phase='push';t=0;offset=0;cycleValid=true;lastStamp=Number.isFinite(now)?now:null;send('repair-pump'+variant,{duration:REPAIR.duration,soundDuration:REPAIR.soundDuration});variant=(variant+1)%4;return true
 }
 function step(dt,p,a,playing=true,now=null){
  if(!playing||!active)return snapshot();let elapsed=clamp(Number(dt)||0,0,1);
  if(Number.isFinite(now)){if(lastStamp!=null)elapsed=Math.min(elapsed,Math.max(0,(now-lastStamp)/1000));lastStamp=now;}
  if(!reachable(p,a))cycleValid=false;
  // The hand-driven mechanism must visibly reach its full physical stroke.
  // A slow foreground frame may finish a stage, but cannot skip the entire
  // bottom pose and magically increment count without returning the handle.
  // Normal refresh rates retain a continuous push/dwell/return profile.
  if(phase==='push'){
   t=Math.min(REPAIR.down,t+elapsed);let k=t/REPAIR.down;offset=REPAIR.throw*k*k*(3-2*k);
   if(t>=REPAIR.down-1e-7){offset=REPAIR.throw;phase='bottom';t=0}
  }else if(phase==='bottom'){
   offset=REPAIR.throw;t+=elapsed;if(t>=REPAIR.bottom-1e-7){phase='return';t=0}
  }else if(phase==='return'){
   t=Math.min(REPAIR.up,t+elapsed);let k=1-t/REPAIR.up;offset=REPAIR.throw*k*k*(3-2*k);
   if(t>=REPAIR.up-1e-7){offset=0;active=false;phase='rest';if(cycleValid){++count;send(count===REPAIR.required?'repair-complete':'repair-stroke-complete',{done:count===REPAIR.required})}else send('repair-return');}
  }
  return snapshot();
 }
 function snapshot(){return{active,phase,count,total:REPAIR.required,offsetY:offset?-offset:0,complete:count>=REPAIR.required,label:count>=REPAIR.required?'Насос на месте':active?'Насос движется…':('Подкачать велосипед · '+count+'/'+REPAIR.required)}}
 return {requestStroke,step,snapshot,reachable}
}
