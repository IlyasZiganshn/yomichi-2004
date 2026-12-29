// Yomichi 2004, authored sound scene. All emitters use local, credited field
// recordings; the scheduler never needs a network/audio provider during a walk.
const NAMES=['cicada','leaf','ac','fridge','rail','rain','washer','drink',...Object.entries({asphalt:6,tile:6,wood:5,gravel:6,paper:3,door:2}).flatMap(([k,n])=>Array.from({length:n},(_,i)=>k+i))];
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
function syncLoops(force=false){if(!ctx||!exterior)return;const trees=src.trees,a=trees[0],b=trees[Math.min(1,trees.length-1)];let g=.93*(1-rain*.8);
 loop('cicada','cicada',a,6,.45*g,exterior,.4);loop('leaves','leaf',b,6,.31,exterior,4.2);
 loop('ac','ac',src.ac,1.1,.40,exterior,2.7);loop('washer','washer',src.washer,1.6,room==='laundry'?.35:.135,world);
 loop('vending','fridge',src.vending,1.25,.40,exterior,1.85);
 if(rain>.005)loop('rain','rain',src.rain,7,.52*rain,exterior,1.5);else removeLoop('rain');
}
async function prepare(options){await preloadAudio(options);await pool(NAMES,3,async k=>{const data=bytes.get(k);if(!data)return;let b=await ctx.decodeAudioData(data.slice(0));if(b.duration<=.03)throw Error('Empty recording');buffers.set(k,b);bytes.delete(k);syncLoops()});return statusAudio()}
export async function initAudio(options={}){base(options);if(options.sources)setAudioSources(options.sources);if(!ctx){const AC=window.AudioContext||window.webkitAudioContext;if(!AC)throw Error('Web Audio unavailable');ctx=new AC({latencyHint:'interactive'});graphs()}
 // resume must be invoked in the trusted gesture, before awaiting any fetches.
 if(ctx.state!=='running')await ctx.resume();if(!decodeTask)decodeTask=prepare(options);setAudioEnabled(enabled);return statusAudio()}
function pick(k,n){let p=prevVariant[k];let i=p==null?Math.floor(Math.random()*n):(p+1+Math.floor(Math.random()*(n-1)))%n;prevVariant[k]=i;return k+i}
function one(k,pos,amp,bus=world,rate=1,ref=1.3){
 if(!enabled||ctx?.state!=='running'||!bus)return false;let b=buffers.get(k);if(!b||!position(pos))return false;
 let s=ctx.createBufferSource(),g=gain(amp),p=panner(pos,ref);s.buffer=b;s.playbackRate.value=rate;s.connect(g);g.connect(p);p.connect(bus);s.onended=()=>{s.disconnect();g.disconnect();p.disconnect()};s.start();trace(k);return true}
function rail(){if(!buffers.has('rail')||!src.rail)return false;return one('rail',src.rail,.75,exterior,1,14)}
export function triggerAudio(kind,p){if(!ctx||!enabled)return false;const pos=position(p)||[loc.x,loc.y-.5,loc.z];
 if(kind==='door-open'||kind==='door-close'){if(walkTime-doorAt<.35)return false;doorAt=walkTime;return one(kind==='door-open'?'door0':'door1',pos,.84)}
 if(kind==='vend'||kind==='vending-dispense')return one('drink',pos,.88);
 if(['photo-turn','ramen-menu','laundry-note','paper','photo','receipt'].includes(kind))return one(pick('paper',3),pos,.7);
 if(kind==='rail')return rail();
 return false // No synthetic UI click over unrelated world actions.
}
let pauseTimer;
export function setAudioEnabled(value){enabled=!!value;clearTimeout(pauseTimer);if(!ctx)return;
 if(enabled){if(ctx.state==='suspended')ctx.resume().catch(()=>{});parm(master.gain,1,.055)}
 else{parm(master.gain,0,.018);pauseTimer=setTimeout(()=>{if(!enabled&&ctx?.state==='running')ctx.suspend().catch(()=>{})},125);stepDist=0;lastUpdate=null}
}
export function updateAudio(state={}){if(!ctx||!enabled||ctx.state!=='running')return;
 let dt=clamp(finite(state.dt),0,.17),speed=clamp(finite(state.speed),0,9);
 let next={x:finite(state.x,loc.x),y:finite(state.y,loc.y),z:finite(state.z,loc.z),yaw:finite(state.yaw,loc.yaw)};
 let walked=lastUpdate?Math.hypot(next.x-loc.x,next.z-loc.z):0;loc=next;lastUpdate=true;walkTime+=dt;
 const newRoom=state.inside||'',weather=clamp(finite(state.rain),0,1),periodNow=Math.floor(walkTime*12);if(periodNow!==period||newRoom!==room||Math.abs(weather-rain)>.01||lastCtl<0){
  listen();period=periodNow;let depth=!newRoom?0:clamp((Math.abs(loc.x)-(newRoom==='ramen'?3.7:newRoom==='laundry'?3.45:3.9))/3,0,1);let d=newRoom?.25+.75*depth:0;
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
 if(walkTime>=nextRail){nextRail=walkTime+(rail()?74+Math.random()*47:7)}
}
export function statusAudio(){let peak=0;if(meter){let a=new Float32Array(meter.fftSize);meter.getFloatTimeDomainData(a);peak=a.reduce((m,x)=>Math.max(m,Math.abs(x)),0)}return{state:ctx?.state||'idle',enabled,ready:buffers.size,expected:NAMES.length,errors:Object.fromEntries(errors),active:[...loops.keys()],events:{...seen},recent:[...lastEvents],player:{...loc},room,exteriorGain:exterior?.gain.value??1,peak,walkSeconds:walkTime}}
