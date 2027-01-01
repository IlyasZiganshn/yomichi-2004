"""Exact ordinary Yomichi V6 full-public-map desktop endurance + portrait touch.
All movement, look, UI, E/P and file picker via trusted browser control.
No QA query, direct player writes, teleports, forced clocks, collision bypass,
audio uploads, synthetic gameplay or hidden diagnostic poses.
Pass here = tested gameplay, not universal visual acceptance; review actual
photo/contact sheet and separate exact geometry/UV gates before release.
"""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlsplit
import argparse,threading,time,json,math,os,sys,traceback,hashlib,wave,array,tempfile
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat,ImageDraw
from walk_nav import Navigator
from trusted_pointer_pitch import TrustedPitch,camera_pitch,camera_yaw,angular_delta,EVENT_WITNESS
P=argparse.ArgumentParser();P.add_argument('root',type=Path);P.add_argument('out',type=Path);P.add_argument('route',type=Path);P.add_argument('--browser',default=os.environ.get('YOMI_TEST_CHROMIUM') or ('/tmp/chromium' if Path('/tmp/chromium').exists() else None));P.add_argument('--url');P.add_argument('--expect-manifest');P.add_argument('--seconds',type=float,default=600);P.add_argument('--visibility',type=Path);P.add_argument('--mode',choices=['both','desktop','mobile'],default='both');P.add_argument('--w',type=int,default=720);P.add_argument('--h',type=int,default=480);P.add_argument('--risk-limit',type=int,default=0);P.add_argument('--matched-reference',type=Path,help='Previous immutable actual ordinary report, same exact world and scene; compare native ordinary views at prior actual eye');P.add_argument('--kosen-context',action='store_true',help='Additional safe actual west-side Kosen context view from public street, not a claim of entering the hall');P.add_argument('--matched-label',action='append',help='Restrict matched high-resolution actual ordinary views to named labels; default all three');P.add_argument('--prior-exact-train-report',type=Path,help='Optional prior actual complete train witness on byte-identical world/control assets; current ordinary tour must still physically cross but need not force a second live train wait');P.add_argument('--prior-exact-train-root',type=Path,help='Previous immutable runtime root for verifying the sole contact atlas pointer change in actual placement JSON');P.add_argument('--reuse-exact-prior-material-close',action='store_true',help='Reuse five prior real close photographs only when exact old/new manifests differ solely in defined contact field/ref files; still perform complete current public route');a=P.parse_args()
root=a.root.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True);sha=lambda b:hashlib.sha256(b).hexdigest();world=json.load(open(root/'world.json'));route=json.load(open(a.route));assert route['staticallyConnected'] and len(route['route'])>=74,route.get('blockedGoals');assert route.get('worldSha256',sha((root/'world.json').read_bytes()))==sha((root/'world.json').read_bytes())
placementDoc=json.load(open(root/'imports/placements.json'));forbidden=[x['id']for x in placementDoc['models']if x['id'] in ('resident','photographer','aki-photographer','kana-resident') or x.get('url','').startswith('residents/')];assert not forbidden,('unexpected placed people models',forbidden)
R={'kind':'V6 exact no-actor public full-map ordinary desktop walk and 390x844 touch','passed':False,'physicalIPhoneSafariTested':False,'allVisualDefectsProvenAbsent':False,'visualReviewRequired':True,'privateDiagnosticRooms':route.get('nonpublicDiagnosticRooms',[]),'upperDiagnosticOnly':route.get('upperDiagnosticOnly',[]),'manifestExpected':a.expect_manifest,'files':{},'cases':{},'events':[],'photos':[]};t0=time.monotonic()
W=['index.html','main.js','render.js','imports-render.mjs','imports-gltf.mjs','kitahashi.mjs','world.json','scene.bin.gz','imports/placements.json','touch-hud.mjs','walking.js','walk-motion.mjs','pocket-player.mjs','crossing.js','crossing-render.js','audio/game-audio.js','audio/street-interactions.js','garden-ground.mjs','lighting-profile.json','lighting-profile.mjs','lighting-ui.mjs','manifest.sha256.json','town-field.mjs','optical-module.js','surface-field.bin.gz','native-static-solar.json','imports/contact-atlas.json','imports/contact-atlas.bin.gz']
OPTICAL_HTTP_CRITICAL={'surface-field.bin.gz','imports/contact-atlas.bin.gz','imports/contact-atlas.json','native-static-solar.json','town-field.mjs','optical-module.js','lighting-profile.mjs'}
for n in W:
 if (root/n).is_file():R['files'][n]=sha((root/n).read_bytes())
if not a.expect_manifest:assert 'manifest.sha256.json'in R['files'],'Final exact manifest required'
else:assert R['files'].get('manifest.sha256.json')==a.expect_manifest
MATCH={};priorTrain=None
if a.prior_exact_train_report:
 tr=json.load(open(a.prior_exact_train_report));d=tr['cases']['desktop'];keys=['world.json','scene.bin.gz','crossing.js','crossing-render.js','main.js','walk-motion.mjs','audio/game-audio.js']
 assert tr['passed'] and d['passed'] and d['railGatePass'] and d['crossingAfterOpening'] and d['endurance']['rendered']>=600,'prior exact train witness must be completed PASS, not a partial or diagnostic report'
 assert all(tr['files'].get(n) and tr['files'][n]==R['files'].get(n) for n in keys),('prior train evidence does not bind to unchanged source',[(n,tr['files'].get(n),R['files'].get(n))for n in keys if tr['files'].get(n)!=R['files'].get(n)])
 oldPlacementSHA=tr['files']['imports/placements.json'];newPlacementSHA=R['files']['imports/placements.json'];placementBinding={'oldSHA256':oldPlacementSHA,'newSHA256':newPlacementSHA,'byteIdentical':oldPlacementSHA==newPlacementSHA}
 if oldPlacementSHA!=newPlacementSHA:
  assert a.prior_exact_train_root and sha((a.prior_exact_train_root/'imports/placements.json').read_bytes())==oldPlacementSHA,'changed placement catalog requires exact prior source root and recorded prior SHA'
  oldP=json.load(open(a.prior_exact_train_root/'imports/placements.json'));newP=json.load(open(root/'imports/placements.json'));oldAtlas=oldP['contactAtlas'].pop('sha256');newAtlas=newP['contactAtlas'].pop('sha256');assert oldP==newP and oldAtlas!=newAtlas,'only the contactAtlas.sha256 reference may differ'
  assert oldAtlas==tr['files']['imports/contact-atlas.json'] and newAtlas==R['files']['imports/contact-atlas.json'],'contact references must bind to exact previous/current recorded source fields';placementBinding.update({'parsedDeepEqualAfterRemovingOnlyContactAtlasSHA256':True,'previousContactAtlasSHA256':oldAtlas,'currentContactAtlasSHA256':newAtlas})
 trp=next(x for x in tr['photos']if x['file']=='desktop-visible-train-at-road.png');assert trp['trustedNativeP'] and sha((a.prior_exact_train_report.parent/trp['file']).read_bytes())==trp['sha256']
 priorTrain={'priorManifest':tr['manifestExpected'],'priorRawReportSHA256':sha(a.prior_exact_train_report.read_bytes()),'priorActualVisibleNativeTrainPhotoSHA256':trp['sha256'],'priorActualRailGatePass':True,'priorActualCrossingAfterOpening':True,'byteIdenticalAssetSHA256':{n:R['files'][n]for n in keys},'placementBinding':placementBinding,'scope':'Prior complete actual train blocking and native wagon photograph evidence, not a fresh train claim. Current ordinary candidate must traverse legal live crossing.'};R['priorExactTrainReceipt']=priorTrain
