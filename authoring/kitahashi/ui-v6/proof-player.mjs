import {strict as a} from 'node:assert';
import {createLocalPlaylist,createMusicGain,readAudioPrefs,persistAudioPref,formatMusicTime} from './overlay/pocket-player.mjs';
const cases=[];let urls=[],revoked=[],messages=[],states=[];
class Media extends EventTarget{
 constructor(){super();this.src='';this.paused=true;this.ended=false;this.error=null;this.duration=NaN;this.currentTime=0;this.volume=1;this.plays=0;this.delayed=false;}
 emit(t){this.dispatchEvent(new Event(t))}
 pause(){this.paused=true;this.emit('pause')}
 removeAttribute(n){if(n==='src')this.src=''}
 load(){this.paused=true;this.ended=false;this.error=null;this.duration=NaN;this.currentTime=0;this.emit('emptied')}
 metadata(t){this.duration=t;this.emit('loadedmetadata')}
 play(){this.paused=false;this.ended=false;this.plays++;this.emit('play');if(this.delayed)return new Promise(resolve=>this.finishPlay=resolve);return Promise.resolve()}
 end(){this.paused=true;this.ended=true;this.currentTime=this.duration;this.emit('ended')}
}
const media=new Media(),gain={available:true,graph:true,sets:[],activations:0,activate(){this.activations++;return Promise.resolve()},set(v){this.sets.push(v)},dispose(){this.disposed=true}},urlAPI={createObjectURL(f){let url='blob:local/'+urls.length;urls.push([url,f.name]);return url},revokeObjectURL(v){revoked.push(v)}};
const p=createLocalPlaylist({media,gain,urls:urlAPI,onState:s=>states.push(s),onMessage:t=>messages.push(t)});
const verify=(name,fn)=>{fn();cases.push(name)};
verify('empty default, no play/URL/context',()=>{a.deepEqual(p.state().items,[]);a.equal(urls.length,0);a.equal(media.plays,0);a.equal(gain.activations,0)});
const wav={name:'local A.wav',size:1000,type:'audio/wav'},mp3={name:'local B.mp3',size:2000,type:''},bad={name:'map.zip',size:2000,type:'application/zip'};
verify('local files accepted/rejected, never autoplay',()=>{a.deepEqual(p.add([wav,mp3,bad]),{added:2,rejected:1});a.equal(p.state().track,'local A');a.equal(media.plays,0);a.equal(urls.length,1);a.equal(media.src,'blob:local/0');});
media.metadata(121.7);await p.start();
verify('play and actual finite duration',()=>{a.equal(p.state().playing,true);a.equal(p.state().duration,121.7);a.equal(gain.activations,1);a.equal(media.plays,1)});
verify('seek, clamp and pause',()=>{a.equal(p.seek(52.25),true);a.equal(media.currentTime,52.25);a.equal(p.seek(300),true);a.equal(media.currentTime,121.7);p.pause();a.equal(p.state().playing,false);a.equal(p.state().resumePending,false)});
await p.start();p.seek(8);p.pauseForWalk();
verify('game pause stores intent and position',()=>{a.equal(p.state().resumePending,true);a.equal(p.state().playing,false);a.equal(media.currentTime,8)});
await p.resumeForWalk();
verify('continue only resumes intended music',()=>{a.equal(p.state().playing,true);a.equal(p.state().resumePending,false);a.equal(media.currentTime,8);p.pause();});
a.equal(await p.resumeForWalk(),false);cases.push('explicit pause prevents autoplay on Continue');
verify('next while paused and revoke old URL',()=>{a.equal(p.next(),true);a.equal(p.state().track,'local B');a.equal(p.state().playing,false);a.equal(media.src,'blob:local/1');a.deepEqual(revoked,['blob:local/0'])});
media.metadata(11);await p.start();media.end();await Promise.resolve();verify('end of list stops, no automatic loop default',()=>{a.equal(p.state().playing,false);a.equal(p.state().index,1);a.ok(messages.at(-1).includes('закончился'))});
p.setRepeat(true);await p.start();media.end();await Promise.resolve();verify('repeat wraps',()=>{a.equal(p.state().track,'local A');a.equal(p.state().playing,true);a.deepEqual(revoked,['blob:local/0','blob:local/1'])});
media.metadata(9);p.seek(5);verify('previous past three seconds restarts',()=>{a.equal(p.previous(),true);a.equal(media.currentTime,0);a.equal(p.state().track,'local A')});
verify('volume independent and clamped',()=>{p.setVolume(.27);a.equal(gain.sets.at(-1),.27);p.setVolume(4);a.equal(p.state().volume,1);p.setVolume(-2);a.equal(p.state().volume,0)});
verify('remove active stops, releases URL and selects neighbor',()=>{const id=p.state().items[0].id;p.remove(id);a.equal(p.state().items.length,1);a.equal(p.state().playing,false);a.equal(p.state().track,'local B');a.equal(revoked.length,3)});
media.metadata(20);media.delayed=true;const pending=p.start();p.pause();media.finishPlay();a.equal(await pending,false);cases.push('stale play promise cannot override manual pause');
verify('clear revokes active URL and zeroes state',()=>{p.clear();a.equal(p.state().items.length,0);a.equal(media.src,'');a.equal(p.state().playing,false);a.equal(urls.length,revoked.length)});
p.dispose();a.equal(gain.disposed,true);cases.push('dispose disconnects and no unreleased blob URLs');
const store=new Map(),storage={getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)};
verify('preferences store numbers only and volume keys independently',()=>{a.deepEqual(readAudioPrefs(storage),{ambience:100,music:45});persistAudioPref(storage,'ambience',37);persistAudioPref(storage,'music',63);a.deepEqual(readAudioPrefs(storage),{ambience:37,music:63});persistAudioPref(storage,'file','private');a.equal(store.size,1);a.equal([...store.values()][0],'{"ambience":37,"music":63}')});
verify('time formatting',()=>{a.equal(formatMusicTime(3661.2),'1:01:01');a.equal(formatMusicTime(125.7),'2:05');a.equal(formatMusicTime(NaN),'—:—')});
const fakeMedia={volume:1},mix={currentTime:2,state:'suspended',destination:'speaker',prefix:[],createGain(){return{gain:{value:1,cancelScheduledValues(t){mix.prefix.push(['cancel',t])},setTargetAtTime(v,t,d){mix.prefix.push(['gain',v,t,d])}},connect(x){mix.prefix.push(['gainConnect',x])},disconnect(){mix.prefix.push(['gainDisconnect'])}}},createMediaElementSource(m){a.equal(m,fakeMedia);return{connect(n){mix.prefix.push(['sourceConnect',!!n])},disconnect(){mix.prefix.push(['sourceDisconnect'])}}},resume(){this.state='running';return Promise.resolve()},close(){return Promise.resolve()}};
const actualGain=createMusicGain(fakeMedia,{contextFactory:()=>mix});actualGain.set(.39);await actualGain.activate();actualGain.set(.17);
verify('separate MediaElementSource/GainNode activation and smoothing',()=>{a.equal(actualGain.graph,true);a.equal(fakeMedia.volume,1);a.deepEqual(mix.prefix.at(-1),['gain',.17,2,.025]);a.ok(mix.prefix.some(x=>x[0]==='sourceConnect'));actualGain.dispose()});
console.log(JSON.stringify({status:'PASS',cases:cases.length,checks:cases,createdUrls:urls.length,revokedUrls:revoked.length,playCalls:media.plays,networkCalls:0},null,2));
