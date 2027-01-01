import {compatible,compatibilityURL,noteContextLoss} from './gpu-budget.mjs?v=r11';
import {createWalkMotion} from './walk-motion.mjs';
import {installTouchHUD} from './touch-hud.mjs';
import {mountWalkUI,createPocketPlayer} from './pocket-player.mjs';
import {mountLightingSelector} from './lighting-selector.mjs?v=r11';
let walkLighting=null,walkSupport=null;
import {loadWalkSupport} from '../walk-support-r22.mjs?v=r25stairs';
import {createStreetMachines} from './street-machines.mjs';
import {gardenGround} from './garden-ground.mjs';
import {mountKitahashi} from './kitahashi.mjs';
import {createRepair} from './pump-repair.mjs';
import {createCrossing} from './crossing.js';
import {openScene}from './render.js?v=r25services';
const $=id=>document.getElementById(id),cv=$('world'),cover=$('cover'),btn=$('start'),hud=$('hud'),st=$('status'),keys=new Set(),joystick=[0,0],pref=()=>{try{return JSON.parse(localStorage.getItem('yomichi.aki.prefs')||'{}')}catch{return{}}};let saved=pref(),qa=new URLSearchParams(location.search).get('qa')==='1';
const entrances={market:{x:10.60,z:23.95,yaw:1.5685,pitch:.100},aki:{x:-.28,z:14.15,yaw:.035,pitch:.051}};
let graphicsUnavailable=false,recoveryQueued=false,bootReady=false,recoveryTimer=0,restoring=false,initPromise=null,idleScheduled=false,previewPending=false,lastIdle=0;
let C={...entrances.market,y:1.605,fov:saved.fov||66,inside:false,scale:saved.scale||1},rend,playing=false,ever=false,last=0,step=0,nearest=null,tid=0,drag=null,audio=null,audioReady=false,interactions=null,fp=false,posHist=[],sensitivity=saved.sens||5,seq=0,pendingShot=false;
const finePointer=matchMedia('(pointer:fine) and (hover:hover)');let quietView=saved.quietView!==false,quietTimer=0;const quietControl=$('quiet-hud');
function setQuiet(on){hud.dataset.quietView=on&&finePointer.matches?'1':'0';}
function armQuiet(){clearTimeout(quietTimer);setQuiet(false);if(quietView&&finePointer.matches)quietTimer=setTimeout(()=>{if(playing)setQuiet(true)},8000);}
function toggleQuiet(){clearTimeout(quietTimer);quietView=hud.dataset.quietView!=='1';if(quietControl)quietControl.checked=quietView;setQuiet(quietView);save();}
if(quietControl){quietControl.checked=quietView;quietControl.onchange=()=>{quietView=quietControl.checked;clearTimeout(quietTimer);if(playing)setQuiet(quietView);save()};}
finePointer.addEventListener?.('change',()=>{if(playing)armQuiet()});
const motionPref=matchMedia('(prefers-reduced-motion: reduce)');let headBob=typeof saved.headBob==='boolean'?saved.headBob:!motionPref.matches;const arrival=$('arrival');let originalEntrance='market';arrival.onchange=()=>{if(ever)return;originalEntrance=entrances[arrival.value]?arrival.value:'market';Object.assign(C,entrances[originalEntrance]);delete C.lockExposure;preview();};
$('fov').value=C.fov;$('sens').value=sensitivity;$('quality').value=C.scale;$('audio').checked=saved.audio!==false;
const walkUI=mountWalkUI({onAtmosphere:v=>audio?.setAtmosphereVolume?.(v)});
function save(){try{localStorage.setItem('yomichi.aki.prefs',JSON.stringify({fov:C.fov,sens:sensitivity,scale:C.scale,audio:$('audio').checked,headBob,quietView}))}catch{}}
const bobCheckbox=$('headbob');if(bobCheckbox){bobCheckbox.checked=headBob;bobCheckbox.onchange=e=>{headBob=e.target.checked;if(!headBob)walkMotion.reset();save()};}motionPref.addEventListener?.('change',e=>{if(typeof pref().headBob!=='boolean'){headBob=!e.matches;if(bobCheckbox)bobCheckbox.checked=headBob;if(!headBob)walkMotion.reset();}});
$('fov').oninput=e=>{C.fov=Number(e.target.value);save();preview()};$('sens').oninput=e=>{sensitivity=Number(e.target.value);save()};$('quality').onchange=e=>{C.scale=Number(e.target.value);save();preview()};$('audio').onchange=e=>{audio?.setAudioEnabled?.(playing&&e.target.checked);save()};
let autoScale=1,emaMs=24,adaptT=0,adaptSample=0,exactBaseline=new URL(location.href).searchParams.has('exactBaseline');let toastId;function toast(t){$('toast').textContent=t;clearTimeout(toastId);toastId=setTimeout(()=>$('toast').textContent='',3800)}
function preview(){
 if(!rend||playing||graphicsUnavailable)return false;const ok=rend.draw(C,performance.now()/1000,0);
 if(!ok&&!previewPending){previewPending=true;requestAnimationFrame(()=>{previewPending=false;if(!playing&&!graphicsUnavailable)preview()})}return ok;
}
function scheduleIdle(){if(idleScheduled||graphicsUnavailable)return;idleScheduled=true;requestAnimationFrame(idleGraphics);}
function idleGraphics(t){idleScheduled=false;if(graphicsUnavailable||playing)return;if(bootReady&&rend?.needsDetail()&&t-lastIdle>160){lastIdle=t;try{preview()}catch(e){recoverGraphics('Графическая ошибка: '+e.message,true);return;}}scheduleIdle();}
function look(dx,dy,ratio=.00032){C.yaw+=dx*ratio*sensitivity;C.pitch=Math.max(-1.28,Math.min(1.23,C.pitch-dy*ratio*sensitivity))}
function stop(){if(!playing)return;clearTimeout(quietTimer);setQuiet(false);playing=false;keys.clear();joystick.fill(0);player.pauseForWalk();walkUI.setMode('pause');if(document.pointerLockElement===cv)document.exitPointerLock();cover.hidden=false;hud.hidden=true;$('start').textContent='Продолжить прогулку';st.textContent='Прогулка на паузе';audio?.setAudioEnabled?.(false);btn.focus();scheduleIdle()}
async function start(){if(!rend||graphicsUnavailable||!bootReady)return;ever=true;arrival.disabled=true;playing=true;last=0;walkMotion.reset();cover.hidden=true;hud.hidden=false;cv.focus();void player.resumeForWalk();if(!matchMedia('(pointer:coarse)').matches)try{cv.requestPointerLock()?.catch(()=>{});}catch{}
if(audio&&!audioReady){try{audio.setAudioEnabled?.($('audio').checked);await audio.initAudio({assetsRoot:new URL('./audio/',location.href).href});audioReady=true;}catch(e){console.warn('Не удалось открыть звуки улицы',e.message);}}
if(playing){audio?.setAudioEnabled?.($('audio').checked);armQuiet();requestAnimationFrame(frame)}}
const crossing=createCrossing({cfg:qa&&new URLSearchParams(location.search).has("crossingFixture")?{firstWait:[2,2]}:{}});C.crossing=crossing.snapshot();
const walkMotion=createWalkMotion();
function legacyWalkAllowed(x,z){if(x>=-16&&x<=16&&z>=-44&&z<=25.75)return true;let ok=false;const points=rend.world.walkLoop||[];for(let i=0;i+1<points.length&&!ok;i++){let [a,b]=points[i],[c,d]=points[i+1],dx=c-a,dz=d-b,t=Math.max(0,Math.min(1,((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz)));ok=Math.hypot(x-(a+t*dx),z-(b+t*dz))<3.65;}return ok||(rend.world.extraWalk||[]).some(([a,b,r])=>Math.hypot(x-a,z-b)<r)}
function collision(x,z){if(crossing.blocksMove(C,{x,z},.21)||walkSupport?.blocksFence(x,z))return true;if(!legacyWalkAllowed(x,z))return !(walkSupport?.canStep(x,z,C.x,C.z));const R=.21;return rend.world.solids.some(q=>q[5]<1.6&&q[4]>.24&&Math.abs(x-q[0])<q[2]/2+R&&Math.abs(z-q[1])<q[3]/2+R)}
function localWalkGround(x,z){return !legacyWalkAllowed(x,z)&&walkSupport?.reachable(x,z)?(walkSupport.support(x,z)??0):0}
function inRoom(){if(C.x>=55.18&&C.x<=59.12&&C.z>=16.75&&C.z<=19.83)return 'merchant';if(C.x>3.9&&C.x<10&&C.z>3.1&&C.z<11.5)return 'photo';if(C.x<-3.7&&C.x>-10&&C.z>-5.75&&C.z<.90)return 'ramen';if(C.x>3.45&&C.x<9&&C.z>-10.23&&C.z<-3.88)return 'laundry';if(C.x<=-15.52&&C.x>=-20.12&&C.z>=-62.38&&C.z<=-56.96)return 'cycle-repair';if(C.x>=-4.95&&C.x<=.57&&C.z<=-64.72&&C.z>=-70.57)return 'market';return ''}
const repair=createRepair({onEvent:e=>{if(/^repair-pump[0-3]$/.test(e.kind))audio?.triggerAudio?.(e.kind,e.pos);if(e.kind==='repair-complete')toast('Три хода насосом. Ручка вернулась на место.');}});C.repair=repair.snapshot();
const kh=mountKitahashi($('interactions'),{inventory:()=>interactions?.inventory||{},dateLabel:()=>walkLighting?.dateLabel||'12 августа 2004',audioEnabled:()=>$('audio').checked,onAction:k=>{audio?.triggerAudio?.(k,nearest?.pos||[C.x,C.y,C.z]);}});
const machines=createStreetMachines({play:(k,p)=>audio?.triggerAudio?.(k,p),notify:toast});
const player=createPocketPlayer({
 onOpen:()=>{keys.clear();joystick.fill(0);drag=null;if($('stick').firstChild)$('stick').firstChild.style.transform='';if(document.pointerLockElement===cv)document.exitPointerLock();},
 onClose:()=>{if(playing&&document.activeElement===document.body)cv.focus();}
});
function openPocket(){if(interactions?.isOpen||kh.isOpen)return;player.open();}
$('player-cover').onclick=openPocket;$('player-hud').onclick=openPocket;

function focusAction(){let best=null,bd=9;for(let a of [...rend.world.actions,...machines.actions]){let dx=a.pos[0]-C.x,dz=a.pos[2]-C.z,d=Math.hypot(dx,dz);if(d>(a.range||1.7)||d>=bd)continue;let dot=(dx*Math.sin(C.yaw)-dz*Math.cos(C.yaw))/(d||1);if(dot<-.05&&d>.65)continue;best=a;bd=d}nearest=best;$('use').hidden=!best;if(best)$('use').textContent=(matchMedia('(pointer:coarse)').matches?'':'E · ')+((best.placeId==='cycle-repair'&&best.action==='pump-tyre')?repair.snapshot().label:best.label);}
function interact(){if(!playing||player.isOpen||!nearest)return;let a=nearest;if(machines.use(a))return;if(a.placeId?.startsWith('kitahashi-')||(kh.canArchive&&a.label.includes('отпечатки'))){keys.clear();if(document.pointerLockElement)document.exitPointerLock();kh.interact(a.placeId||'kitahashi-archive');return;}if(a.placeId==='cycle-repair'&&a.action==='pump-tyre'){if(!repair.requestStroke(C,a,performance.now())&&repair.snapshot().complete)toast('Три хода уже сделаны. Можно идти дальше.');return;}let place=a.placeId||(a.placeId==='vending'?'vending':a.label.includes('отпечатки')?'photo':a.label.includes('меню')?'ramen':a.text.includes('прачечн')?'laundry':null);if(place&&interactions){keys.clear();if(document.pointerLockElement)document.exitPointerLock();if(!interactions.interact(place))toast(a.text||a.label)}else toast(a.text||a.label);audio?.triggerAudio?.('interact',a.pos);}
function openWalkPage(id){if((!playing&&!ever)||interactions?.isOpen||kh.isOpen||player.isOpen)return;keys.clear();joystick.fill(0);if(document.pointerLockElement)document.exitPointerLock();kh.interact(id);}
function openJournal(){openWalkPage('kitahashi-journal');}
function openMap(){openWalkPage('kitahashi-map');}
$('journal').onclick=openJournal;$('journal-cover').onclick=openJournal;$('map-cover').onclick=openMap; btn.onclick=start;$('pause').onclick=stop;$('use').onclick=interact;$('full').onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen?.().catch(()=>toast('Полный экран недоступен в этом браузере'));};
function shot(){if(playing&&!player.isOpen)pendingShot=true}function saveShot(){let a=document.createElement('a');a.download=walkLighting?.photoName||'Yomichi-2004-August-1430.png';a.href=cv.toDataURL('image/png');a.click();toast('Игровой кадр сохранён')}
$('shot').onclick=shot;
function controlOwnsKey(e){const t=e.target;if(!t?.closest)return false;if(t.closest('input,select,textarea,[contenteditable=true]'))return true;return !!t.closest('button,summary,a')&&['Space','Enter'].includes(e.code);}
document.addEventListener('keydown',e=>{if(player.isOpen)return;if(e.code==='Escape'){if(kh.isOpen){kh.close();return;}if(interactions?.isOpen){interactions.close();return;}if(playing)stop();return}if(interactions?.isOpen||kh.isOpen||controlOwnsKey(e)||e.ctrlKey||e.metaKey||e.altKey)return;
if(e.code==='KeyL'){e.preventDefault();if(!e.repeat)openPocket();return;}
if((playing||ever)&&e.code==='KeyJ'){e.preventDefault();if(!e.repeat)openJournal();return;}
if((playing||ever)&&e.code==='KeyM'){e.preventDefault();if(!e.repeat)openMap();return;}
if(!playing)return;if(e.code==='KeyH'&&finePointer.matches){e.preventDefault();if(!e.repeat)toggleQuiet();return;}if(['KeyW','KeyA','KeyS','KeyD','Space','ArrowUp','ArrowDown','ArrowRight','ArrowLeft','KeyE','KeyP','KeyC','ShiftLeft','ShiftRight'].includes(e.code)){e.preventDefault();keys.add(e.code);if(!e.repeat){if(e.code==='KeyE')interact();if(e.code==='KeyP')shot();}}});document.addEventListener('keyup',e=>keys.delete(e.code));window.addEventListener('blur',()=>{keys.clear();joystick.fill(0);if(player.isChoosingFiles)return;if(playing)stop();else player.pauseForWalk()});document.addEventListener('visibilitychange',()=>{if(document.hidden&&!player.isChoosingFiles){if(playing)stop();else player.pauseForWalk()}});
cv.addEventListener('pointerdown',e=>{if(!playing||player.isOpen)return;e.preventDefault();if(e.pointerType==='mouse'&&document.pointerLockElement!==cv)try{cv.requestPointerLock()?.catch(()=>{})}catch{}drag=[e.pointerId,e.clientX,e.clientY];cv.setPointerCapture?.(e.pointerId)});cv.addEventListener('pointermove',e=>{if(!playing||player.isOpen||interactions?.isOpen||kh.isOpen||document.pointerLockElement===cv||drag?.[0]!==e.pointerId)return;look(e.clientX-drag[1],e.clientY-drag[2],.00064);drag=[e.pointerId,e.clientX,e.clientY]});cv.addEventListener('pointerup',()=>drag=null);cv.addEventListener('pointercancel',()=>drag=null);document.addEventListener('mousemove',e=>{if(playing&&document.pointerLockElement===cv&&!player.isOpen&&!interactions?.isOpen&&!kh.isOpen)look(e.movementX,e.movementY)});
const stick=$('stick');if(navigator.maxTouchPoints||matchMedia('(pointer:coarse)').matches)document.body.classList.add('touch');function pad(e){let b=stick.getBoundingClientRect(),dx=(e.clientX-b.left-b.width/2)/32,dy=(e.clientY-b.top-b.height/2)/32;let m=Math.max(1,Math.hypot(dx,dy));joystick[0]=dx/m;joystick[1]=dy/m;stick.firstChild.style.transform='translate('+joystick[0]*27+'px,'+joystick[1]*27+'px)'}stick.onpointerdown=e=>{stick.setPointerCapture(e.pointerId);pad(e)};stick.onpointermove=e=>{if(stick.hasPointerCapture(e.pointerId))pad(e)};stick.onpointerup=stick.onpointercancel=()=>{joystick.fill(0);stick.firstChild.style.transform=''};
const recoveryKey='yomichi.r11.graphics-retry';
function mayReload(){
 try{const v=JSON.parse(sessionStorage.getItem(recoveryKey)||'null');return !v||v.path!==location.pathname||Date.now()-v.time>120000}catch{return false}
}
function markRetry(){try{sessionStorage.setItem(recoveryKey,JSON.stringify({path:location.pathname,time:Date.now()}));return true;}catch{return false;}}
function retrySamePage(){markRetry();location.reload();}
function recoverGraphics(message,automatic=false,lost=false){
 if(graphicsUnavailable)return;graphicsUnavailable=true;bootReady=false;stop();cover.hidden=false;hud.hidden=true;
 btn.disabled=false;btn.textContent='Повторить загрузку';btn.onclick=retrySamePage;
 st.textContent=message+(lost?' Восстанавливаем графику…':'');
 // One automatic retry of the very same entry point if the driver never restores.
 // This is not a redirect into a separate graphics mode, and never loops.
 if(automatic&&!recoveryQueued&&mayReload()){recoveryQueued=true;recoveryTimer=setTimeout(()=>{if(markRetry())location.reload();else recoveryQueued=false;},lost?8000:500);}
}
const graphicsMode=$('graphics-mode');graphicsMode.textContent=compatible?'Обычный графический режим':'Экономный графический режим';
graphicsMode.onclick=()=>location.replace(compatibilityURL(location.href,!compatible));
cv.addEventListener('webglcontextlost',e=>{e.preventDefault();noteContextLoss();recoverGraphics('Браузер потерял графический контекст.',true,true)});
cv.addEventListener('webglcontextrestored',async()=>{
 if(!graphicsUnavailable||restoring)return;clearTimeout(recoveryTimer);recoveryQueued=false;restoring=true;
 st.textContent='Графический контекст восстановлен. Пересоздаём ресурсы…';
 try{await initPromise;graphicsUnavailable=false;rend=null;initPromise=initialize();await initPromise;}
 finally{restoring=false;}
});
window.addEventListener('resize',()=>{try{preview()}catch(e){recoverGraphics('Не удалось обновить изображение: '+e.message)}});
function frame(t){if(!playing)return;if(!last){rend.resetTiming();adaptSample=0;}const ocularDt=last?Math.max(0,(t-last)/1000):0,dt=Math.min(.12,ocularDt);if(!qa&&playing&&!exactBaseline){const perf=rend.frameTiming();if(perf.samples>=3&&perf.samples!==adaptSample&&t-adaptT>1900){adaptSample=perf.samples;let now=autoScale;if(perf.ema>37)autoScale=Math.max(.62,autoScale-(perf.ema>78?.12:.06));else if(perf.ema<19&&t-adaptT>4500)autoScale=Math.min(1,autoScale+.06);if(now!==autoScale)adaptT=t;}}else if(last&&t-last<1800){emaMs=emaMs*.94+(t-last)*.06;if(!qa&&playing&&t-adaptT>3500){let now=autoScale;if(emaMs>45)autoScale=Math.max(.62,autoScale-.12);else if(emaMs<20)autoScale=Math.min(1,autoScale+.06);if(now!==autoScale)adaptT=t;}}last=t;C.crossing=crossing.step(ocularDt,C,playing);C.pixelScale=autoScale;let f=(+keys.has('KeyW')+keys.has('ArrowUp')-keys.has('KeyS')-keys.has('ArrowDown'))-joystick[1],r=(+keys.has('KeyD')-keys.has('KeyA'))+joystick[0],v=keys.has('ShiftLeft')||keys.has('ShiftRight')?3.65:1.83,lo=keys.has('KeyC');if(lo)v=.90;if(interactions?.isOpen||kh.isOpen||player.isOpen)r=f=0;if(!interactions?.isOpen&&!kh.isOpen&&!player.isOpen)C.yaw+=dt*1.55*(+keys.has('ArrowRight')-keys.has('ArrowLeft'));let m=Math.max(1,Math.hypot(f,r)),dx=(Math.sin(C.yaw)*f+Math.cos(C.yaw)*r)*v*dt/m,dz=(-Math.cos(C.yaw)*f+Math.sin(C.yaw)*r)*v*dt/m,oldX=C.x,oldZ=C.z;for(let k=0;k<4;k++){if(!collision(C.x+dx/4,C.z))C.x+=dx/4;if(!collision(C.x,C.z+dz/4))C.z+=dz/4;}
let dist=Math.hypot(C.x-oldX,C.z-oldZ);C.y+=((lo?1.04:1.605)+localWalkGround(C.x,C.z)-C.y)*(1-Math.exp(-12*dt));walkMotion.advance(dist,dt,{enabled:headBob,crouched:lo,running:v>2.5});C.inside=inRoom();C.repair=repair.step(ocularDt,C,nearest,playing,performance.now());machines.step(dt);C.crankAngle=machines.angle;focusAction();audio?.updateAudio?.({x:C.x,y:C.y,z:C.z,yaw:C.yaw,inside:C.inside,speed:dist/(dt||1),ground:(!legacyWalkAllowed(C.x,C.z)&&walkSupport?.reachable(C.x,C.z))?walkSupport.surfaceAt(C.x,C.z):gardenGround(C.x,C.z)?'gravel':C.inside?'wood':(C.x>11&&C.z>20.9&&C.z<27&&Math.abs(C.z-23.95)>2.35)?'tile':'asphalt',clock:walkLighting?.clock||'14:30',rain:0,dt,crossing:C.crossing});let rendered;try{rendered=rend.draw(walkMotion.view(C,collision),t/1000,ocularDt)}catch(e){recoverGraphics('Графическая ошибка: '+e.message);return;}if(pendingShot&&rendered){pendingShot=false;saveShot()}requestAnimationFrame(frame);}
async function initialize(){try{rend=await openScene(cv,t=>{if(!graphicsUnavailable)st.textContent=t});if(graphicsUnavailable)return;walkSupport=await loadWalkSupport(rend.world.walkSupport);if(!walkLighting)walkLighting=mountLightingSelector({profile:rend.lightingProfile});if(!audio)try{audio=await import('./audio/game-audio.js');audio.setAtmosphereVolume?.(walkUI.ambience);audio.enableCrossingAudio?.(true);audio.preloadAudio?.({assetsRoot:new URL('./audio/',location.href).href})?.catch(()=>{});const ui=await import('./audio/street-interactions.js');interactions=ui.mountInteractions({root:$('interactions'),language:'ru',onEvent:e=>{audio?.triggerAudio?.(e.kind,nearest?.pos||[C.x,C.y,C.z]);}})}catch{}if(graphicsUnavailable)return;st.textContent='Проверяем первый кадр…';await rend.firstFrame(C);if(graphicsUnavailable)return;bootReady=true;btn.disabled=false;btn.onclick=start;btn.textContent=ever?'Продолжить прогулку':'Начать прогулку';st.textContent='Улица загружена. Можно идти.';scheduleIdle();if(qa)window.YomichiQA={streetMachines:machines.state,kitahashi:()=>({state:kh.state,open:kh.isOpen,inventory:interactions?.inventory||{},focus:nearest?.placeId||nearest?.label}),repairState:()=>({x:C.x,z:C.z,yaw:C.yaw,...C.repair}),crossingState:()=>({x:C.x,z:C.z,playing,crossing:C.crossing}),state:()=>({...C,playing,headMotion:walkMotion.state(),renderer:rend.diagnostics()}),capture:()=>cv.toDataURL(),eye:()=>rend.readMeter(),naturalPose:(x,z,yaw,pitch)=>{Object.assign(C,{x,z,yaw,pitch,y:1.605+localWalkGround(x,z)});delete C.lockExposure;rend.draw(C,0,0);},pose:(x,z,yaw,pitch)=>{Object.assign(C,{x,z,yaw,pitch,y:1.605+localWalkGround(x,z),lockExposure:1.028});rend.draw(C,0,0)},world:()=>({build:rend.world.build,actions:rend.world.actions,replacements:rend.world.replacements})};}catch(e){if(graphicsUnavailable)return;if(/WebGL|context|framebuffer|графическ|буфер|памят/i.test(String(e.message))){recoverGraphics('Не удалось открыть улицу: '+e.message,!/нужен WebGL 2/i.test(e.message));return;}st.textContent='Не удалось открыть улицу: '+e.message;btn.disabled=false;btn.textContent='Повторить загрузку';btn.onclick=()=>location.reload();console.error(e)}}
initPromise=initialize();
// Direct primary touch release in browsers that suppress compatibility clicks after look swipes.
installTouchHUD();