priorClose=None
if a.reuse_exact_prior_material_close:
 assert priorTrain and a.prior_exact_train_root,'close evidence reuse requires prior whole ordinary PASS and immutable runtime root'
 a0=a.prior_exact_train_root/'manifest.sha256.json';a1=root/'manifest.sha256.json';assert sha(a0.read_bytes())==tr['manifestExpected'] and sha(a1.read_bytes())==R['files']['manifest.sha256.json'];m0=json.load(open(a0));m1=json.load(open(a1));f0=m0.pop('files');f1=m1.pop('files');assert m0==m1
 dif={k for k in set(f0)|set(f1) if f0.get(k)!=f1.get(k)};allow={'imports/contact-atlas.bin.gz','imports/placements.json','lighting-profile.mjs','imports/contact-atlas.json'};assert dif==allow,('not exact four-file contact-only revision',sorted(dif))
 close0=d['uvCloseViews'];assert len(close0)==5 and all(x['framedWithin30Deg']for x in close0);photos=[]
 for z in close0:
  rec=next(x for x in tr['photos']if x['file']==z['photo']);assert rec['trustedNativeP'] and sha((a.prior_exact_train_report.parent/rec['file']).read_bytes())==rec['sha256'];photos.append({'label':z['label'],'actualPriorNativePhotoSHA256':rec['sha256'],'actualPriorTargetAngleRad':z['actualTargetAngleRad'],'actualPriorFile':rec['file']})
 priorClose={'priorManifest':tr['manifestExpected'],'currentManifest':R['files']['manifest.sha256.json'],'priorRawReportSHA256':priorTrain['priorRawReportSHA256'],'manifestFilesChanged':sorted(dif),'allOtherManifestFilesExactlyEqual':True,'actualPriorClosePhotographs':photos,'scope':'Prior actual five close material photos, not re-captured in new contact-only revision. All public current ordinary route views and targeted Komatsu still actually captured.'};R['priorExactMaterialCloseReceipt']=priorClose
if a.matched_reference:
 prior=json.load(open(a.matched_reference));assert all(prior['files'][n]==R['files'][n]for n in ('world.json','scene.bin.gz')),'matched camera reference must have exact same physical world/scene'
 files={'Komatsu open shop':'desktop-15-Komatsu-open-shop.png','Moriyama service room':'desktop-20-Moriyama-service-room.png','Hoshino actual public counter':'desktop-33-Hoshino-actual-public-counter.png'}
 if a.matched_label:
  assert set(a.matched_label)<=set(files),('unknown actual matched label',a.matched_label);files={k:v for k,v in files.items()if k in a.matched_label}
 for label,n in files.items():
  old=next(x for x in prior['photos']if x['file']==n);st=old['actualBefore'];oldFile=a.matched_reference.parent/n;assert sha(oldFile.read_bytes())==old['sha256']
  MATCH[label]={'previousFile':n,'previousPhotoSHA256':old['sha256'],'previousNativeP':old['trustedNativeP'],'previousViewport':old['size'],'playerXZ':[st['x'],st['z']],'actualEyeXYZ':st['eye'],'actualFW':st['fw'],'yaw':camera_yaw(st),'pitch':camera_pitch(st)}
 R['matchedVisualReference']={'previousManifest':prior['manifestExpected'],'previousRawReportSHA256':sha(a.matched_reference.read_bytes()),'sameExactGeometry':True,'requiredViews':MATCH,'ordinaryHighViewport':[720,480],'ordinaryPrimaryViewport':[a.w,a.h],'scope':'Real walk to prior actual eye, native pen/touch camera feedback, normal user-visible viewport resize + real render/meter settling. No hidden pose or exposure override. Actual live screenshot and native P. Approximate matched ordinary coordinates/angles reported, manual review mandatory.'}
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start();url=a.url or f'http://127.0.0.1:{s.server_port}/';assert '?' not in url and '#'not in url
def save():R['wallSeconds']=round(time.monotonic()-t0,3);(out/'report.json').write_text(json.dumps(R,ensure_ascii=False,indent=2))
def resources():
 try:
  m=dict((x.split(':',1)[0],x.split(':',1)[1].strip())for x in Path('/proc/meminfo').read_text().splitlines()if ':'in x)
  return {'t':round(time.monotonic()-t0,3),'availableMiB':round(int(m['MemAvailable'].split()[0])/1024,1),'cpuCount':os.cpu_count(),'loadAverage':Path('/proc/loadavg').read_text().strip()}
 except Exception as e:return {'t':round(time.monotonic()-t0,3),'error':str(e)}
def ev(name,detail=None):
 R['events'].append({'name':name,'t':round(time.monotonic()-t0,3),'detail':detail});rs=R.setdefault('systemResources',[])
 if not rs or time.monotonic()-t0-rs[-1]['t']>25:rs.append(resources())
 print(name,str(detail)[:450],flush=True);save()
