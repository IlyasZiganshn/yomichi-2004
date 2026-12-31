// Yomichi 2004, authored sound scene. All emitters use local, credited field
// recordings; the scheduler never needs a network/audio provider during a walk.
const FIELD_INSECT="night-insects";
const NAMES=[FIELD_INSECT,'leaf','ac','fridge','rail','rain','washer','drink',...Object.entries({asphalt:6,tile:6,wood:5,gravel:6,paper:3,door:2}).flatMap(([k,n])=>Array.from({length:n},(_,i)=>k+i))];
// Crossing derivatives are local CC-BY recordings; see TRAIN-CREDITS.txt.
NAMES.push('crossing-pass',...Array.from({length:6},(_,i)=>'crossing-pulse'+i));
let crossingEnabled=false,lastCrossingKey='',rolling=null,crossingLast=null,lastPassCycle=-1;
const pulsePlan=new Map();let pulseCycle=-1,pulseAnchor=NaN,nextPulse=0;
NAMES.push('repair-pump0','repair-pump1','repair-pump2','repair-pump3');
let rootURL=new URL('./assets/',import.meta.url);
let bytes=new Map(),buffers=new Map(),errors=new Map(),loops=new Map(),timers=new Set(),ctx,master,exterior,extTone,world,steps,roomFX,roomSend,meter,cacheTask,decodeTask;
let enabled=true,stepDist=0,foot=1,walkTime=0,nextRail=17,room='',rain=0,period=0,lastUpdate=null,lastCtl=-1,doorAt=-2,lastEvents=[],seen={},prevVariant={};
let loc={x:-.28,y:1.605,z:14.15,yaw:.035};
let src={trees:[[-3.23,4.0,4.33],[-2.83,4.5,-4.2]],ac:[5.967,2.354,11.786],washer:[5.8,.76,-7.62],vending:[3.87,.52,-3.46],rail:[13,1,-48],rain:[1,6,-4]};
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v)),finite=(x,d=0)=>Number.isFinite(x)?x:d;
function trace(k){seen[k]=(seen[k]||0)+1;lastEvents.push(k);if(lastEvents.length>16)lastEvents.shift()}
function position(p){if(Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))return p;if(p&&[p.x,p.y,p.z].every(Number.isFinite))return[p.x,p.y,p.z];return null}
function base({assetsRoot}={}){if(assetsRoot)rootURL=new URL('assets/',new URL(String(assetsRoot).replace(/\/?$/,'/'),document.baseURI))}
export function setAudioSources(replacement={}){for(const [k,v] of Object.entries(replacement)){if(!(k in src))continue;if(k==='trees'){let list=Array.isArray(v)?v.map(position).filter(Boolean):[];if(list.length)src.trees=list;}else src[k]=position(v)}if(ctx)syncLoops(true)}
async function pool(items,n,work){let cursor=0;await Promise.all(Array.from({length:n},async()=>{while(cursor<items.length){let k=items[cursor++];try{await work(k)}catch(e){errors.set(k,String(e.message||e))}}}))}
export function preloadAudio(options={}){base(options);return cacheTask??=pool(NAMES,4,async k=>{let r=await fetch(new URL(k+'.mp3',rootURL));if(!r.ok)throw Error('HTTP '+r.status);bytes.set(k,await r.arrayBuffer())})}
function gain(v,output){let n=ctx.createGain();n.gain.value=v;if(output)n.connect(output);return n}
function parm(p,v,time=.06){if(p)p.setTargetAtTime(v,ctx.currentTime,time)}
function listen(){let L=ctx.listener,fx=Math.sin(loc.yaw),fz=-Math.cos(loc.yaw);
 if(L.positionX){const t=ctx.currentTime;
 for(const [p,v] of [[L.positionX,loc.x],[L.positionY,loc.y],[L.positionZ,loc.z],[L.forwardX,fx],[L.forwardY,0],[L.forwardZ,fz],[L.upX,0],[L.upY,1],[L.upZ,0]]){p.cancelScheduledValues(t);p.setTargetAtTime(v,t,.015)}}
 else{L.setPosition(loc.x,loc.y,loc.z);L.setOrientation(fx,0,fz,0,1,0)}}
