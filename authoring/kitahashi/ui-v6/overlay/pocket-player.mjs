/* Private session-only player. The only media bytes are File objects explicitly
 * selected here, reached through same-document blob URLs. No fetch, uploads,
 * remote catalog, cache, IndexedDB or default track. */
const AUDIO_KEY='yomichi.walk.audio.v1';
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const percent=(v,fallback)=>Number.isFinite(Number(v))&&v!=null?clamp(Math.round(Number(v)),0,100):fallback;
const clock=t=>Number.isFinite(t)?(t>=3600?Math.floor(t/3600)+':'+String(Math.floor(t/60)%60).padStart(2,'0'):Math.floor(Math.max(0,t)/60))+':'+String(Math.floor(Math.max(0,t)%60)).padStart(2,'0'):'—:—';
const audioExt=/\.(mp3|wav|wave|ogg|oga|m4a|m4b|aac|flac|opus|aif|aiff|caf|webm|mp4)$/i;
function storeOf(win){try{return win.localStorage}catch{return null}}
export function readAudioPrefs(storage){try{const x=JSON.parse(storage?.getItem(AUDIO_KEY)||'{}')||{};return{ambience:percent(x.ambience,100),music:percent(x.music,45)}}catch{return{ambience:100,music:45}}}
export function persistAudioPref(storage,key,value){if(!['ambience','music'].includes(key))return;try{storage?.setItem(AUDIO_KEY,JSON.stringify({...readAudioPrefs(storage),[key]:percent(value,key==='music'?45:100)}))}catch{}}
export function formatMusicTime(t){return clock(t)}
export function mountWalkUI({doc=document,onAtmosphere=()=>{}}={}){
 const $=id=>doc.getElementById(id),store=storeOf(doc.defaultView),level=$('ambience-level'),out=$('ambience-value');
 let ambience=readAudioPrefs(store).ambience;
 const update=()=>{level.value=String(ambience);out.value=ambience+'%';out.textContent=ambience+'%';level.setAttribute('aria-valuetext',ambience+' процентов');onAtmosphere(ambience/100)};
 level.addEventListener('input',()=>{ambience=percent(level.value,100);persistAudioPref(store,'ambience',ambience);update()});
 update();
 for(const [id,suffix] of [['fov','°'],['sens','']]){
   const control=$(id),display=$(id+'-value');if(!control||!display)continue;
   const render=()=>{display.value=control.value+suffix;display.textContent=control.value+suffix;control.setAttribute('aria-valuetext',control.value+suffix)};
   control.addEventListener('input',render);render();
 }
 return {get ambience(){return ambience/100},setMode(mode){$('cover').dataset.mode=mode;$('walk-description').textContent=mode==='pause'?'Прогулка на паузе. Продолжи, когда захочешь.':'Свободная прогулка по японскому кварталу.'}};
}
/* A separate stereo Web Audio gain stage makes music loudness independent of
 * the street graph, including browsers where HTMLMediaElement.volume is fixed.
 * The context and blob URL are created only after user action, and media.play
 * is called synchronously in the same gesture. */
export function createMusicGain(media,{contextFactory=()=>{const C=globalThis.AudioContext||globalThis.webkitAudioContext;return C?new C({latencyHint:'playback'}):null}}={}){
 let volume=.45,ctx=null,node=null,source=null,attempted=false,usingGraph=false,volumeAvailable=true;
 const apply=()=>{if(usingGraph){const t=ctx.currentTime;node.gain.cancelScheduledValues?.(t);node.gain.setTargetAtTime?.(volume,t,.025);if(!node.gain.setTargetAtTime)node.gain.value=volume;}else{try{media.volume=volume;volumeAvailable=Math.abs(media.volume-volume)<.01}catch{volumeAvailable=false}}};
 function activate(){
  if(!attempted){attempted=true;
   try{
    ctx=contextFactory();
    if(ctx){node=ctx.createGain();node.gain.value=volume;node.connect(ctx.destination);source=ctx.createMediaElementSource(media);source.connect(node);usingGraph=true;volumeAvailable=true;try{media.volume=1}catch{}}
   }catch{
    // Do not leave the element attached to an unconnected source after a rare
    // graph creation failure. Prefer a working volume gain before falling back.
    if(source&&ctx&&node){try{source.connect(node);usingGraph=true;volumeAvailable=true}catch{}}
    if(!usingGraph){try{ctx?.close?.().catch?.(()=>{})}catch{}ctx=node=source=null}
   }
  }
  apply();
  if(usingGraph&&ctx.state!=='running'){try{return Promise.resolve(ctx.resume())}catch(e){return Promise.reject(e)}}
  return Promise.resolve();
 }
 function set(value){volume=clamp(Number(value)||0,0,1);apply()}
 return {activate,set,get available(){return volumeAvailable},get graph(){return usingGraph},dispose(){try{source?.disconnect();node?.disconnect();ctx?.close()?.catch(()=>{})}catch{}ctx=node=source=null;usingGraph=false}};
}
/* Model/controller is deliberately independent of the dialog and can be
 * tested with an actual or simulated HTMLMediaElement. */
