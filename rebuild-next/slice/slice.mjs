import {openSlice} from './renderer.mjs';
import {makeLegacyColliderIndex} from '../collision-cell.mjs';
const canvas=document.querySelector('#world'),cover=document.querySelector('#cover'),start=document.querySelector('#start'),status=document.querySelector('#status'),hud=document.querySelector('#hud');
const c={x:-.28,y:1.605,z:14.15,yaw:.035,pitch:.051};let renderer=null,index=null,playing=false,previous=0,walking=0,frames=0,request=0,dirty=false;const keys=new Set(),qa=new URLSearchParams(location.search).get('qa')==='1';
const resize=()=>{const q=new URLSearchParams(location.search);const w=Math.min(innerWidth,Number(q.get('width'))||1280),h=Math.round(w*innerHeight/innerWidth);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;dirty=true;}};
resize();addEventListener('resize',()=>{resize();if(renderer&&!playing)renderer.draw(c)});
const blocked=(x,z)=>!renderer||x<renderer.catalog.walkBoundsXZ[0]||z<renderer.catalog.walkBoundsXZ[1]||x>renderer.catalog.walkBoundsXZ[2]||z>renderer.catalog.walkBoundsXZ[3]||index.blocked(x,z)||(x<-12&&(!renderer.westPath||!renderer.westPath.supported(x,z)));
function step(dt){
 const f=(keys.has('KeyW')?1:0)-(keys.has('KeyS')?1:0),s=(keys.has('KeyD')?1:0)-(keys.has('KeyA')?1:0);
 c.yaw+=((keys.has('ArrowRight')?1:0)-(keys.has('ArrowLeft')?1:0))*dt*1.5;c.pitch=Math.max(-1.2,Math.min(1.2,c.pitch+((keys.has('ArrowUp')?1:0)-(keys.has('ArrowDown')?1:0))*dt));
 let dx=(f*Math.sin(c.yaw)+s*Math.cos(c.yaw)),dz=(-f*Math.cos(c.yaw)+s*Math.sin(c.yaw)),len=Math.hypot(dx,dz);
 if(len){let v=(keys.has('ShiftLeft')?3.3:1.8)*dt/len;dx*=v;dz*=v;const x=c.x,z=c.z;const steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.08));for(let i=0;i<steps;i++){if(!blocked(c.x+dx/steps,c.z))c.x+=dx/steps;if(!blocked(c.x,c.z+dz/steps))c.z+=dz/steps;}walking+=Math.hypot(c.x-x,c.z-z);if(renderer.westPath){const h=renderer.westPath.height(c.x,c.z);c.y=1.605+(h??0);}}
}
function frame(t){
 if(!playing)return;
 // This baseline is not a frame-rate benchmark. Clamp motion time so a
 // software-raster stall cannot tunnel through source boxes.
 let dt=previous?Math.min(.12,(t-previous)/1000):0;previous=t;
 try{step(dt);renderer.draw(c);frames++;request=requestAnimationFrame(frame)}catch(e){pause();status.textContent='Ошибка отрисовки: '+e.message;console.error(e)}
}
function pause(){playing=false;keys.clear();cancelAnimationFrame(request);cover.hidden=false;hud.hidden=true;start.textContent='Продолжить прогулку';if(document.pointerLockElement===canvas)document.exitPointerLock()}
start.onclick=()=>{if(!renderer||playing)return;playing=true;previous=0;cover.hidden=true;hud.hidden=false;keys.clear();canvas.focus();if(!qa)try{canvas.requestPointerLock()?.catch(()=>{});}catch{}request=requestAnimationFrame(frame)};
addEventListener('keydown',e=>{if(e.code==='Escape'&&playing){pause();return}if(playing){keys.add(e.code);if(/^(Key[WASD]|Arrow|Space)/.test(e.code))e.preventDefault()}});
addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>{keys.clear()});
canvas.addEventListener('click',()=>{if(playing&&!qa&&!document.pointerLockElement)canvas.requestPointerLock()?.catch(()=>{})});
document.addEventListener('mousemove',e=>{if(playing&&document.pointerLockElement===canvas){c.yaw+=e.movementX*.0022;c.pitch=Math.max(-1.2,Math.min(1.2,c.pitch-e.movementY*.0022))}});
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();pause();start.disabled=true;status.textContent='Потерян графический контекст'});
// Ordinary inputs, state observability only; no teleport or synthetic frames.
if(qa)window.AkiSliceQA={inspection:(index=0)=>{if(!renderer||playing)throw Error('Pause actual walk before fixed art inspection');const views=[{x:3.25,y:1.605,z:-6.88,yaw:Math.PI/2,pitch:-.10},{x:1.85,y:1.605,z:-8.62,yaw:Math.PI/2,pitch:.02},{x:4.18,y:1.605,z:-6.76,yaw:Math.PI/2,pitch:.28},{x:-.28,y:1.605,z:14.15,yaw:.035,pitch:.051},{x:.4,y:1.605,z:-5.8,yaw:.03,pitch:.02},{x:0,y:1.605,z:-19,yaw:-.3,pitch:.07},{x:0,y:1.605,z:-32,yaw:2.95,pitch:.02},
{x:0,y:1.605,z:7.3,yaw:Math.PI/2,pitch:.27},
{x:0,y:1.605,z:7.3,yaw:-Math.PI/2,pitch:.16},
{x:0,y:1.605,z:-2.42,yaw:-Math.PI/2,pitch:.16},
{x:0,y:1.605,z:-8.245,yaw:-Math.PI/2,pitch:.20},
{x:0,y:1.605,z:-15.47,yaw:-Math.PI/2,pitch:.19},
{x:0,y:1.605,z:-21.26,yaw:-Math.PI/2,pitch:.17},
{x:0,y:1.605,z:-13.88,yaw:Math.PI/2,pitch:.18},
{x:0,y:1.605,z:-20.955,yaw:Math.PI/2,pitch:.15},
{x:0,y:1.605,z:-.355,yaw:Math.PI/2,pitch:.15},{x:.45,y:1.605,z:-12.5,yaw:-1.95,pitch:.48},{x:.45,y:1.605,z:-18.4,yaw:-1.15,pitch:.45},
{x:.65,y:1.605,z:-16.15,yaw:-1.48,pitch:.01},{x:.30,y:1.605,z:-14.2,yaw:-1.83,pitch:.02},
{x:1.2,y:1.605,z:-20.4,yaw:1.63,pitch:.01},{x:1.0,y:1.605,z:-22.1,yaw:1.32,pitch:.01},
{x:0,y:7.3,z:-15.47,yaw:-Math.PI/2,pitch:-.19},{x:.8,y:1.605,z:-35,yaw:0,pitch:.02},{x:0,y:1.605,z:14,yaw:Math.PI,pitch:.05},{x:0,y:1.605,z:-29.4,yaw:.7,pitch:.02},{x:-28,y:1.605,z:-20.6,yaw:-Math.PI/2,pitch:.03},{x:-46,y:1.69,z:-17.5,yaw:-Math.PI/2,pitch:.03},{x:-64,y:1.9,z:-17.35,yaw:-Math.PI/2,pitch:.04},{x:-54,y:10,z:-18.8,yaw:Math.PI/2,pitch:-.4},
{x:-32.86251,y:1.61550,z:-20.42845,yaw:0,pitch:.13},{x:-50.61277,y:1.72519,z:-18.42255,yaw:0,pitch:.13},{x:-58.58020,y:1.83244,z:-18.38013,yaw:0,pitch:.13},{x:-37.34688,y:1.54819,z:-18.57852,yaw:Math.PI,pitch:.13},{x:-49.92748,y:1.71577,z:-18.28550,yaw:Math.PI,pitch:.13},{x:-60.99044,y:1.86428,z:-17.96377,yaw:Math.PI,pitch:.13},
{x:-75.00000000,y:2.06322282,z:-12.50000000,yaw:-2.646040980,pitch:.045},{x:-76.77265269,y:2.18686563,z:-7.72355842,yaw:2.882166435,pitch:.045},{x:-71.46257913,y:2.16348908,z:-3.84641052,yaw:1.501621366,pitch:.045},{x:-59.33544462,y:1.93924999,z:-4.03344702,yaw:1.624590530,pitch:.045},{x:-48.91499513,y:1.74902309,z:-4.30111805,yaw:1.488628804,pitch:.045},{x:-43.70000000,y:1.63568045,z:-11.73236068,yaw:0.000000000,pitch:.045},{x:-43.70000000,y:1.63298154,z:-17.30000000,yaw:0.000000000,pitch:.045},{x:-69.1,y:2.11404796,z:-4.25,yaw:0,pitch:-.10},{x:-69.1,y:2.07513037,z:-5.81740741,yaw:0,pitch:-.13},{x:-69.1,y:2.02367130,z:-7.38481481,yaw:0,pitch:-.13},{x:-69.1,y:2.00214689,z:-8.56037037,yaw:0,pitch:-.20},{x:-69.1,y:1.98420988,z:-9.54,yaw:.18,pitch:-.25},{x:-69.1,y:5.6,z:-4.25,yaw:0,pitch:-.65}];const view=views[index];if(!view)throw Error('Invalid fixed inspection');if(blocked(view.x,view.z))throw Error('Inspection camera is blocked');renderer.draw(view);return {view,stats:renderer.stats(),player:{...c}}},state:()=>({...c,playing,walking,frames,ready:!!renderer,stats:renderer?.stats()}),blocked,shadow:m=>{if(!renderer)throw Error("Not ready");renderer.setShadowMode(m);renderer.draw(c);return renderer.stats();},hdrProbe:()=>renderer.hdrProbe(),neighborhoodComparison:m=>{if(!renderer)throw Error('Not ready');renderer.setNeighborhoodComparison(m);renderer.draw(c);return renderer.stats();},hdr:m=>{if(!renderer)throw Error('Not ready');renderer.setHDR(m);renderer.draw(c);return renderer.stats();},candidate:m=>{if(!renderer)throw Error('Not ready');renderer.setCandidate(m);renderer.draw(c);return renderer.stats();},pilot:v=>{if(!renderer)throw Error('Not ready');renderer.setPilot(!!v);renderer.draw(c);return renderer.stats();}};
try{
 renderer=await openSlice(canvas,s=>status.textContent=s);index=makeLegacyColliderIndex(renderer.world.solids);renderer.draw(c);
 const q=renderer.stats();if(q.glError||q.contextLost)throw Error('WebGL error at startup '+q.glError);
 status.textContent='Улица загружена. Внутренняя проверка прямого света.';start.disabled=false;
}catch(e){renderer=null;status.textContent='Не удалось открыть срез: '+e.message;console.error(e)}