function at(n,p){if(n.positionX){[n.positionX.value,n.positionY.value,n.positionZ.value]=p;}else n.setPosition(...p)}
function panner(p,r){let n=ctx.createPanner();n.panningModel='equalpower';n.distanceModel='inverse';n.refDistance=r;n.rolloffFactor=.9;n.maxDistance=150;at(n,p);return n}
function graphs(){master=gain(0);meter=ctx.createAnalyser();meter.fftSize=512;master.connect(meter);meter.connect(ctx.destination);
 world=gain(.92,master);steps=gain(.90,master);extTone=ctx.createBiquadFilter();extTone.type='lowpass';extTone.Q.value=.65;extTone.frequency.value=18000;extTone.connect(world);exterior=gain(1,extTone);
 // Early arrivals at ~4, 7 and 10 metres in the shop; not an arbitrary long hall.
 roomFX=gain(0,master);roomSend=gain(1);let damp=ctx.createBiquadFilter();damp.type='lowpass';damp.frequency.value=3300;roomSend.connect(damp);
 [[.012,.21,-.48],[.020,.145,.60],[.029,.085,-.23],[.043,.042,.42]].forEach(([time,lvl,pan])=>{let d=ctx.createDelay(.1),p=ctx.createStereoPanner();p.pan.value=pan;d.delayTime.value=time;damp.connect(d);d.connect(p);p.connect(gain(lvl,roomFX))});steps.connect(roomSend);world.connect(roomSend);listen()}
function removeLoop(id){let o=loops.get(id);if(!o)return;let t=ctx.currentTime;o.g.gain.cancelScheduledValues(t);o.g.gain.setTargetAtTime(0,t,.06);o.s.stop(t+.24);loops.delete(id)}
function loop(id,k,p,ref,amp,bus,offset=0){let old=loops.get(id);if(!p){removeLoop(id);return}if(old){at(old.p,p);if(Math.abs(old.amp-amp)>.003){parm(old.g.gain,amp,.20);old.amp=amp}return}
 let b=buffers.get(k);if(!b)return;let s=ctx.createBufferSource(),g=gain(0),P=panner(p,ref);s.buffer=b;s.loop=true;s.connect(g);g.connect(P);P.connect(bus);s.onended=()=>{s.disconnect();g.disconnect();P.disconnect()};s.start(0,(offset+walkTime)%b.duration);parm(g.gain,amp,.25);loops.set(id,{s,g,p:P,amp})}