OBS="""(()=>{let ctx=WebGL2RenderingContext.prototype,L=new WeakMap,get=ctx.getUniformLocation,p3=ctx.uniform3fv;
let W=window.__fieldWitness={p:null,f:null,seq:0,lastSeq:-1,frameCount:0,renderedS:0,unclampedS:0,worstGap:0,movingWorstGap:0,longGaps:[],lastT:null,lastPos:null,distance:0,lo:[1e6,1e6],hi:[-1e6,-1e6],lost:0,input:[],trail:[],cameraSamples:[],blobCreated:[],blobRevoked:[]};
ctx.getUniformLocation=function(prog,n){let l=get.apply(this,arguments);if(l&&(n==='eye'||n==='fw'))L.set(l,n);return l};ctx.uniform3fv=function(l,v){let n=L.get(l);if(n==='eye')W.p=[v[0],v[1],v[2]];if(n==='fw'){W.f=[v[0],v[1],v[2]];W.seq++}return p3.apply(this,arguments)};
for(const k of ['click','keydown','keyup','pointerdown','pointerup','pointermove','touchstart','touchend','touchmove','mousemove','change'])document.addEventListener(k,e=>{if(!e.repeat)W.input.push([e.type,e.isTrusted,e.code||e.target?.id||e.target?.tagName||'',e.pointerType||''])},true);
document.addEventListener('webglcontextlost',()=>W.lost++,true);
let c=URL.createObjectURL,r=URL.revokeObjectURL;URL.createObjectURL=function(b){let x=c.call(URL,b);if(b instanceof File)W.blobCreated.push([x,b.name,b.size]);return x};URL.revokeObjectURL=function(u){W.blobRevoked.push(String(u));return r.call(URL,u)};
function sample(t){let active=document.visibilityState==='visible'&&document.querySelector('#cover')?.hidden===true&&!document.querySelector('dialog[open]');let a=window.__audioRead?.();if(active&&a?.player&&W.f&&W.seq!==W.lastSeq){W.lastSeq=W.seq;let q=a.player;
 if(W.lastT!==null){let dt=(t-W.lastT)/1000;W.unclampedS+=dt;W.renderedS+=Math.min(dt,2);W.worstGap=Math.max(W.worstGap,dt);let d=Math.hypot(q.x-W.lastPos[0],q.z-W.lastPos[1]);W.distance+=d;if(d>0.03){W.trail.push([q.x,q.z,t]);W.movingWorstGap=Math.max(W.movingWorstGap,dt)}if(dt>2)W.longGaps.push({seconds:dt,movedM:d,x:q.x,z:q.z,t});}
 W.lastT=t;W.lastPos=[q.x,q.z];W.lo=[Math.min(W.lo[0],q.x),Math.min(W.lo[1],q.z)];W.hi=[Math.max(W.hi[0],q.x),Math.max(W.hi[1],q.z)];W.frameCount++;if(W.cameraSamples.length<6000&&W.p)W.cameraSamples.push([q.x,q.y,q.z,W.p[0],W.p[1],W.p[2],t]);}
 else if(!active){W.lastT=null;W.lastPos=null}requestAnimationFrame(sample);}requestAnimationFrame(sample);
})()"""
# Only an ephemeral non-musical diagnostic tone for verifying actual local File playback.
tmp=tempfile.TemporaryDirectory(prefix='yomichi-field-audio-');tone=Path(tmp.name)/'diagnostic-reference.wav'
sr=8000;n=sr*90
with wave.open(str(tone),'wb')as f:f.setparams((1,2,sr,0,'NONE','not compressed'));f.writeframes(array.array('h',(int(1000*math.sin(2*math.pi*417*i/sr)*min(1,i/(sr*.02),(n-i)/(sr*.02)))for i in range(n))).tobytes())
def add_context(b,mobile=False):
 ctx=b.new_context(viewport={'width':390 if mobile else a.w,'height':844 if mobile else a.h},device_scale_factor=1,is_mobile=mobile,has_touch=mobile,accept_downloads=True);ctx.add_init_script(OBS);ctx.add_init_script(EVENT_WITNESS);p=ctx.new_page();p.set_default_timeout(30000)
 q={'http':[],'requests':[],'bad':[],'failed':[],'jsErrors':[],'consoleErrors':[],'consoleWarnings':[],'navigation':[],'moduleBytes':{},'downloads':[],'goals':[],'actions':[],'errors':[],'passed':False};R['cases']['mobile'if mobile else 'desktop']=q
 observed={}
 p.on('pageerror',lambda e:q['jsErrors'].append(str(e)));p.on('requestfailed',lambda x:q['failed'].append([x.url,x.failure]));p.on('request',lambda x:q['requests'].append([x.method,x.url]));p.on('download',lambda x:q['downloads'].append(x.suggested_filename))
 p.on('console',lambda c:q['consoleErrors'].append(c.text) if c.type=='error'else q['consoleWarnings'].append(c.text[:350])if c.type=='warning'and len(q['consoleWarnings'])<60 else None)
 p.on('framenavigated',lambda f:q['navigation'].append(f.url)if f==p.main_frame else None)
 def resp(x):
  q['http'].append([x.status,x.url]);
  if x.status>=400:q['bad'].append([x.status,x.url])
  path=urlsplit(x.url).path
  for name in R['files']:
   if (name.endswith(('.js','.mjs','.json')) or name=='index.html' or name in OPTICAL_HTTP_CRITICAL) and (path.endswith('/'+name)or(name=='index.html'and path.endswith('/'))):observed[name]=x
 p.on('response',resp)
 loadStart=time.monotonic();p.goto(url,wait_until='domcontentloaded',timeout=90000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=240000);q['readySeconds']=round(time.monotonic()-loadStart,3);assert p.evaluate('!window.YomichiQA');assert p.url==url
 # Import and call only the already loaded public audio status observer; write
 # no simulation/player state, inputs, rendering uniforms or game clocks.
 p.evaluate("async()=>{const m=await import(new URL('audio/game-audio.js',location.href));window.__audioRead=m.statusAudio}")
 q['manifestSha']=p.evaluate("async()=>{let r=await fetch('manifest.sha256.json',{cache:'no-store'});if(!r.ok)throw Error(r.status);let x=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());return Array.from(new Uint8Array(x),i=>i.toString(16).padStart(2,'0')).join('')}")
 assert q['manifestSha']==(a.expect_manifest or R['files']['manifest.sha256.json'])
 for name,x in list(observed.items()):
  h=sha(x.body());assert h==R['files'][name],('HTTP delivered different bytes',name,h,R['files'][name]);q['moduleBytes'][name]={'sha256':h,'status':x.status}
 required=['main.js','render.js','imports-render.mjs','imports-gltf.mjs','touch-hud.mjs','walk-motion.mjs','pocket-player.mjs','crossing.js','audio/game-audio.js']+sorted(OPTICAL_HTTP_CRITICAL.intersection(R['files']))
 q['verifiedOpticalHttpBytes']={n:q['moduleBytes'].get(n)for n in sorted(OPTICAL_HTTP_CRITICAL.intersection(R['files']))}
 assert all(n in q['moduleBytes']for n in required),('missing actual HTTP module',[n for n in required if n not in q['moduleBytes']])
 return ctx,p,q
def state(p):return p.evaluate("()=>{let a=__audioRead(),q=a.player,w=__fieldWitness;return {x:q.x,y:q.y,z:q.z,yaw:q.yaw,room:a.room,crossing:a.crossing,action:document.querySelector('#use').hidden?null:document.querySelector('#use').textContent,playing:document.querySelector('#cover').hidden,rendered:w.renderedS,unclamped:w.unclampedS,frames:w.frameCount,distance:w.distance,worstGap:w.worstGap,movingWorstGap:w.movingWorstGap,longGaps:w.longGaps,eye:w.p,fw:w.f,seq:w.seq,lo:w.lo,hi:w.hi,lost:w.lost,visibility:document.visibilityState}}")
def media(p):return p.evaluate("()=>{let x=document.querySelector('#local-media');return {paused:x.paused,t:x.currentTime,duration:x.duration||null,src:x.currentSrc||x.getAttribute('src')||null,items:document.querySelectorAll('#track-list li').length,open:document.querySelector('#pocket-player').open}}")
def take(p,q,label,trigger=None,hold=None,photo=True):
 name=''.join(c if c.isalnum()or c in '-_'else '-'for c in label)[:105];q0=state(p);dst=out/(name+'.png')
 if photo:
  with p.expect_download(timeout=75000)as d:(trigger or (lambda:p.keyboard.press('p')))()
  d.value.save_as(str(dst))
 else:p.screenshot(path=str(dst),timeout=60000,animations='disabled')
 im=Image.open(dst).convert('RGB');std=ImageStat.Stat(im.resize((48,32))).stddev;assert max(std)>5,('blank frame',label);row={'label':label,'file':dst.name,'size':im.size,'sha256':sha(dst.read_bytes()),'actualBefore':q0,'actualAfter':state(p),'trustedNativeP':photo,'rgbStd':std};R['photos'].append(row);save();return row
def local_player_before_walk(p,q,touch=False):
 tap=(lambda s:p.locator(s).tap()) if touch else (lambda s:p.locator(s).click())
 assert media(p)['paused'] and media(p)['src'] is None
 tap('#player-cover')
 with p.expect_file_chooser(timeout=30000)as chooser:tap('#add-music')
 chooser.value.set_files(str(tone));p.wait_for_function("document.querySelectorAll('#track-list li').length===1");assert media(p)['paused']
 tap('#music-play');p.wait_for_function("!document.querySelector('#local-media').paused&&document.querySelector('#local-media').currentTime>.2",timeout=40000)
 q['localFilePlayback']=media(p);assert q['localFilePlayback']['src'].startswith('blob:') and q['localFilePlayback']['duration']>89
 tap('#player-close') if touch else p.keyboard.press('Escape')
def classify_actual_inputs(w,q):
 # DOM's own hidden input.click() is generated by the tested app after the
 # actual trusted visible Add button. It is not an external synthetic input.
 # Admit exactly this source-proven chronological sequence only, never a
 # gameplay key, pointer movement, other UI action or untrusted change.
 events=w['input'];src=(root/'pocket-player.mjs').read_text();anchor="add.addEventListener('click',()=>{choosing=true;try{files.click()}";sourceOK=src.count(anchor)==1 and "files=$('music-files')" in src and q['moduleBytes'].get('pocket-player.mjs',{}).get('sha256')==R['files'].get('pocket-player.mjs')
 local=q.get('localFilePlayback',{});created=w['blobCreated'];actualLocal=any(x[0]==local.get('src') and x[1]=='diagnostic-reference.wav'and x[2]>1000 for x in created) and not local.get('paused',True) and (local.get('duration') or 0)>89
 allowed=[];bad=[]
 for i,e in enumerate(events):
  if e[1]:continue
  before=events[i-1]if i>0 else [];after=events[i+1]if i+1<len(events)else []
  exact=e[:4]==['click',False,'music-files',''] and before[:3]==['click',True,'add-music'] and after[:3]==['change',True,'music-files']
  if sourceOK and actualLocal and exact:allowed.append({'index':i,'appGeneratedEvent':e,'immediatelyPrecedingTrustedButton':before,'immediatelyFollowingTrustedFileChange':after,'source':'exact delivered pocket-player.mjs invokes input.files.click() on trusted add button, actual selected local file played'})
  else:bad.append({'index':i,'event':e,'preceding':before,'following':after})
 return {'rawEventCount':len(events),'rawAllTrusted':bool(events)and all(e[1]for e in events),'sourceProofExact':sourceOK,'actualLocalFilePlaybackProven':actualLocal,'knownAppDelegatedInputClicks':allowed,'unexpectedUntrustedInputs':bad,'allExternalGameplayAndUIInputsTrusted':bool(events)and not bad and len(allowed)<=1,'note':'Raw input list unchanged. Only one app-internal delegated click may be excluded; no untrusted gameplay event or user simulation excluded.'}
