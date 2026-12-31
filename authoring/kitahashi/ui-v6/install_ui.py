#!/usr/bin/env python3
"""Install the independent walk UI/player onto a fresh V5/V6 playable directory.

This installer edits ONLY UI/entry/input/audio-control files. All expected anchors
are checked before any file is written. Run before the no-resident/head-bob patch
and before creating the deployment manifest. Requires Python 3, no packages.
"""
from pathlib import Path
import argparse,hashlib,json
P=Path(__file__).resolve().parent;O=P/'overlay'
def once(s,a,b,name):
    n=s.count(a)
    if n!=1:raise RuntimeError(f'{name} anchor expected once, got {n}: {a[:125]!r}')
    return s.replace(a,b,1)
def main(target,check=False):
    patches={}
    def read(p):return (target/p).read_text(encoding='utf-8')
    def add(p,content):patches[p]=content
    def replace(s,a,b,name):return once(s,a,b,name)

    m=read('main.js')
    m=replace(m,"import {installTouchHUD} from './touch-hud.mjs';","import {installTouchHUD} from './touch-hud.mjs';\nimport {mountWalkUI,createPocketPlayer} from './pocket-player.mjs';",'entry import')
    anchor="$('fov').value=C.fov;$('sens').value=sensitivity;$('quality').value=C.scale;$('audio').checked=saved.audio!==false;"
    m=replace(m,anchor,anchor+"\nconst walkUI=mountWalkUI({onAtmosphere:v=>audio?.setAtmosphereVolume?.(v)});",'settings initial')
    m=replace(m,"function stop(){if(!playing)return;playing=false;keys.clear();joystick.fill(0);","function stop(){if(!playing)return;playing=false;keys.clear();joystick.fill(0);player.pauseForWalk();walkUI.setMode('pause');",'pause music')
    m=replace(m,"cover.hidden=true;hud.hidden=false;cv.focus();","cover.hidden=true;hud.hidden=false;cv.focus();void player.resumeForWalk();",'resume music in trusted start')
    anchor="const machines=createStreetMachines({play:(k,p)=>audio?.triggerAudio?.(k,p),notify:toast});"
    m=replace(m,anchor,anchor+"""
const player=createPocketPlayer({
 onOpen:()=>{keys.clear();joystick.fill(0);drag=null;if($('stick').firstChild)$('stick').firstChild.style.transform='';if(document.pointerLockElement===cv)document.exitPointerLock();},
 onClose:()=>{if(playing&&document.activeElement===document.body)cv.focus();}
});
function openPocket(){if(interactions?.isOpen||kh.isOpen)return;player.open();}
$('player-cover').onclick=openPocket;$('player-hud').onclick=openPocket;
""",'player creation')
    anchor="function openJournal(){if(!playing||interactions?.isOpen||kh.isOpen)return;keys.clear();joystick.fill(0);if(document.pointerLockElement)document.exitPointerLock();kh.interact('kitahashi-journal');} $('journal').onclick=openJournal;"
    m=replace(m,anchor,"""function openWalkPage(id){if((!playing&&!ever)||interactions?.isOpen||kh.isOpen||player.isOpen)return;keys.clear();joystick.fill(0);if(document.pointerLockElement)document.exitPointerLock();kh.interact(id);}
function openJournal(){openWalkPage('kitahashi-journal');}
function openMap(){openWalkPage('kitahashi-map');}
$('journal').onclick=openJournal;$('journal-cover').onclick=openJournal;$('map-cover').onclick=openMap;""",'journal/map')
    anchor="$('shot').onclick=shot;document.addEventListener('keydown',e=>{if(!playing)return;if(e.code==='Escape'){if(kh.isOpen){kh.close();return;}if(interactions?.isOpen)interactions.close();else stop();return}if(interactions?.isOpen||kh.isOpen)return;if(e.code==='KeyJ'){e.preventDefault();if(!e.repeat)openJournal();return;}"
    m=replace(m,anchor,"""$('shot').onclick=shot;
function controlOwnsKey(e){const t=e.target;if(!t?.closest)return false;if(t.closest('input,select,textarea,[contenteditable=true]'))return true;return !!t.closest('button,summary,a')&&['Space','Enter'].includes(e.code);}
document.addEventListener('keydown',e=>{if(player.isOpen)return;if(e.code==='Escape'){if(kh.isOpen){kh.close();return;}if(interactions?.isOpen){interactions.close();return;}if(playing)stop();return}if(interactions?.isOpen||kh.isOpen||controlOwnsKey(e)||e.ctrlKey||e.metaKey||e.altKey)return;
if(e.code==='KeyL'){e.preventDefault();if(!e.repeat)openPocket();return;}
if((playing||ever)&&e.code==='KeyJ'){e.preventDefault();if(!e.repeat)openJournal();return;}
if((playing||ever)&&e.code==='KeyM'){e.preventDefault();if(!e.repeat)openMap();return;}
if(!playing)return;""",'keyboard ownership')
    m=replace(m,"window.addEventListener('blur',()=>{keys.clear();if(playing)stop()});document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});","window.addEventListener('blur',()=>{keys.clear();joystick.fill(0);if(player.isChoosingFiles)return;if(playing)stop();else player.pauseForWalk()});document.addEventListener('visibilitychange',()=>{if(document.hidden&&!player.isChoosingFiles){if(playing)stop();else player.pauseForWalk()}});",'file chooser focus')
    m=replace(m,"cv.addEventListener('pointerdown',e=>{if(!playing)return;","cv.addEventListener('pointerdown',e=>{if(!playing||player.isOpen)return;",'pointer down guard')
    m=replace(m,"if(!playing||interactions?.isOpen||document.pointerLockElement===cv","if(!playing||player.isOpen||interactions?.isOpen||kh.isOpen||document.pointerLockElement===cv",'pointer drag guard')
    m=replace(m,"document.pointerLockElement===cv&&!interactions?.isOpen&&!kh.isOpen)look","document.pointerLockElement===cv&&!player.isOpen&&!interactions?.isOpen&&!kh.isOpen)look",'pointer lock guard')
    m=replace(m,"if(interactions?.isOpen||kh.isOpen)r=f=0;","if(interactions?.isOpen||kh.isOpen||player.isOpen)r=f=0;",'movement modal')
    m=replace(m,"C.yaw+=dt*1.55*(+keys.has('ArrowRight')-keys.has('ArrowLeft'));","if(!interactions?.isOpen&&!kh.isOpen&&!player.isOpen)C.yaw+=dt*1.55*(+keys.has('ArrowRight')-keys.has('ArrowLeft'));",'keyboard look modal')
    m=replace(m,"audio=await import('./audio/game-audio.js');audio.enableCrossingAudio?.(true);","audio=await import('./audio/game-audio.js');audio.setAtmosphereVolume?.(walkUI.ambience);audio.enableCrossingAudio?.(true);",'atmosphere init')
    m=replace(m,"function interact(){if(!playing||!nearest)return;","function interact(){if(!playing||player.isOpen||!nearest)return;",'interaction guard')
    m=replace(m,"function shot(){if(playing)pendingShot=true}","function shot(){if(playing&&!player.isOpen)pendingShot=true}",'photo guard')
    add('main.js',m)

    a=read('audio/game-audio.js')
    a=replace(a,"let pauseTimer;\nexport function setAudioEnabled(value)","let pauseTimer,atmosphereVolume=1;\nexport function setAtmosphereVolume(value){atmosphereVolume=clamp(finite(Number(value),1),0,1);if(ctx&&master&&enabled)parm(master.gain,atmosphereVolume,.055);return atmosphereVolume;}\nexport function setAudioEnabled(value)",'atmosphere setter')
    a=replace(a,"parm(master.gain,1,.055)","parm(master.gain,atmosphereVolume,.055)",'atmosphere mix independent')
    a=replace(a,"return{crossing:crossingEnabled&&crossingLast?","return{atmosphereVolume,crossing:crossingEnabled&&crossingLast?",'audio status')
    add('audio/game-audio.js',a)

    t=read('touch-hud.mjs')
    t=replace(t,"const ids=['shot','pause','full','journal','use','start'];","const ids=['shot','pause','full','journal','use','start','player-hud','player-cover','map-cover','journal-cover'];",'touch controls')
    add('touch-hud.mjs',t)
    for f in ('index.html','style.css','kitahashi.css','pocket-player.mjs'):add(f,(O/f).read_text(encoding='utf-8'))
    if not check:
      for f,s in patches.items():
        p=target/f
        p.write_text(s,encoding='utf-8')
    print(json.dumps({'target':str(target),'checkOnly':check,'files':{f:{'bytes':len(s.encode()),'sha256':hashlib.sha256(s.encode()).hexdigest()} for f,s in patches.items()}},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('playable',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args()
    main(a.playable.resolve(),a.check)