function syncLoops(force=false){if(!ctx||!exterior)return;const trees=src.trees,a=trees[0],b=trees[Math.min(1,trees.length-1)];let g=0.35*(1-rain*.8);
 loop('cicada',FIELD_INSECT,a,6,.45*g,exterior,.4);loop('leaves','leaf',b,6,.31,exterior,4.2);
 loop('ac','ac',src.ac,1.1,.40,exterior,2.7);removeLoop('washer'); // laundry closes before this physical night profile
 loop('vending','fridge',src.vending,1.25,.40,exterior,1.85);
 // Different tree groups in the original rail/residential district and new arcade.
 // Phases and near-field gains differ, not doubled mono ambience at the listener.
 const extra=[
  ['north-canopy','leaf',[-6.95,3.6,-58.72],4.5,.24,1.8],
  ['north-cicada',FIELD_INSECT,[2.86,3.7,-65.32],5.8,.36*g,9.3],
  ['south-garden',FIELD_INSECT,[16.55,4.2,31.18],5.5,.35*g,6.2],
  ['arcade-edge','leaf',[29.8,3.2,10.9],6.4,.24,12.2],
  ['eastern-cicada',FIELD_INSECT,[56.95,4.2,35.9],6.8,.32*g,18.6],
  ['eastern-leaf','leaf',[42.2,4.5,10.2],6.2,.22,8.9],
  ['kitahashi-vending','fridge',[43.12,.72,21.83],1.15,.37,7.9],
  ['shop-unit','ac',[35.2,2.5,27.85],1.3,.24,10.4]
 ];
 for(const [id,key,pos,ref,amp,offset] of extra){const dis=Math.hypot(loc.x-pos[0],loc.z-pos[2]),fade=clamp((42-dis)/10,0,1);if(fade>.001)loop(id,key,pos,ref,amp*fade,exterior,offset);else removeLoop(id)}

 if(rain>.005)loop('rain','rain',src.rain,7,.52*rain,exterior,1.5);else removeLoop('rain');
}
async function prepare(options){await preloadAudio(options);await pool(NAMES,3,async k=>{const data=bytes.get(k);if(!data)return;let b=await ctx.decodeAudioData(data.slice(0));if(b.duration<=.03)throw Error('Empty recording');buffers.set(k,b);bytes.delete(k);syncLoops()});return statusAudio()}
export async function initAudio(options={}){base(options);if(options.sources)setAudioSources(options.sources);if(!ctx){const AC=window.AudioContext||window.webkitAudioContext;if(!AC)throw Error('Web Audio unavailable');ctx=new AC({latencyHint:'interactive'});graphs()}
 // resume must be invoked in the trusted gesture, before awaiting any fetches.
 if(ctx.state!=='running')await ctx.resume();if(options.crossing)crossingEnabled=true;if(!decodeTask)decodeTask=prepare(options);setAudioEnabled(enabled);return statusAudio()}
function pick(k,n){let p=prevVariant[k];let i=p==null?Math.floor(Math.random()*n):(p+1+Math.floor(Math.random()*(n-1)))%n;prevVariant[k]=i;return k+i}
function one(k,pos,amp,bus=world,rate=1,ref=1.3){
 if(!enabled||ctx?.state!=='running'||!bus)return false;let b=buffers.get(k);if(!b||!position(pos))return false;
 let s=ctx.createBufferSource(),g=gain(amp),p=panner(pos,ref);s.buffer=b;s.playbackRate.value=rate;s.connect(g);g.connect(p);p.connect(bus);s.onended=()=>{s.disconnect();g.disconnect();p.disconnect()};s.start();trace(k);return true}