def finalize(p,q):
 q['actualRenderer']=p.evaluate("()=>{let g=document.querySelector('canvas').getContext('webgl2'),d=g.getExtension('WEBGL_debug_renderer_info');return {renderer:d?g.getParameter(d.UNMASKED_RENDERER_WEBGL):'undisclosed',glError:g.getError(),contextLost:g.isContextLost()}}")
 w=p.evaluate("()=>({input:__fieldWitness.input,trail:__fieldWitness.trail,cameraSamples:__fieldWitness.cameraSamples,blobCreated:__fieldWitness.blobCreated,blobRevoked:__fieldWitness.blobRevoked})")
 cs=w['cameraSamples'];moving=[];still=[]
 for x,y in zip(cs,cs[1:]):
  d=math.hypot(y[0]-x[0],y[2]-x[2]);delta=[y[k+3]-y[k]for k in range(3)]
  if math.sqrt(sum(x*x for x in delta))<.22:
   (moving if d>.025 else still).append(abs(delta[1]))
 q['integratedCameraWitness']={'movingSamples':len(moving),'stillSamples':len(still),'movingVerticalDeltaMaxM':max(moving)if moving else None,'stillMedianVerticalDeltaM':sorted(still)[len(still)//2]if still else None,'source':'actual WebGL main eye uniform vs public audio player; reflection camera >.22m away excluded'}
 q['headBobIntegratedPass']=bool(moving and max(moving)>.002) if q.get('headBobEnabled') else None
 q['witness']={k:v for k,v in w.items()if k not in ('trail','cameraSamples')};tag='mobile'if p.viewport_size['width']==390 else 'desktop';(out/(tag+'-actual-trail.json')).write_text(json.dumps(w['trail'],separators=(',',':')));(out/(tag+'-actual-camera.json')).write_text(json.dumps(w['cameraSamples'],separators=(',',':')))
 q['final']=state(p);q['audio']=p.evaluate('__audioRead()');assert q['audio'].get('expected',0)>0 and q['audio'].get('ready')==q['audio']['expected'],('not all declared runtime audio decoded',q['audio']);q['allTrustedRaw']=bool(w['input'])and all(e[1]for e in w['input']);q['inputTrustClassification']=classify_actual_inputs(w,q);q['allTrusted']=q['inputTrustClassification']['allExternalGameplayAndUIInputsTrusted'];q['peopleLoads']=[x for x in q['http']if any(y in x[1]for y in ('resident-render','resident-life','photographer-render','photographer-life','/imports/residents/'))]
 q['externalRequests']=[x for x in q['requests']if not(x[1].startswith(url)or x[1].startswith('blob:')or x[1].startswith('data:'))];q['writes']=[x for x in q['requests']if x[0]not in ('GET','HEAD')]
 q['expectedRevokedBlobAborts']=[x for x in q['failed']if x[0]in w['blobRevoked']and x[1]=='net::ERR_ABORTED'];unexpected=[x for x in q['failed']if x not in q['expectedRevokedBlobAborts']];q['unexpectedFailures']=unexpected
 assert not(q['bad']or unexpected or q['jsErrors']or q['consoleErrors']or q['actualRenderer']['glError']or q['actualRenderer']['contextLost']or q['final']['lost']or q['peopleLoads']or q['externalRequests']or q['writes']or q['audio']['errors']) and q['allTrusted'],('runtime regressions',q)
 assert len(q['navigation'])==1 and q['final']['visibility']=='visible'
 if q.get('headBobEnabled'):assert q['headBobIntegratedPass'],q['integratedCameraWitness']
 q['passed']=True;save()
def desktop(b):
 ctx,p,q=add_context(b);held=set();N=Navigator(world,margin=.24,step=.12,crossing_path=root/'crossing.js');q['permanentCrossingCollisionReceipt']=N.crossingReceipt
 assert route.get('permanentCrossingCollisionReceipt')==N.crossingReceipt,'route must include exact runtime permanent crossing colliders'
 def motion(want):
  nonlocal held
  for k in sorted(held-want):p.keyboard.up(k)
  for k in sorted(want-held):p.keyboard.down(k)
  held=set(want)
 def frames(n=1):
  old=p.evaluate('__fieldWitness.seq');p.wait_for_function('n=>__fieldWitness.seq>=n',arg=old+n,timeout=38000)
 def tick(n=1):
  p.evaluate('(n)=>new Promise(r=>{let k=0;function f(){if(++k>=n)r();else requestAnimationFrame(f)}requestAnimationFrame(f)})',n)
 def aim_yaw(y):
  for i in range(200):
   st=state(p);d=(y-st['yaw']+math.pi)%(2*math.pi)-math.pi
   if abs(d)<.11:motion(set());return
   motion({'ArrowRight' if d>0 else 'ArrowLeft'});tick(3 if abs(d)>.8 else 1);motion(set())
  raise RuntimeError('trusted turning stalled '+str((y,state(p))))
 pointer=TrustedPitch(p,state,frames)
 def aim_pitch(v):
  before=state(p);previousKeys=set(held);r=pointer.aim(v);q.setdefault('pitchAims',[]).append(r);save()
  if not r['passed']:raise RuntimeError('trusted native pitch framing stalled, no hidden camera writes: '+str(r)[:500])
  if abs((state(p)['yaw']-before['yaw']+math.pi)%(2*math.pi)-math.pi)>.09:
   aim_yaw(before['yaw']);motion(previousKeys);frames(2)
  return r
 def toward(x,z):
  st=state(p);aim_yaw(math.atan2(x-st['x'],-(z-st['z'])))
 def walk(x,z,tol=.16,timeout=120):
  started=lastgood=time.monotonic();best=1e8
  while True:
   st=state(p);dx=x-st['x'];dz=z-st['z'];d=math.hypot(dx,dz)
   if d<tol:motion(set());return st
   if d<best-.06:best=d;lastgood=time.monotonic()
   now=time.monotonic()
   if now-started>timeout or now-lastgood>(110 if -33<st['z']<-26 and abs(st['x'])<4 else 24):
    motion(set());raise RuntimeError('ordinary movement stalled '+str({'target':[x,z],'actual':st,'best':best}))
   bearing=math.atan2(dx,-dz);err=(bearing-st['yaw']+math.pi)%(2*math.pi)-math.pi
   if abs(err)>.22:motion(set());aim_yaw(bearing);continue
   want={'w'}
   if d>3:want.add('Shift')
   if d<.9:want.add('c')
   motion(want);tick(2 if d>2 else 1)
 def nav(goal,tol=.16):
  # On an actual blocked waypoint (possible small yaw drift by a physical
  # obstacle), replan from the real new position, never bypass collision. Any
  # attempted detour remains in the receipt; a persistent stall still fails.
  for attempt in range(3):
   st=state(p);cur=[st['x'],st['z']]
   if math.dist(cur,goal)<tol:motion(set());return st
   plan=N
   if attempt:
    larger=Navigator(world,margin=.30,step=.12,crossing_path=root/'crossing.js')
    try:larger.route(cur,goal);plan=larger
    except RuntimeError:pass
   path=plan.route(cur,goal)
   try:
    for i,pt in enumerate(path):walk(*pt,tol=tol if i==len(path)-1 else .105,timeout=180)
    motion(set());return state(p)
   except RuntimeError as e:
    motion(set());actual=state(p)
    if not str(e).startswith('ordinary movement stalled'):raise
    witness={'attempt':attempt+1,'goal':goal,'failedWaypoint':pt,'actual':[actual['x'],actual['z']],'crossing':actual['crossing'],'margin':plan.margin,'rendered':actual['rendered'],'stillOrdinary':True};q.setdefault('navigationReplans',[]).append(witness);ev('actual ordinary path blocked; replan from physical eye',witness)
    if attempt==2:raise
    if actual['crossing']['phase'] not in ('idle','departing') and -33<actual['z']<-26 and abs(actual['x'])<4:p.wait_for_function("['idle','departing'].includes(__audioRead().crossing?.phase)",timeout=180000)
  raise RuntimeError('ordinary route replan exhausted')
 def photo(label,native=True,pitch=.055):
  motion(set());aim_pitch(pitch);frames(1);r=take(p,q,'desktop-'+label,photo=native);r['requestedPitch']=pitch;r['actualPitch']=camera_pitch(r['actualBefore']);assert abs(r['actualPitch']-pitch)<.075,('framing drift at capture',label,r['actualPitch'],pitch);return r
 def matched_photo(label,index):
  ref=MATCH[label];nav(ref['playerXZ'],.085);motion(set());frames(3)
  look=pointer.aim_view(ref['yaw'],ref['pitch']);frames(2)
  def measure(st):
   eye=st['eye']or [st['x'],st['y'],st['z']];de=math.dist(eye,ref['actualEyeXYZ']);f=st['fw'];g=ref['actualFW'];dot=sum(a*b for a,b in zip(f,g))/max(1e-10,math.sqrt(sum(a*a for a in f)*sum(b*b for b in g)));angle=math.acos(max(-1,min(1,dot)));return {'actualEyeXYZ':eye,'actualFW':f,'previousEyeXYZ':ref['actualEyeXYZ'],'previousFW':ref['actualFW'],'eyeDistanceM':de,'cameraAngleRad':angle,'withinApproxMatchedTolerance':de<=.15 and angle<=.06}
  rr={'label':label,'reference':ref,'trustedLook':look,'low':None,'highLive':None,'highNativeP':None,'viewportResizeRestored':False,'ordinaryNoQA':True};q.setdefault('matchedVisualViews',[]).append(rr);save()
  st=state(p);rr['lowFraming']=measure(st);rr['low']=take(p,q,f'desktop-{index:02d}-{label}',photo=ref['previousNativeP']);rr['lowFraming']=measure(rr['low']['actualBefore']);save()
  # User-visible viewport resize only, preserve ordinary camera/player and
  # natural adaptation. Capture actual live image before actual native P,
  # then restore the low software endurance viewport. No special query.
  priorSize=dict(p.viewport_size);before=state(p);tHigh=time.monotonic();p.set_viewport_size({'width':720,'height':480});pointer.update_viewport()
  try:
   p.wait_for_function('window.innerWidth===720&&window.innerHeight===480',timeout=15000)
   if not p.evaluate("document.querySelector('#cover').hidden"):
    rr['pausedOnViewportResize']=True;p.locator('#start').press('Enter');p.wait_for_function("document.querySelector('#cover').hidden",timeout=30000)
   frames(4)
   if math.hypot(angular_delta(ref['yaw']-camera_yaw(state(p))),ref['pitch']-camera_pitch(state(p)))>.035:rr['highTrustedLook']=pointer.aim_view(ref['yaw'],ref['pitch']);frames(2)
   # Normal photo toast can obscure the scene; wait for the game's own timer,
   # never hide/remove UI. If it remains visible, the live image records that.
   try:p.wait_for_function("(document.querySelector('#toast')?.textContent||'').trim()===''||getComputedStyle(document.querySelector('#toast')).display==='none'",timeout=9000)
   except Exception:rr['toastStillVisibleBeforeLive']=True
   frames(1);rr['highMeterAdaptationWitness']={'realWallSeconds':time.monotonic()-tHigh,'actualCameraSeqDelta':state(p)['seq']-before['seq'],'ordinaryNoQA':not p.evaluate('!!window.YomichiQA'),'actualViewport':p.viewport_size.copy()}
   rr['highLive']=take(p,q,'desktop-match-'+label+'-live-720',photo=False);rr['highLiveFraming']=measure(rr['highLive']['actualBefore']);rr['highNativeP']=take(p,q,'desktop-match-'+label+'-P-720',photo=True);rr['highNativePFraming']=measure(rr['highNativeP']['actualBefore']);assert rr['highLive']['size']==(720,480) and rr['highNativeP']['size']==(720,480)
  finally:
   p.set_viewport_size(priorSize);pointer.update_viewport();p.wait_for_function('v=>window.innerWidth===v[0]&&window.innerHeight===v[1]',arg=[priorSize['width'],priorSize['height']],timeout=15000)
   if not p.evaluate("document.querySelector('#cover').hidden"):
    rr['pausedOnViewportRestore']=True;p.locator('#start').press('Enter');p.wait_for_function("document.querySelector('#cover').hidden",timeout=30000)
   frames(2);rr['viewportResizeRestored']=True;save()
  rr['approxMatchedFramingPassed']=look['passed']and rr['lowFraming']['withinApproxMatchedTolerance']and rr['highLiveFraming']['withinApproxMatchedTolerance']and rr['highNativePFraming']['withinApproxMatchedTolerance']and rr['viewportResizeRestored'];ev('actual matched low+720 live/native P '+label,{'eyeErrorM':rr['highNativePFraming']['eyeDistanceM'],'cameraErrorRad':rr['highNativePFraming']['cameraAngleRad'],'framingPassed':rr['approxMatchedFramingPassed'],'realMeterAdaptation':rr['highMeterAdaptationWitness']});return rr
 def kosen_context():
  # Existing exact public-side read remains. Improve the *framing* with a
  # safe public street view from farther west, not the previous wall close-up.
  # The physical open hall is not claimed entered by this context photo.
  nav([3.2,-33.7],.12);motion(set());frames(2);st=state(p);eye=st['eye']or [st['x'],st['y'],st['z']];target=[7.9,2.0,-32.4];dy=target[1]-eye[1];dx=target[0]-eye[0];dz=target[2]-eye[2];look=pointer.aim_view(math.atan2(dx,-dz),math.atan2(dy,math.hypot(dx,dz)));frames(2);row=take(p,q,'desktop-Kosen-public-context-ordinary',photo=True);q['kosenContextView']={'targetXYZ':target,'actualEyeXYZ':row['actualBefore']['eye'],'trustedAim':look,'photo':row['file'],'scope':'public west-side context, no inner hall traversal claim'};ev('actual Kosen public context photo',{'camera':row['actualBefore']['eye'],'target':target,'trustedAimPassed':look['passed']})
 def read_action(action,at=None):
  hit=next(x for x in world['actions']if x['label']==action);st=state(p);target=[hit['pos'][0],hit['pos'][2]]
  if at is not None:nav(at,.12)
  st=state(p)
  if math.hypot(target[0]-st['x'],target[1]-st['z'])>hit.get('range',1.7)-.06:
   eye=next(x['eye']for x in route['actionReachability']if x['label']==action);nav(eye,.11)
  toward(*target);motion(set());p.wait_for_function("s=>{let e=document.querySelector('#use');return !e.hidden&&e.textContent.includes(s)}",arg=action,timeout=18000)
  beforeToast=p.locator('#toast').inner_text();p.keyboard.press('e');p.wait_for_function("old=>document.querySelector('dialog[open]')||((document.querySelector('#toast').textContent||'')!==old&&document.querySelector('#toast').textContent.trim())",arg=beforeToast,timeout=16000)
  if hit['action']=='read' and not p.locator('dialog[open]').count() and hit.get('text') and not hit.get('placeId'):
   p.wait_for_function('t=>document.querySelector("#toast").textContent.includes(t)',arg=hit['text'][:18],timeout=8000)
  q0={'label':action,'actual':state(p),'toast':p.locator('#toast').inner_text(),'dialog':p.locator('dialog[open]').count()}
  if q0['dialog']:
   d=p.locator('dialog[open]');q0['dialogText']=d.inner_text()[:1000]
   if hit['action']=='map':
    q0['mapDecoded']=d.locator('img').evaluate('async img=>{await img.decode();return img.naturalWidth>0}');assert q0['mapDecoded']
   p.keyboard.press('Escape');p.wait_for_function("!document.querySelector('dialog[open]')")
  q['actions'].append(q0);ev('actual trusted E '+action,q0);return q0
 def clear_player():
  p.keyboard.press('l');p.wait_for_selector('#pocket-player',state='visible');p.locator('#clear-music').click();p.wait_for_function("document.querySelector('#local-media').getAttribute('src')===null");assert media(p)['paused'] and media(p)['items']==0;p.keyboard.press('Escape')
 try:
  p.locator('#settings summary').click();p.locator('#arrival').focus();p.locator('#arrival').press('End');p.locator('#arrival').press('Enter');assert p.locator('#arrival').input_value()=='aki';assert p.locator('#headbob').is_visible();q['headBobEnabled']=p.locator('#headbob').is_checked();p.locator('#settings summary').click()
  local_player_before_walk(p,q);p.locator('#start').click(timeout=55000);p.wait_for_function("document.querySelector('#cover').hidden&&__audioRead().state==='running'&&__fieldWitness.frameCount>=2",timeout=90000);assert not media(p)['paused'];ev('ordinary Aki Start',state(p))
  # Prove native pointer look works in both vertical directions before the long
  # endurance. This is actual in-game first-person input, not a diagnostic pose.
  q['pitchCalibration']=[aim_pitch(.28),aim_pitch(-.10),aim_pitch(.055)];assert all(x['passed']for x in q['pitchCalibration']) and any(r.get('actualNativeLookEvents',0)>0 or r.get('actualLockEvents',0)>0 for x in q['pitchCalibration']for r in x['events']);q['cloudLookInputMode']='actual ordinary keyboard plus native trusted unlocked pen/touch drag; physical mouse hardware untested';ev('ordinary trusted native pitch up/down and level',[(x['wanted'],x['actual'])for x in q['pitchCalibration']]);photo('00-Aki-entry')
  first=state(p);nav([-.28,10.5],.3);after=state(p);assert math.hypot(after['x']-first['x'],after['z']-first['z'])>2 and not media(p)['paused']
  p.keyboard.press('Escape');p.wait_for_function("!document.querySelector('#cover').hidden&&document.querySelector('#local-media').paused");stopped=media(p);p.wait_for_timeout(350);assert media(p)['t']-stopped['t']<.11
  # Actual settings toggle OFF, real walk, then restore ON using visible controls.
  p.locator('#settings summary').click()
  if p.locator('#headbob').is_checked():p.locator('#headbob').click()
  assert not p.locator('#headbob').is_checked();p.locator('#settings summary').click();p.locator('#start').click();p.wait_for_function("document.querySelector('#cover').hidden&&!document.querySelector('#local-media').paused")
  offStart=p.evaluate('__fieldWitness.cameraSamples.length');nav([-.28,9.3],.3);frames(2);offSamples=p.evaluate("(n)=>__fieldWitness.cameraSamples.slice(n)",offStart)
  offOffsets=[abs(y[4]-y[1])for y in offSamples if math.sqrt(sum((y[k+3]-y[k])**2 for k in range(3)))<.22]
  q['cameraMotionOffWitness']={'actualSamples':len(offOffsets),'maxVerticalOffsetM':max(offOffsets)if offOffsets else None};assert offOffsets and max(offOffsets)<.004,q['cameraMotionOffWitness']
  p.keyboard.press('Escape');p.wait_for_function("!document.querySelector('#cover').hidden");p.locator('#settings summary').click();p.locator('#headbob').click();assert p.locator('#headbob').is_checked();p.locator('#settings summary').click();p.locator('#start').click();p.wait_for_function("document.querySelector('#cover').hidden");q['integratedPlayerPauseResume']=True;q['headBobRestoredOn']=True;clear_player();ev('actual local player + movement + pause/resume + camera off/on passed',q['cameraMotionOffWitness'])
  # A native P on every major risk region, ordinary screenshot on intermediate views.
  screenshots={'Aki old entrance','Old Hoshino studio approach','Aki west residential frontage','Old street laundry / ramen','Northern alley','Crossing northern gate','Kosen workshop approach','North east approach','East residential bend','East lane middle','East neck','Tada porch','North fruit front','Komatsu open shop','North market turn','Moriyama pump apron','Moriyama service room','Moriyama bench bay','West north lane','Weaver engawa','North west bend','West rail approach','North rail forecourt','Aki mixed street','Hoshino actual public counter','Main Aki south junction','Trade market spawn','Kitahashi gate map','East market front','Green public phone booth','Trading alley centre','Second street shop','Trading alley snack machines','Merchant alley door','Merchant actual tatami interior','East trail endpoint','Trade alley reverse','Return central lane'}
  native={'Aki west residential frontage','Old street laundry / ramen','Kosen workshop approach','Tada porch','North fruit front','Moriyama service room','Weaver engawa','Hoshino actual public counter','Trade market spawn','Kitahashi gate map','Green public phone booth','Merchant actual tatami interior','East trail endpoint','Trade alley reverse'}
  for i,g in enumerate(route['route']):
   label=g['label'];goal=g['walkGoal'];tol=.085 if label.startswith('Flower garden') else .16
   st=nav(goal,tol);d=math.hypot(st['x']-goal[0],st['z']-goal[1]);q['goals'].append({'index':i,'label':label,'goal':goal,'actual':st,'errorM':d});ev('public goal '+label,{'actual':[st['x'],st['z']],'errorM':d,'renderedS':st['rendered']})
   if g['heading']is not None:aim_yaw(g['heading'])
   extras={
    'Old Hoshino studio approach':['Осмотреть мастерскую'],
    'Aki west residential frontage':['Осмотреть жилую улицу'],
    'Old street laundry / ramen':['Прочесть обеденное меню','Выбрать напиток','Прочесть объявление'],
    'Northern alley':['Осмотреть переулок'],
    'Kosen workshop approach':['Заглянуть в мастерскую'],
    'Hoshino actual public counter':['Забрать отпечатки'],
    'Trading alley centre':['Заглянуть к хозяйке лавки'],
   }
   if label in extras:
    for keyword in extras[label]:
     hit=next((z for z in world['actions']if keyword in z['label']),None)
     # Runtime self-service archive/shop label may differ, preserve actual source place.
     if hit is None and label=='Hoshino actual public counter':hit=next((z for z in world['actions']if 'отпечатки' in z['label']),None)
     if hit is None and label=='Trading alley centre':hit=next((z for z in world['actions']if z['action']=='postcard'),None)
     assert hit is not None,(label,keyword,world['actions'])
     read_action(hit['label'])
    nav(goal,tol)
    if g['heading']is not None:aim_yaw(g['heading'])
   if label=='Crossing southern gate' and priorTrain:
    st=state(p);q['actualCurrentCrossingArrival']={'ordinaryRealEye':st['eye'],'x':st['x'],'z':st['z'],'phase':st['crossing'],'strictForegroundSeconds':st['rendered']};q['railGatePass']=None;q['freshNativeTrainWitness']=False
    if st['crossing']['phase']!='idle':p.wait_for_function("__audioRead().crossing?.phase==='idle'",timeout=180000)
    st=state(p);q['actualCurrentCrossingOpen']={'ordinaryRealEye':st['eye'],'x':st['x'],'z':st['z'],'phase':st['crossing'],'strictForegroundSeconds':st['rendered']};assert st['crossing']['phase']=='idle';ev('current exact ordinary live crossing approach; prior independent full train receipt only',q['actualCurrentCrossingOpen'])
   if label=='Crossing southern gate' and not priorTrain:
    aim_yaw(0);aim_pitch(.035);p.wait_for_function("['warning','lowering','closed','passing'].includes(__audioRead().crossing?.phase)",timeout=300000);p.wait_for_function("['closed','passing','departing'].includes(__audioRead().crossing?.phase)",timeout=60000)
    motion({'w','Shift'});phase=[];begin=time.monotonic();centerShot=False;seen=False
    while time.monotonic()-begin<130:
     frames(1);st=state(p);c=st['crossing'];phase.append({'phase':c['phase'],'x':st['x'],'z':st['z'],'sourceX':c.get('sourceX'),'train':c.get('train')});q['railSamples']=phase
     if st['z']<-27.0 or time.monotonic()-begin>8 or c['phase'] not in ('closed','passing','departing'):motion(set())
     if c.get('train')and c['phase']in ('passing','departing'):seen=True
     if c.get('train')and c['phase']=='passing'and c.get('sourceX')is not None and abs(c['sourceX']-st['x'])<.30 and not centerShot:
      # Actual audio source clamped to player x means a coach overlaps that
      # road coordinate. Native P captures the next actual rendered frame,
      # not an earlier compositor screenshot at first train approach.
      take(p,q,'desktop-visible-train-at-road',photo=True);centerShot=True
     if seen and c['phase']=='idle':break
    motion(set());closed=[z['z']for z in phase if z['phase']in ('closed','passing','departing')];q['railGatePass']=bool(closed and min(closed)>-28.15 and min(closed)<-27.0 and seen and centerShot);assert q['railGatePass'],{'phase':phase[-5:],'minZ':min(closed)if closed else None,'actualVisibleCenterShot':centerShot}
   if label=='Moriyama service room':assert state(p)['room']=='cycle-repair',state(p)
   if label=='Komatsu open shop':assert state(p)['room']=='market',state(p)
   if label=='Merchant actual tatami interior':assert state(p)['room']=='merchant',state(p)
   if label=='Crossing northern gate':
    st=state(p);q['crossingAfterOpening']=st['z']<-32.75;assert q['crossingAfterOpening']
    if priorTrain:q['actualCurrentCrossingPhysicalWalkPass']=True;q['actualCurrentCrossingNorthArrival']={'ordinaryRealEye':st['eye'],'x':st['x'],'z':st['z'],'phase':st['crossing'],'strictForegroundSeconds':st['rendered']};ev('current exact ordinary physical crossing from south to north',q['actualCurrentCrossingNorthArrival'])
   if label=='North fruit front':read_action(next(x['label']for x in world['actions']if 'прилавок'in x['label']))
   if label=='Moriyama pump apron':
    hit=next(x for x in world['actions']if x['action']=='pump-tyre');toward(hit['pos'][0],hit['pos'][2]);p.wait_for_function("!document.querySelector('#use').hidden&&document.querySelector('#use').textContent.includes('Подкачать')",timeout=20000)
    for n in range(3):
     p.keyboard.press('e');p.wait_for_function("i=>document.querySelector('#use').textContent.includes(i+'/3')||document.querySelector('#use').textContent.includes('на месте')",arg=n+1,timeout=35000);q['actions'].append({'label':'pump '+str(n+1),'text':p.locator('#use').inner_text(),'actual':state(p)})
    q['pumpPass']=True;photo('pump-three-real-strokes')
   if label=='Kitahashi gate map':read_action(next(x['label']for x in world['actions']if x['action']=='map'))
   if label.startswith('Flower garden'):
    n=int(label.split()[-1])
    if n in (3,17):
     hit=next(x for x in world['actions']if ('цветочный двор'in x['label'] if n==3 else 'полива'in x['label']));read_action(hit['label'])
    if n in (4,8,10,14,17,20,24):
     # Face next actual garden path, then native photo at central trellis.
     if i+1<len(route['route']):toward(*route['route'][i+1]['walkGoal'])
     photo('garden-'+str(n),native=(n in (10,14,20)))
   if label=='Green public phone booth':read_action(next(x['label']for x in world['actions']if x['action']=='dial'))
   if label=='Merchant actual tatami interior':read_action(next(x['label']for x in world['actions']if 'токонома'in x['label']))
   if label in screenshots:
    if label in MATCH:matched_photo(label,i)
    else:photo(f'{i:02d}-{label}',native=label in native)
    if label=='Kosen workshop approach' and a.kosen_context:kosen_context()
    if label=='Old Hoshino studio approach':
     # Revisit the prior visible seam using genuine player eye + trusted look.
     aim_yaw(1.471785);photo('01-Hoshino-ordinary-east-sky',native=True,pitch=.603);aim_pitch(.055)
    if label in ('Old street laundry / ramen','East residential bend','North west bend','Hoshino actual public counter','Trade market spawn','Trading alley centre','Merchant actual tatami interior','East trail endpoint'):
     aim_yaw((g['heading'] if g['heading'] is not None else state(p)['yaw'])+math.pi);photo(f'{i:02d}-{label}-opposite',native=False)
   # Keep evidence of progress for slow software rendering, no hidden frame advance.
   q['heartbeat']=state(p);save()
  q['allPublicGoals']=len(q['goals'])==len(route['route']);assert q['allPublicGoals']
  if MATCH:q['matchedVisualFramingAll']=len(q.get('matchedVisualViews',[]))==len(MATCH) and all(x.get('approxMatchedFramingPassed')for x in q.get('matchedVisualViews',[]));R['matchedVisualFramingPass']=q['matchedVisualFramingAll'];save()
  # Actual reachable close/material views from audited UV witness regions, not
  # direct pose injection. Exact final topology may require a nearby safe eye.
  visualClose=[('kyomanga-stucco-and-wood',[51.0,23.1],[51.029,.368,19.976],False),('kyorest-physical-trim',[37.5,23.9],[37.87,3.261,20.069],False),('florist-real-metal-and-photo-atlas',[5.8,17.9],[7.347,2.219,18.032],False),('parked-sedan-exterior',[-7.8,22.5],[-9.331,.54,22.613],True),('delivery-van-exterior',[4.4,1.0],[2.938,.535,.982],True)]
  q['uvCloseViews']=[];q['freshUVClosePhotographsRequired']=not bool(priorClose)
  if priorClose:q['priorExactMaterialCloseReused']=priorClose;ev('prior exact material close evidence retained; not newly photographed',{'priorManifest':priorClose['priorManifest'],'changedFiles':priorClose['manifestFilesChanged'],'priorCloseCount':len(priorClose['actualPriorClosePhotographs'])})
  for label,goal,target,crouch in ([]if priorClose else visualClose):
   st=state(p);eye,offset=N.closest_reachable(goal,[st['x'],st['z']],max_dist=.8);nav(eye,.13);toward(target[0],target[2]);motion({'c'}if crouch else set());frames(3)
   st=state(p);eye0=st['eye']or [st['x'],st['y'],st['z']];aim_pitch(math.atan2(target[1]-eye0[1],math.hypot(target[0]-eye0[0],target[2]-eye0[2])));frames(2)
   r=take(p,q,'desktop-uv-close-'+label,photo=True);st=r['actualBefore'];ee=st['eye']or [st['x'],st['y'],st['z']];dv=[x-y for x,y in zip(target,ee)];dl=math.sqrt(sum(x*x for x in dv));a0=math.acos(max(-1,min(1,sum(x*y for x,y in zip(dv,st['fw']or[0,0,1]))/max(dl,1e-10))));q['uvCloseViews'].append({'label':label,'wantedEye':goal,'actualEye':eye,'offsetM':offset,'photo':r['file'],'targetXYZ':target,'actualTargetAngleRad':a0,'framedWithin30Deg':a0<.5236,'actualCrouch':crouch});motion(set())

  assert (bool(priorClose) or len(q['uvCloseViews'])==5) and all(x['framedWithin30Deg']for x in q['uvCloseViews']),q['uvCloseViews']
  # Independent actual co-visible risk witness camera targets, if any remain.
  if a.visibility:
   vis=json.load(open(a.visibility));assert vis['geometrySceneSha256']==R['files']['scene.bin.gz']
   if vis['worldSha256']!=R['files']['world.json']:assert route.get('exactCollisionAndActionRangeTopologyIdentical') and route.get('reusedExactGeometryRouteFromWorldSha256')==vis['worldSha256'],'raw visibility proof does not bind to exact runtime topology'
   risks=[x for x in vis['groups']if x['classification']=='EXPOSED'];q['staticVisibilityReceipt']={'rawWorldSha256':vis['worldSha256'],'actualRuntimeWorldSha256':R['files']['world.json'],'sameSceneCompressedSha256':True,'rawPlacementSha256':vis['placementSha256'],'runtimePlacementSha256':R['files']['imports/placements.json'],'classificationCounts':vis['classificationCounts'],'finiteUnresolvedNotUniversalProof':True};q['riskWitnessesRequested']=len(risks);q['riskWitnesses']=[]
   if a.risk_limit:risks=risks[:a.risk_limit]
   for i,r in enumerate(risks):
    w=r['actualClearRayWitness'];x,y,z=w['ordinaryReachableEyeXYZ'];tx,ty,tz=w['sharedProjectedPatchPointXYZ']
    st=nav([x,z],.11);toward(tx,tz);motion({'c'} if y<1.3 else set());frames(3)
    # Native camera direction through trusted mouse movement; we do not set pitch.
    before=state(p);eye0=before['eye']or [before['x'],before['y'],before['z']];targetPitch=math.atan2(ty-eye0[1],math.hypot(tx-eye0[0],tz-eye0[2]));aim_pitch(targetPitch);frames(2)
    shot=take(p,q,f'desktop-risk-{i:03d}',photo=True);st2=shot['actualBefore'];eye=st2['eye'] or [st2['x'],st2['y'],st2['z']];dvec=[tx-eye[0],ty-eye[1],tz-eye[2]];dl=math.sqrt(sum(z*z for z in dvec));align=sum(z*f for z,f in zip(dvec,st2['fw'] or [0,0,1]))/max(1e-10,dl);angle=math.acos(max(-1,min(1,align)));q['riskWitnesses'].append({'group':[r['sourceA']['label'],r['sourceB']['label']],'target':w['sharedProjectedPatchPointXYZ'],'wantedEye':w['ordinaryReachableEyeXYZ'],'shot':shot,'desiredPitch':targetPitch,'actualTargetAngleRad':angle,'framedWithin30Deg':angle<.5236});motion(set())
  # Foreground 600s in the very same ordinary session, continuing actual patrol
  # if the entire tested tour was quicker; cap any renderer wait gap at 2s.
  j=0
  while state(p)['rendered']<a.seconds:
   for goal in ([54.0,23.95],[12.0,23.95],[0.0,23.95],[0.0,-20.3],[0,23.95]):
    nav(goal,.35);j+=1;ev('actual endurance continuation',state(p))
    if state(p)['rendered']>=a.seconds:break
  q['endurance']=state(p);assert q['endurance']['rendered']>=a.seconds and q['endurance']['distance']>300 and q['endurance']['frames']>300
  q['actualActionCoverage']=sorted(set(x['label']for x in q['actions']if not x['label'].startswith('pump '))|({next(z['label']for z in world['actions']if z['action']=='pump-tyre')}if q.get('pumpPass')else set()));assert set(q['actualActionCoverage'])==set(z['label']for z in world['actions']),(q['actualActionCoverage'],[z['label']for z in world['actions']]);q['gardenPublicGoalCount']=sum(x['label'].startswith('Flower garden')for x in q['goals']);assert q['gardenPublicGoalCount']==25 and q['pumpPass']and (q['railGatePass'] if not priorTrain else q.get('actualCurrentCrossingPhysicalWalkPass') and priorTrain['priorActualRailGatePass'])and q['crossingAfterOpening']
  p.keyboard.press('m');p.wait_for_selector('.kh-map',state='visible');assert p.locator('.kh-map').evaluate('async e=>{await e.decode();return e.naturalWidth>0}');p.keyboard.press('Escape')
  photo('99-finish');motion(set());finalize(p,q)
 finally:
  try:motion(set())
  except:pass
  ctx.close()
def mobile(b):
 ctx,p,q=add_context(b,True)
 try:
  local_player_before_walk(p,q,True);p.locator('#start').tap();p.wait_for_function("document.querySelector('#cover').hidden&&__audioRead().state==='running'&&__fieldWitness.frameCount>=2",timeout=90000);assert not media(p)['paused'];cd=ctx.new_cdp_session(p);bd=p.locator('#stick').bounding_box();cx=bd['x']+bd['width']/2;cy=bd['y']+bd['height']/2
  def touch(t,x=0,y=0):cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[]if t=='touchEnd'else[{'x':x,'y':y,'id':1,'radiusX':3,'radiusY':3}]})
  before=state(p);touch('touchStart',cx,cy);touch('touchMove',cx,cy-28);p.wait_for_function("v=>Math.hypot(__audioRead().player.x-v[0],__audioRead().player.z-v[1])>.8",arg=[before['x'],before['z']],timeout=45000);touch('touchEnd');after=state(p);q['joystickMovedM']=math.hypot(after['x']-before['x'],after['z']-before['z']);assert q['joystickMovedM']>.8
  y0=after['yaw'];touch('touchStart',240,300);touch('touchMove',335,300);touch('touchEnd');p.wait_for_function("y=>Math.abs(__audioRead().player.yaw-y)>.12",arg=y0,timeout=30000);q['lookYawDelta']=state(p)['yaw']-y0
  n0=len(q['downloads']);take(p,q,'mobile-portrait-after-real-look-swipe',trigger=lambda:p.locator('#shot').tap());p.wait_for_timeout(350);assert len(q['downloads'])==n0+1
  p.locator('#player-hud').tap();p.wait_for_selector('#pocket-player',state='visible');p.locator('#clear-music').tap();assert media(p)['paused'] and media(p)['items']==0;p.locator('#player-close').tap()
  p.locator('#pause').tap();p.wait_for_function("!document.querySelector('#cover').hidden");p.locator('#start').tap();p.wait_for_function("document.querySelector('#cover').hidden")
  q['pauseResumePass']=True;q['allButtonSizes']=p.evaluate("()=>[...document.querySelectorAll('.walk-tools button')].map(e=>{let r=e.getBoundingClientRect();return [e.id,r.x,r.y,r.width,r.height,r.right,r.bottom]})");assert all(x[1]>=0 and x[2]>=0 and x[3]>=44 and x[4]>=44 and x[5]<=390 and x[6]<=844 for x in q['allButtonSizes'])
  finalize(p,q)
 finally:ctx.close()