export function createLocalPlaylist({media,urls=globalThis.URL,gain=createMusicGain(media),onState=()=>{},onMessage=()=>{}}){
 let items=[],selected=-1,nextId=1,activeURL=null,revision=0,playIntent=0,repeat=false,resumePending=false,volume=.45,closed=false;
 const fileName=f=>String(f.name||'Аудиофайл'),title=f=>fileName(f).replace(/\.[^./]+$/,'')||fileName(f);
 const accepted=f=>f&&Number(f.size)>0&&(String(f.type||'').startsWith('audio/')||audioExt.test(fileName(f)));
 const duration=()=>Number.isFinite(media.duration)&&media.duration>0?media.duration:0;
 const position=()=>Number.isFinite(media.currentTime)?Math.max(0,media.currentTime):0;
 const nowPlaying=()=>selected>=0&&!media.paused&&!media.ended&&!media.error;
 function state(){return {items:items.map(({id,name,title})=>({id,name,title})),index:selected,track:selected>=0?items[selected]?.title:null,playing:nowPlaying(),duration:duration(),time:position(),repeat,volume,resumePending,error:media.error?.code||null,volumeAvailable:gain.available!==false,graph:!!gain.graph}}
 function emit(){if(!closed)onState(state())}
 function release(){revision++;playIntent++;media.pause();media.removeAttribute('src');media.load();if(activeURL){urls.revokeObjectURL(activeURL);activeURL=null}}
 function select(index,{play=false}={}){
   if(closed||index<0||index>=items.length)return false;
   resumePending=false;
   if(index!==selected||!activeURL){
    release();selected=index;
    try{activeURL=urls.createObjectURL(items[index].file);media.src=activeURL;media.load()}catch(e){onMessage('Не удалось открыть выбранный файл. Можно выбрать другой.');activeURL=null;emit();return false}
   }
   emit();
   if(play)void start();
   return true;
 }
 function add(files){
  if(closed)return{added:0,rejected:0};
  let count=0,bad=0;
  for(const file of Array.from(files||[])){
   if(!accepted(file)){bad++;continue}
   items.push({id:nextId++,file,name:fileName(file),title:title(file)});count++;
  }
  if(count&&selected<0)select(0);
  else emit();
  if(count)onMessage('Добавлено: '+count+(bad?' · пропущено неподдерживаемых: '+bad:'')+'. Выбери трек или нажми «Играть».');
  else if(bad)onMessage('Не найдено доступных аудиофайлов. Выбери MP3, WAV, M4A, OGG или другой формат, поддерживаемый браузером.');
  return{added:count,rejected:bad};
 }
 async function start(){
  if(closed||selected<0||!activeURL)return false;
  resumePending=false;
  const expected=revision,intent=++playIntent;
  if(media.ended)seek(0);
  try{
   // Both calls are initiated before any await to preserve mobile user activation.
   const unlock=gain.activate(),playback=media.play();
   await Promise.all([unlock,playback]);
   if(expected!==revision||intent!==playIntent||closed||media.paused)return false;
   if(gain.available===false)onMessage('Воспроизведение открыто. Этот браузер регулирует громкость только системными кнопками.');
   else onMessage('Играет: '+items[selected].title);
   emit();return true;
  }catch(e){
   if(expected===revision&&intent===playIntent&&!closed){
    media.pause();
    if(e?.name!=='AbortError')onMessage((e?.name==='NotSupportedError'||media.error?.code===4)?'Формат не поддерживается этим браузером. Выбери другой трек.':'Не удалось начать воспроизведение. Нажми «Играть» ещё раз.');
    emit();
   }
   return false;
  }
 }
 function pause(){playIntent++;resumePending=false;media.pause();onMessage(selected>=0?'Пауза.':'Плейлист пуст.');emit()}
 function pauseForWalk(){if(nowPlaying()){playIntent++;resumePending=true;media.pause();onMessage('Музыка на паузе вместе с прогулкой.');emit()}}
 function resumeForWalk(){if(resumePending){resumePending=false;return start()}return Promise.resolve(false)}
 function seek(value){let d=duration();if(!d||selected<0)return false;try{media.currentTime=clamp(Number(value)||0,0,d);emit();return true}catch{return false}}
 function next(automatic=false){const play=automatic||nowPlaying();if(selected+1<items.length)return select(selected+1,{play});if(repeat&&items.length)return select(0,{play});if(automatic){resumePending=false;onMessage('Плейлист закончился.');emit()}return false}
 function previous(){if(selected<0)return false;if(position()>3)return seek(0);const play=nowPlaying();if(selected>0)return select(selected-1,{play});if(repeat&&items.length>1)return select(items.length-1,{play});return seek(0)}
 function remove(id){let i=items.findIndex(item=>item.id===id);if(i<0)return false;
  if(i===selected){release();items.splice(i,1);selected=-1;resumePending=false;if(items.length)select(Math.min(i,items.length-1));}
  else{items.splice(i,1);if(i<selected)selected--}
  onMessage(items.length?'Файл удалён из плейлиста.':'Плейлист пуст.');emit();return true;
 }
 function clear(){release();items=[];selected=-1;resumePending=false;onMessage('Плейлист пуст.');emit()}
 function setVolume(v){volume=clamp(Number(v)||0,0,1);gain.set(volume);emit()}
 function setRepeat(value){repeat=!!value;emit()}
 const listeners={loadedmetadata:emit,durationchange:emit,timeupdate:emit,play:emit,playing:emit,pause:emit,seeking:emit,seeked:emit,emptied:emit,ended:()=>next(true),error:()=>{if(media.error&&selected>=0){resumePending=false;onMessage('Этот аудиофайл не удалось прочитать. Выбери другой трек.');emit()}}};
 for(const [event,fn] of Object.entries(listeners))media.addEventListener(event,fn);
 function dispose(){if(closed)return;closed=true;for(const [event,fn] of Object.entries(listeners))media.removeEventListener(event,fn);release();items=[];selected=-1;gain.dispose()}
 gain.set(volume);
 return{state,add,select,start,pause,pauseForWalk,resumeForWalk,seek,next,previous,remove,clear,setVolume,setRepeat,dispose};
}
export function createPocketPlayer({doc=document,onOpen=()=>{},onClose=()=>{}}={}){
 const win=doc.defaultView,$=id=>doc.getElementById(id),storage=storeOf(win),dlg=$('pocket-player'),media=$('local-media');
 const seek=$('music-seek'),list=$('track-list'),add=$('add-music'),clear=$('clear-music'),play=$('music-play'),prev=$('music-prev'),next=$('music-next'),repeat=$('music-repeat'),files=$('music-files'),volumeControls=[$('music-volume'),$('music-volume-settings')],volumeOutputs=[$('music-volume-value'),$('music-volume-settings-value')];
 let previousFocus=null,signature='',seeking=false,restoring=false,choosing=false;
 const msg=t=>{$('music-status').textContent=t};
 function renderTracks(s){
  const sig=JSON.stringify([s.items.map(x=>[x.id,x.name]),s.index]);
  if(sig===signature)return;signature=sig;
  const focused=doc.activeElement?.closest?.('[data-track-id]'),focusId=focused?.dataset.trackId,role=focused?.dataset.trackRole;
  list.replaceChildren();
  s.items.forEach((item,i)=>{
   const li=doc.createElement('li');if(i===s.index)li.setAttribute('aria-current','true');
   const choose=doc.createElement('button');choose.type='button';choose.className='select-track';choose.dataset.trackId=String(item.id);choose.dataset.trackRole='select';
   choose.title=item.name;choose.setAttribute('aria-label','Воспроизвести '+item.name);
   const number=doc.createElement('span');number.className='track-nr';number.setAttribute('aria-hidden','true');number.textContent=String(i+1).padStart(2,'0');
   const name=doc.createElement('span');name.className='track-name';name.textContent=item.title;choose.append(number,name);
   choose.addEventListener('click',()=>controller.select(i,{play:true}));
   const remove=doc.createElement('button');remove.type='button';remove.className='remove-track';remove.dataset.trackId=String(item.id);remove.dataset.trackRole='remove';remove.setAttribute('aria-label','Удалить '+item.name+' из плейлиста');remove.title='Удалить из плейлиста';remove.textContent='×';remove.addEventListener('click',()=>controller.remove(item.id));
   li.append(choose,remove);list.append(li);
  });
  if(focusId&&dlg.open){const target=Array.from(list.querySelectorAll('[data-track-id]')).find(x=>x.dataset.trackId===focusId&&x.dataset.trackRole===role);(target||list.querySelector('.select-track')||add).focus({preventScroll:true})}
 }
 function render(s){
  renderTracks(s);
  $('track-title').textContent=s.track||'Нет файлов';
  $('playlist-total').textContent=String(s.items.length);
  $('player-mode').textContent=s.playing?'PLAY':s.index>=0?'PAUSE':'STOP';
  $('player-count').textContent=String(s.index+1).padStart(2,'0')+' / '+String(s.items.length).padStart(2,'0');
  play.disabled=s.index<0;prev.disabled=s.index<0||(!s.repeat&&s.index===0&&s.time<=3);next.disabled=s.index<0||(!s.repeat&&s.index===s.items.length-1);
  clear.disabled=s.items.length===0;repeat.checked=s.repeat;
  play.setAttribute('aria-label',s.playing?'Пауза музыки':'Воспроизвести');play.title=s.playing?'Пауза':'Воспроизвести';
  $('music-play-text').textContent=s.playing?'Пауза':'Играть';$('music-play-shape').setAttribute('d',s.playing?'M9 5v14M15 5v14':'m9 5 11 7-11 7V5Z');
  const indicator=$('player-indicator');indicator.hidden=!s.playing;
  $('player-hud').setAttribute('aria-label',s.playing?'Плеер, музыка играет (L)':'Плеер (L)');
  seek.disabled=!s.duration;seek.max=String(s.duration||1);
  if(!seeking)seek.value=String(Math.min(s.time,s.duration||1));
  const shown=seeking?Number(seek.value):s.time;
  $('music-elapsed').value=clock(shown);$('music-elapsed').textContent=clock(shown);
  $('music-duration').value=s.duration?clock(s.duration):'—:—';$('music-duration').textContent=s.duration?clock(s.duration):'—:—';
  seek.setAttribute('aria-valuetext',clock(shown)+' из '+(s.duration?clock(s.duration):'неизвестной длительности'));
  const v=Math.round(s.volume*100);
  volumeControls.forEach((x,i)=>{x.value=String(v);x.setAttribute('aria-valuetext',v+' процентов');volumeOutputs[i].value=v+'%';volumeOutputs[i].textContent=v+'%'});
 }
 const controller=createLocalPlaylist({media,urls:win.URL,gain:createMusicGain(media,{contextFactory:()=>{const AC=win.AudioContext||win.webkitAudioContext;return AC?new AC({latencyHint:'playback'}):null}}),onState:render,onMessage:msg});
 controller.setVolume(readAudioPrefs(storage).music/100);
 volumeControls.forEach(x=>x.addEventListener('input',()=>{const v=percent(x.value,45);persistAudioPref(storage,'music',v);controller.setVolume(v/100)}));
 add.addEventListener('click',()=>{choosing=true;try{files.click()}catch{choosing=false;msg('Не удалось открыть выбор файлов.')}});
 files.addEventListener('change',()=>{choosing=false;controller.add(files.files);files.value=''});
 files.addEventListener('cancel',()=>{choosing=false});
 win.addEventListener('focus',()=>{if(choosing)win.setTimeout(()=>{choosing=false},1000)});
 clear.addEventListener('click',()=>{controller.clear();add.focus()});
 play.addEventListener('click',()=>{if(controller.state().playing)controller.pause();else void controller.start()});
 prev.addEventListener('click',()=>controller.previous());next.addEventListener('click',()=>controller.next());
 repeat.addEventListener('change',()=>controller.setRepeat(repeat.checked));
 seek.addEventListener('pointerdown',()=>{seeking=true});
 seek.addEventListener('input',()=>{const t=Number(seek.value);$('music-elapsed').value=clock(t);$('music-elapsed').textContent=clock(t);seek.setAttribute('aria-valuetext',clock(t)+' из '+clock(controller.state().duration));controller.seek(t)});
 for(const e of ['change','pointerup','pointercancel','blur'])seek.addEventListener(e,()=>{seeking=false;render(controller.state())});
 function open(){if(dlg.open)return true;previousFocus=doc.activeElement;onOpen();dlg.showModal();(controller.state().items.length?play:add).focus({preventScroll:true});return true}
 function restore(){if(restoring)return;restoring=true;if(previousFocus?.isConnected&&previousFocus.getClientRects().length)previousFocus.focus({preventScroll:true});onClose();previousFocus=null;restoring=false}
 function close(){if(!dlg.open)return false;dlg.close();restore();return true}
 $('player-close').addEventListener('click',close);
 dlg.addEventListener('cancel',e=>{e.preventDefault();e.stopPropagation();close()});
 dlg.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close()}});
 dlg.addEventListener('click',e=>{if(e.target!==dlg)return;const b=dlg.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)close()});
 dlg.addEventListener('close',()=>{if(previousFocus)restore()});
 win.addEventListener('pagehide',e=>{controller.pauseForWalk();if(!e.persisted)controller.dispose()});
 return{open,close,get isOpen(){return dlg.open},get isChoosingFiles(){return choosing},pauseForWalk:controller.pauseForWalk,resumeForWalk:controller.resumeForWalk,state:controller.state};
}