function rail(){if(crossingEnabled)return false;if(!buffers.has('rail')||!src.rail)return false;return one('rail',src.rail,.75,exterior,1,14)}
export function triggerAudio(kind,p){if(!ctx||!enabled)return false;const pos=position(p)||[loc.x,loc.y-.5,loc.z];
 if(kind==='door-open'||kind==='door-close'){if(walkTime-doorAt<.35)return false;doorAt=walkTime;return one(kind==='door-open'?'door0':'door1',pos,.84)}
 if(/^repair-pump[0-3]$/.test(kind))return one(kind,pos,.84,world,1,1.4);
 if(kind==='vend'||kind==='vending-dispense')return one('drink',pos,.88);
 if(['photo-turn','ramen-menu','laundry-note','paper','photo','receipt'].includes(kind))return one(pick('paper',3),pos,.7);
 if(kind==='rail')return rail();
 return false // No synthetic UI click over unrelated world actions.
}
let pauseTimer,atmosphereVolume=1;
export function setAtmosphereVolume(value){atmosphereVolume=clamp(finite(Number(value),1),0,1);if(ctx&&master&&enabled)parm(master.gain,atmosphereVolume,.055);return atmosphereVolume;}
export function setAudioEnabled(value){enabled=!!value;clearTimeout(pauseTimer);if(!ctx)return;
 if(enabled){if(ctx.state==='suspended')ctx.resume().catch(()=>{});parm(master.gain,atmosphereVolume,.055)}
 else{cancelPulses();parm(master.gain,0,.018);pauseTimer=setTimeout(()=>{if(!enabled&&ctx?.state==='running')ctx.suspend().catch(()=>{})},125);stepDist=0;lastUpdate=null}
}
export function updateAudio(state={}){if(state.crossing){crossingEnabled=true;}
 if(!ctx||!enabled||ctx.state!=='running')return;
 let dt=clamp(finite(state.dt),0,.17),speed=clamp(finite(state.speed),0,9);
 let next={x:finite(state.x,loc.x),y:finite(state.y,loc.y),z:finite(state.z,loc.z),yaw:finite(state.yaw,loc.yaw)};
 let walked=lastUpdate?Math.hypot(next.x-loc.x,next.z-loc.z):0;loc=next;lastUpdate=true;walkTime+=dt;
 const newRoom=state.inside||'',weather=clamp(finite(state.rain),0,1),periodNow=Math.floor(walkTime*12);if(periodNow!==period||newRoom!==room||Math.abs(weather-rain)>.01||lastCtl<0){
  listen();period=periodNow;let depth=!newRoom?0:clamp((Math.abs(loc.x)-(newRoom==='ramen'?3.7:newRoom==='laundry'?3.45:3.9))/3,0,1);let d=newRoom==='merchant'?clamp(.28+(20.0-loc.z)*.18,.28,.88):newRoom?.25+.75*depth:0;
  if(Math.abs(d-lastCtl)>.02){parm(exterior.gain,1-.52*d,.20);parm(extTone.frequency,18000*(1-d)+2700*d,.20);parm(roomFX.gain,d*(newRoom==='laundry'?.73:.46),.17);lastCtl=d}
  room=newRoom;rain=weather;syncLoops()
 }
 if(walked>1.7||dt===0){stepDist=0}else if(speed>.13&&walked>0){stepDist+=walked;let stride=clamp(.46+speed*.175,.48,1.12);if(stepDist>=stride){stepDist%=stride;foot=-foot;
  // Exact current authored floors: lacquered ceramic/terrazzo in the shops,
  // cement in Kikuya, street tarmac outdoors. Wood/gravel via explicit contact.
  let mat=(room==='photo'||room==='laundry')?'tile':room==='ramen'?'asphalt':state.ground;
  let key=mat==='wood'?'wood':mat==='tile'?'tile':['dirt','earth','soil','gravel','grass'].includes(mat)?'gravel':'asphalt';
  let angle=loc.yaw, lateral=.145*foot,p=[loc.x+lateral*Math.cos(angle),.12,loc.z+lateral*Math.sin(angle)];
  one(pick(key,key==='wood'?5:6),p,clamp(.32+speed*.13,.33,.88),steps,.97+Math.random()*.065,1.45)
 }}else stepDist=Math.min(stepDist,.28);
 if(state.crossing)updateCrossingAudio(state.crossing);
 if(!crossingEnabled&&walkTime>=nextRail){nextRail=walkTime+(rail()?74+Math.random()*47:7)}
}
export function statusAudio(){let peak=0;if(meter){let a=new Float32Array(meter.fftSize);meter.getFloatTimeDomainData(a);peak=a.reduce((m,x)=>Math.max(m,Math.abs(x)),0)}return{atmosphereVolume,crossing:crossingEnabled&&crossingLast?{phase:crossingLast.phase,pulse:crossingLast.pulse,train:!!rolling,queuedSignals:pulsePlan.size,trainOffset:rolling?rolling.lastOffset:null,sourceX:rolling?rolling.x:null}:null,state:ctx?.state||'idle',enabled,ready:buffers.size,expected:NAMES.length,errors:Object.fromEntries(errors),active:[...loops.keys()],events:{...seen},recent:[...lastEvents],player:{...loc},room,exteriorGain:exterior?.gain.value??1,peak,walkSeconds:walkTime}}