try:
 with sync_playwright()as pw:
  b=pw.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--no-zygote','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
  try:
   if a.mode!='mobile':desktop(b)
   if a.mode!='desktop':mobile(b)
  finally:b.close()
 R['passed']=all(x['passed']for x in R['cases'].values());ev('functional exact browser gate complete',R['passed'])
except BaseException as e:R['exception']=str(e)[:4000];R.setdefault('systemResources',[]).append(resources());R['traceback']=traceback.format_exc();save();traceback.print_exc();raise
finally:
 save();s.shutdown();tmp.cleanup()
 # Contact sheet is an index to actual native frame captures, never refaked poses.
 if R['photos']:
  imgs=R['photos'];tw=256;th=190;cols=5;sheet=Image.new('RGB',(cols*tw,math.ceil(len(imgs)/cols)*th),(24,24,24));d=ImageDraw.Draw(sheet)
  for i,r in enumerate(imgs):
   im=Image.open(out/r['file']).convert('RGB');im.thumbnail((tw-6,th-30));x=(i%cols)*tw;y=(i//cols)*th;sheet.paste(im,(x+3,y+3));d.text((x+3,y+th-24),r['label'][:37],fill=(235,235,235))
  sheet.save(out/'actual-public-map-contact-sheet.jpg',quality=94)