// One recorded (not musical) signal pulse per visible alternating lamp phase.
// One separately derived real rolling train pass. Source position is a continuous
// 3D point on the nearest car body. Source timing follows the simulation rather
// than starting a free-running second railway audio event.
export function enableCrossingAudio(value=true){
  crossingEnabled=!!value;if(!value){finishRolling();cancelPulses();lastCrossingKey='';crossingLast=null}
}
function finishRolling(){
  if(!rolling)return;let q=rolling,t=ctx.currentTime;rolling=null;
  try{q.g.gain.cancelScheduledValues(t);q.g.gain.setTargetAtTime(0,t,.035);q.s.stop(t+.15)}catch{}
}
function startRolling(train,p,offset){
  const b=buffers.get('crossing-pass');if(!b)return;
  let t=ctx.currentTime,s=ctx.createBufferSource(),g=gain(0),P=panner(p,11);
  s.buffer=b;let rate=Math.max(.55,Math.min(1.45,b.duration/train.duration));s.playbackRate.value=rate;
  let tone=ctx.createBiquadFilter();tone.type='lowpass';tone.Q.value=.68;tone.frequency.value=18000;
  s.connect(g);g.connect(P);P.connect(tone);tone.connect(exterior);
  let start=clamp(offset*rate,0,b.duration-.025);s.start(0,start);parm(g.gain,.84,.15);
  let obj={s,g,p:P,time:t,sim:offset,lastOffset:offset,actualOffset:start,rate,duration:b.duration,baseRate:rate,x:p[0],tone};
  rolling=obj;s.onended=()=>{s.disconnect();g.disconnect();P.disconnect();tone.disconnect();if(rolling===obj)rolling=null};
  if(lastPassCycle!==crossingLast?.cycle){lastPassCycle=crossingLast?.cycle;trace('crossing-pass')}else trace('crossing-resync')
}
// AudioContext schedules upcoming *real* bell pulses independently of frame
// stalls. Never play an expired train warning several times in a catch-up burst.
// There is at most ~1.8 seconds of lookahead; on pause, phase end, or loss of
// audible proximity the queued nodes are explicitly cancelled.
function cancelPulses(){
 if(ctx){let now=ctx.currentTime;for(let q of pulsePlan.values()){
  q.cancelled=true;try{q.g.gain.cancelScheduledValues(now);q.g.gain.setTargetAtTime(0,now,.008);q.s.stop(now+.03)}catch{}
 }}
 pulsePlan.clear();pulseCycle=-1;pulseAnchor=NaN;nextPulse=0;
}
function scheduleSignal(s){
 if(s.pulse<0){if(pulsePlan.size||pulseCycle>=0)cancelPulses();return}
 let p=s.lamps?.[0]||[-3.5,2.21,-27.741],q=s.lamps?.[1],dist=a=>Math.hypot(a[0]-loc.x,a[2]-loc.z);
 if(q&&dist(q)<dist(p))p=q;
 if(dist(p)>64){if(pulsePlan.size||pulseCycle>=0)cancelPulses();return}
 const now=ctx.currentTime,period=s.pulsePeriod||.45,estimate=now-s.warningAge;
 if(pulseCycle!==s.cycle||!Number.isFinite(pulseAnchor)||Math.abs(estimate-pulseAnchor)>.23){
    cancelPulses();pulseCycle=s.cycle;pulseAnchor=estimate;
    nextPulse=Math.max(0,Math.ceil((now-pulseAnchor-.03)/period));
 }
 const stopAt=s.warningRemaining==null?Infinity:now+s.warningRemaining;
 // If the crossing is opening, cancel any planned nodes after the final light.
 for(let [idx,obj] of pulsePlan){if(obj.when>=stopAt){obj.cancelled=true;try{obj.s.stop(now+.025)}catch{}pulsePlan.delete(idx)}}
 nextPulse=Math.max(nextPulse,Math.max(0,Math.ceil((now-pulseAnchor-.03)/period)));
 const horizon=Math.min(now+1.8,stopAt-.004);
 while(pulseAnchor+nextPulse*period<=horizon){
  let idx=nextPulse++,planned=pulseAnchor+idx*period,k='crossing-pulse'+(idx%6);
  if(planned<now-.035||pulsePlan.has(idx)||!buffers.has(k))continue;
  let b=buffers.get(k),src=ctx.createBufferSource(),g=gain(.68),P=panner(p,2.6),when=Math.max(now+.004,planned);
  src.buffer=b;src.connect(g);g.connect(P);P.connect(exterior);
  let obj={s:src,g,P,when,cancelled:false};pulsePlan.set(idx,obj);
  src.onended=()=>{src.disconnect();g.disconnect();P.disconnect();if(pulsePlan.get(idx)===obj)pulsePlan.delete(idx);if(!obj.cancelled&&ctx.currentTime>=when+.022)trace(k)};
  src.start(when);
 }
}
export function updateCrossingAudio(s){
 if(!crossingEnabled||!s||!ctx||!enabled||ctx.state!=='running')return;
 crossingLast=s;scheduleSignal(s);
  const t=s.train;if(!t?.visible||!t.soundActive){finishRolling();return}
  // Use the same nine metre rigid coach chords as the visual transforms,
  // rather than clamping X on a straight line while the railway bends.
  let near=null;
  for(let c of t.cars||[]){
   let dx=loc.x-c.O[0],dz=loc.z-c.O[2],along=clamp(dx*c.axis[0]+dz*c.axis[1],-8.55,8.55);
   let X=c.O[0]+along*c.axis[0],Z=c.O[2]+along*c.axis[1],ds=(loc.x-X)**2+(loc.z-Z)**2;
   if(!near||ds<near.ds)near={x:X,z:Z,ds,s:c.s+along*c.heading};
  }
  let p=near?[near.x,t.yRail+1,near.z]:[loc.x,t.yRail+1,t.z],x=p[0];
  let audioTrain={duration:t.soundDuration,progress:t.soundProgress};
  if(!rolling)startRolling(audioTrain,p,t.soundProgress);
  if(rolling){
    let r=rolling,now=ctx.currentTime,elapsed=Math.max(0,now-r.time),ds=t.soundProgress-r.sim;
    // Smooth minor clock differences. With normally loaded hardware this runs at
    // 1.0; under very slow software rendering don't let a complete train sound
    // play and finish while only the nose is visible. This is explicit time
    // alignment, not a claimed hardware performance fix.
    r.actualOffset+=elapsed*r.rate;
    let targetOffset=t.soundProgress*r.baseRate,error=targetOffset-r.actualOffset;
    if(elapsed>.035){
      let v=clamp((ds/elapsed)*r.baseRate+error*.25,.09,1.2);
      r.s.playbackRate.setTargetAtTime(v,now,.09);r.rate=v
    }
    r.time=now;r.sim=t.soundProgress;r.lastOffset=t.soundProgress;r.x=x;at(r.p,p);
    // Approximate occlusion only for the physically covered approach. The
    // separate moving source becomes clear gradually at the portal boundary.
    let covered=near?clamp((Math.abs(near.s)-(near.s<0?54:50))/18,0,1):0;
    parm(r.tone.frequency,18000*(1-covered)+1150*covered,.12);parm(r.g.gain,.84*(1-.52*covered),.15);
    // A source ending well ahead of the simulation after a long main-thread
    // stall is reopened once, near the correct position, with a gentle fade.
    // Keep the normal steady-clock path as a single source across the pass.
    if(r.actualOffset>r.duration+.15&&t.soundProgress<t.soundDuration-.55){finishRolling();startRolling(audioTrain,p,t.soundProgress)}
  }
}
