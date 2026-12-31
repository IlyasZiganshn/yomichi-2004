#!/usr/bin/env python3
import os
"""Four sequential browser runs: embedded/packed, ETC/forced no-ETC.
Run only after lead grants sole browser slot. Requires exact physically verified V6 core and duplicate pre-packing reference.
This is texture-transport parity; independent ordinary full route remains QA.
"""
import argparse,json,time,hashlib,threading,functools,base64,math,os,sys
from compare_visual import compare as compare_actual_visual
from PIL import ImageStat
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from trusted_pointer_pitch import TrustedPitch,EVENT_WITNESS
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
q=argparse.ArgumentParser();q.add_argument('embedded',type=Path);q.add_argument('packed',type=Path);q.add_argument('out',type=Path);q.add_argument('--browser',default=os.environ.get('CHROMIUM_EXECUTABLE') or None);q.add_argument('--expect-manifest',required=True);a=q.parse_args()
O=a.out.resolve();O.mkdir(parents=True,exist_ok=True)
# Check actual source profile and optical fields at both sides before browser startup.
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
roots=[a.embedded.resolve(),a.packed.resolve()];assert sha(roots[1]/'manifest.sha256.json')==a.expect_manifest;P=[json.loads((r/'lighting-profile.json').read_text())for r in roots];assert P[0]==P[1] and P[0]['kind']=='day','not the exact same baked day profile'
expectedFields=['lighting-profile.json','light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz','probe.bin.gz','probe.json','rough-ibl.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz','dc-ggx.bin.gz','imports/ground-receivers.bin.gz','imports/irradiance.json','imports/district-specular.bin.gz','sky-angular.bin.gz','sky-display.bin.gz']
for f in expectedFields:assert sha(roots[0]/f)==sha(roots[1]/f),('physical optical bytes differ',f)
D=[json.loads((r/'imports/placements.json').read_text())for r in roots];assert D[0].get('contactAtlas')==D[1].get('contactAtlas') and not any(d.get('surfaceGI') for d in D),'different measured contact or stale coarse vertex field'
contactRef=D[0].get('contactAtlas');contactMeta=None
if contactRef:
 for f in ['imports/contact-atlas.json','imports/contact-atlas.bin.gz']:assert sha(roots[0]/f)==sha(roots[1]/f),('contact differs',f)
 contactMeta=json.loads((roots[0]/'imports/contact-atlas.json').read_text());assert contactRef['sha256']==sha(roots[0]/'imports/contact-atlas.json') and contactMeta['entries']

ARGS=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']
POSES=[('gate',[12.25,23.95,1.57,-.04]),('photo',[4.50,6.45,.84,-.085]),('hoshino-front',[.20,7.30,1.570796,-.065]),('merchant',[56.1921917359,18.8116410321,.22558,-.044]),('north',[1.75,-57.5,0.,-.04]),('komatsu-stall',[-1.20,-62.75,0.,-.045])]
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
results={'profileSHA256':sha(roots[0]/'lighting-profile.json'),'packedManifestSHA256':a.expect_manifest,'matchedPhysicalFields':{f:sha(roots[0]/f) for f in expectedFields},'contactActive':bool(contactRef),'scope':'Unchanged baseline 4 paths/12 matched 416×234 parity plus new exact fixed high-res visual witnesses. Separate ordinary no-query Start/W/UI/pitch/P only; full 600s public tour independent.'}
def target_visual(p,root,dst,report):
 # Previous images are stored actual captures, not a recreated old runtime.
 B=Path(__file__).resolve().parents[2];Q=B/'qa-v6/sky-seam-patch/actual-ab';old=json.loads((Q/'report.json').read_text());first=next(x for x in old['cases']['before']['views']if x['label']=='ordinary-failure-camera');w=json.loads((B/'v6-day-optical-witness/poses.json').read_text());normal=next(x for x in w if x['name']=='hoshino-normal');T=[('r7-crown-and-east-sky',first['pose'],[720,480],Q/'after-ordinary-failure-camera.png'),('r7-hoshino-normal-wall',normal['pose'],[672,378],B/'v6-day-optical-witness/v6-hoshino-normal.png')];out=O/'targeted-visual';out.mkdir(exist_ok=True);r={'fixedExposure':1.028,'views':[],'shaderSha':sha(root/'optical-module.js'),'skyAngularSha':sha(root/'sky-angular.bin.gz'),'skyDisplaySha':sha(root/'sky-display.bin.gz'),'surfaceFieldSha':sha(root/'surface-field.bin.gz')};report['targetedVisual']=r
 for name,pose,size,prev in T:
  p.set_viewport_size({'width':size[0],'height':size[1]});before=p.evaluate('YomichiQA.state().renderer.frames');q=None
  for _ in range(4):
   x=p.evaluate('v=>{YomichiQA.pose(...v);return {image:YomichiQA.capture(),state:YomichiQA.state()}}',pose)
   if x['state']['renderer']['frames']>before:q=x;break
   p.wait_for_timeout(250)
  assert q is not None,('no new real diagnostic frame',name);S=q['state'];d=S['renderer'];assert not d['contextLost']and d['glError']==0 and d['frames']>before;assert [S['x'],S['z'],S['yaw'],S['pitch']]==pose and S['fov']==66;assert d['imports']['textureStorage']['gpuFormat']=='ETC2/EAC'and d['imports']['contactAtlas']['active'];assert not d['imports']['diagnosticContactOff']and not d['imports']['diagnosticThinReference']
  fn=out/(name+'.png');fn.write_bytes(base64.b64decode(q['image'].split(',')[1]));assert list(Image.open(fn).size)==size and d['display']==size and d['fb']==size,(name,d['display'],d['fb'],size)
  r['views'].append({'name':name,'actualPose':[S['x'],S['z'],S['yaw'],S['pitch']],'cameraY':S['y'],'fov':S['fov'],'size':size,'sha256':sha(fn),'actualPreviousPngSha':sha(prev),'actualRendererFrames':[before,d['frames']],'renderer':{'fb':d['fb'],'display':d['display'],'contactAtlas':d['imports']['contactAtlas'],'contextLost':d['contextLost'],'glError':d['glError']}});print('R7 HIGH RES ACTUAL',name,sha(fn),flush=True)
 # Real old/new image metrics are independent of any subsequent packing parity.
 res=compare_actual_visual(out/'r7-crown-and-east-sky.png',out/'r7-hoshino-normal-wall.png',out);r['comparison']=res;(out/'capture-receipt.json').write_text(json.dumps(r,indent=2));print('R7 target metrics',json.dumps({'sky':res['skyPhoto'],'crownLostLipDark15Reduction':res['crownPhoto']['darkDeficitGt15ReductionOnLostLip'],'wallHighPassReduction':res['wallPhoto']['highPassMeanAbsReduction']}),flush=True)
 p.set_viewport_size({'width':416,'height':234});return r

def ordinary_ui(b,url,root,report):
 # Genuine normal URL with separate browser context; no QA, no forced query,
 # no hidden positions. Capture CSS screenshot, not native P (which omits HUD).
 dst=O/'ordinary-ui';dst.mkdir(exist_ok=True);c=b.new_context(viewport={'width':720,'height':480},device_scale_factor=1,accept_downloads=True);c.add_init_script(EVENT_WITNESS);c.add_init_script("""(()=>{let W=window.__uiWitness={seq:0,fw:null,lost:0,keys:[]};let L=new WeakMap(),p=WebGL2RenderingContext.prototype,get=p.getUniformLocation,send=p.uniform3fv;p.getUniformLocation=function(pr,n){let l=get.apply(this,arguments);if(l&&n==='fw')L.set(l,true);return l};p.uniform3fv=function(l,v){if(L.has(l)){W.fw=Array.from(v);W.seq++}return send.apply(this,arguments)};document.addEventListener('webglcontextlost',()=>W.lost++,true);for(const e of ['keydown','keyup','click','pointerdown','pointerup'])document.addEventListener(e,x=>W.keys.push([x.type,x.code||x.target?.id||'',x.isTrusted]),true)})()""")
 p=c.new_page();r={'http':[],'errors':[],'failed':[],'nonLocal':[],'moduleBytes':{},'passed':False};report['ordinaryUI']=r;observed={}
 p.on('pageerror',lambda e:r['errors'].append(str(e)));p.on('requestfailed',lambda e:r['failed'].append([e.url,e.failure]));p.on('console',lambda e:r['errors'].append(e.text)if e.type=='error'else None)
 def observe(q):
  path=urlparse(q.url).path;r['http'].append([q.status,path]);
  if q.url.startswith(('http:','https:'))and not q.url.startswith(url):r['nonLocal'].append(q.url)
  if path in ('/','/index.html','/style.css','/main.js'):observed['index.html'if path in ('/','/index.html')else Path(path).name]=q
 p.on('response',observe)
 def state(p):return p.evaluate("()=>{let a=__uiAudio().player,w=__uiWitness;return {x:a.x,y:a.y,z:a.z,yaw:a.yaw,fw:w.fw,seq:w.seq}}")
 def frames(n=1):
  seq=p.evaluate('__uiWitness.seq');p.wait_for_function('n=>__uiWitness.seq>=n',arg=seq+n,timeout=40000)
 def active():return p.evaluate("()=>{let a=document.activeElement,s=getComputedStyle(a);return {id:a.id,tag:a.tagName,focusVisible:a.matches(':focus-visible'),outlineStyle:s.outlineStyle,outlineWidth:s.outlineWidth}}")
 def edge(fn):
  A=np.asarray(Image.open(fn).convert('RGB'),'u1');col=np.array([139,75,38]);m=(A==col).all(2);return {'top':float(m[:3].mean()),'bottom':float(m[-3:].mean()),'left':float(m[:,:3].mean()),'right':float(m[:,-3:].mean())}
 try:
  start=time.monotonic();p.goto(url,wait_until='domcontentloaded',timeout=90000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=180000);r['readySeconds']=time.monotonic()-start;assert not p.evaluate('!!window.YomichiQA')and p.url==url
  p.evaluate("async()=>{const m=await import(new URL('audio/game-audio.js',location.href));window.__uiAudio=m.statusAudio}");r['manifestSHA']=p.evaluate("async()=>{let r=await fetch('manifest.sha256.json',{cache:'no-store'});let x=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());return Array.from(new Uint8Array(x),i=>i.toString(16).padStart(2,'0')).join('')}");assert r['manifestSHA']==a.expect_manifest
  for k,q in observed.items():
   h=hashlib.sha256(q.body()).hexdigest();assert h==sha(root/k),(k,h);r['moduleBytes'][k]=h
  assert all(k in r['moduleBytes']for k in ('index.html','style.css','main.js'))
  r['arrivalTabFocus']=[]
  for _ in range(4):p.keyboard.press('Tab');r['arrivalTabFocus'].append(active())
  assert all(q['id']!='world'for q in r['arrivalTabFocus'])
  p.locator('#start').press('Enter');p.wait_for_function("document.querySelector('#cover').hidden&&__uiWitness.seq>1&&__uiAudio().state==='running'",timeout=90000);q0=state(p)
  p.keyboard.down('w')
  try:p.wait_for_function("v=>Math.hypot(__uiAudio().player.x-v[0],__uiAudio().player.z-v[1])>.35",arg=[q0['x'],q0['z']],timeout=50000)
  finally:p.keyboard.up('w')
  q1=state(p);r['ordinaryMovedMeters']=math.hypot(q1['x']-q0['x'],q1['z']-q0['z']);assert r['ordinaryMovedMeters']>.35;frames(1)
  r['canvasFocus']=p.evaluate("()=>{let a=document.querySelector('#world'),s=getComputedStyle(a),hint=document.querySelector('#walk-focus-hint'),badge=document.querySelector('#plate');return {active:document.activeElement===a,focusVisible:a.matches(':focus-visible'),tabIndex:a.tabIndex,outlineStyle:s.outlineStyle,outlineWidth:s.outlineWidth,hintDisplay:hint?getComputedStyle(hint).display:null,badgeShadow:getComputedStyle(badge).boxShadow}}")
  fn=dst/'ordinary-start-keyboard-focus.png';p.screenshot(path=str(fn),timeout=60000,animations='disabled');r['actualFocusScreenshot']={'sha256':sha(fn),'size':list(Image.open(fn).size),'oldOrange3pxEdgeColorFractions':edge(fn)}
  d=r['canvasFocus'];r['focusPass']=d['active']and d['focusVisible']and d['tabIndex']==-1 and d['outlineStyle']=='none'and d['hintDisplay']!='none' and d['badgeShadow']!='none'and max(r['actualFocusScreenshot']['oldOrange3pxEdgeColorFractions'].values())<.1;assert r['focusPass'],d
  p.keyboard.press('Tab');r['hudTabFocus']=active();assert r['hudTabFocus']['tag']=='BUTTON'and r['hudTabFocus']['focusVisible']and r['hudTabFocus']['outlineStyle']!='none',r['hudTabFocus'];p.keyboard.press('Escape');p.wait_for_function("!document.querySelector('#cover').hidden");r['pauseFocus']=active();assert r['pauseFocus']['id']=='start'and r['pauseFocus']['focusVisible']
  p.locator('#start').press('Enter');p.wait_for_function("document.querySelector('#cover').hidden",timeout=30000);frames(1);r['pauseResumePass']=True
  controller=TrustedPitch(p,state,frames);r['pitchCalibration']=[]
  for target in (.28,-.10,.055):
   q=controller.aim(target);r['pitchCalibration'].append(q);(dst/'report.json').write_text(json.dumps(r,indent=2));
   if not q['passed']:break
  r['pitchControlPassed']=len(r['pitchCalibration'])==3 and all(q['passed']for q in r['pitchCalibration'])and any(x['actualLockEvents']>0 for q in r['pitchCalibration']for x in q['events']);print('R7 ACTUAL TRUSTED PITCH',r['pitchControlPassed'],[(q['wanted'],q['actual'])for q in r['pitchCalibration']],flush=True)
  with p.expect_download(timeout=90000)as d:p.keyboard.press('p')
  f=dst/'ordinary-key-P.png';d.value.save_as(str(f));assert max(ImageStat.Stat(Image.open(f).convert('RGB').resize((48,27))).stddev)>5;r['actualPhoto']={'sha256':sha(f),'size':list(Image.open(f).size)}
  r['renderer']=p.evaluate("()=>{let g=document.querySelector('#world').getContext('webgl2');return {glError:g.getError(),lost:g.isContextLost(),lossEvents:__uiWitness.lost,keys:__uiWitness.keys}}")
  assert r['renderer']['glError']==0 and not r['renderer']['lost']and r['renderer']['lossEvents']==0 and all(x[2]for x in r['renderer']['keys']);assert not r['errors']and not r['failed']and not r['nonLocal']and all(x[0]<400 for x in r['http']);r['passed']=True;print('R7 ORDINARY UI PASS',r['ordinaryMovedMeters'],'m focus/badge orange edges',r['actualFocusScreenshot']['oldOrange3pxEdgeColorFractions'],len(r['http']),'HTTP',flush=True)
 finally:
  (dst/'report.json').write_text(json.dumps(r,indent=2));c.close()

def run(pw,root,mode,forced):
 tag=mode+('-fallback' if forced else '-etc');dst=O/tag;dst.mkdir(exist_ok=True)
 report={'mode':mode,'forcedFallback':forced,'http':[],'errors':[],'failed':[],'nonLocal':[],'captures':[],'passed':False}
 t=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root)));threading.Thread(target=t.serve_forever,daemon=True).start();u=f'http://127.0.0.1:{t.server_port}/'
 b=pw.chromium.launch(executable_path=a.browser,args=ARGS)
 try:
  p=b.new_page(viewport={'width':416,'height':234},device_scale_factor=1,accept_downloads=True)
  p.on('pageerror',lambda e:report['errors'].append(str(e)));p.on('requestfailed',lambda e:report['failed'].append([e.url,e.failure]))
  p.on('console',lambda m:report['errors'].append(m.text[:600]) if m.type=='error' else None)
  def response(x):
   report['http'].append([x.status,urlparse(x.url).path,x.headers.get('content-length')])
   if x.url.startswith(('https:','http:')) and not x.url.startswith(u):report['nonLocal'].append(x.url)
  p.on('response',response);start=time.monotonic();p.goto(u+'?qa=1'+('&forceFallback=1'if forced else ''),wait_until='domcontentloaded',timeout=90000)
  p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=180000);report['readySeconds']=time.monotonic()-start
  for name,pose in POSES:
   r=p.evaluate("p=>{YomichiQA.pose(...p);let image=YomichiQA.capture();return {image,state:YomichiQA.state()}}",pose);fn=dst/(name+'.png');fn.write_bytes(base64.b64decode(r['image'].split(',')[1]));d=r['state']['renderer'];assert not d['contextLost'] and d['glError']==0
   expected='embedded'if forced else'ETC2/EAC';assert d['imports']['textureStorage']['gpuFormat']==expected,(tag,d['imports']['textureStorage'])
   field=d['imports']['contactAtlas'];assert field['active']==bool(contactRef) and field['matchedRows']==field['rows'] and field['slot']==16,('contact not bound from verified assets',tag,field)
   if contactMeta:assert field['rows']==len(contactMeta['entries']) and field['width']==contactMeta['width'] and field['height']==contactMeta['height'] and field['chartReceiptSHA256']==contactMeta['chartReceiptSHA256']
   else:assert field['rows']==0 and field['bytes']==16
   assert not d['imports']['diagnosticContactOff'] and not d['imports']['diagnosticThinReference'] and 'surfaceIrradiance' not in d['imports']
   report['captures'].append({'view':name,'sha':hashlib.sha256(fn.read_bytes()).hexdigest(),'materials':d['imports']['textureStorage'],'contactAtlas':field})
  if mode=='packed' and not forced:target_visual(p,root,dst,report)
  p.evaluate("()=>YomichiQA.pose(12.25,23.95,1.57,-.04)");p.locator('#start').click(force=True);p.wait_for_function('document.querySelector("#cover").hidden',timeout=30000)
  first=p.evaluate('YomichiQA.state()');p.keyboard.down('w')
  try:p.wait_for_function("v=>{let s=YomichiQA.state();return Math.hypot(s.x-v[0],s.z-v[1])>.35}",arg=[first['x'],first['z']],timeout=45000)
  finally:p.keyboard.up('w')
  p.wait_for_timeout(450);last=p.evaluate('YomichiQA.state()')
  report['moved']=math.hypot(last['x']-first['x'],last['z']-first['z']);assert report['moved']>.3 and not last['renderer']['contextLost'] and last['renderer']['glError']==0
  with p.expect_download(timeout=90000) as dl:p.keyboard.press('p')
  f=dst/'ordinary-key-P.png';dl.value.save_as(str(f));from PIL import ImageStat
  img=Image.open(f).convert('RGB');assert max(ImageStat.Stat(img.resize((48,27))).stddev)>5;report['actualPhoto']={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'size':list(img.size)}
  fallback=[x for x in report['http']if '/texture-fallback/' in x[1]]
  report['modelWireBytes']=sum(int(x[2]or 0)for x in report['http']if x[1].endswith('.glb.gz'));report['fallbackWireBytes']=sum(int(x[2]or 0)for x in fallback)
  report['fallbackGroupPaths']=[x[1]for x in fallback]
  report['fallbackRequests']=len(fallback)
  if forced and mode=='packed':
   idx=json.loads((root/'imports/texture-fallback/index.json').read_text());expected={z['url']for z in idx['groups']};actual=[Path(x[1]).name for x in fallback];assert len(actual)>0 and len(actual)==len(set(actual)) and set(actual)<=expected,('terminal fallback must fetch unique verified local groups',actual,expected)
   assert all(Path(p).suffix=='.bin'for p in actual);report['expectedGroupCount']=len(expected)
  else:assert len(fallback)==0,'ETC or embedded path fetched unnecessary external fallback'
  assert not report['errors'] and not report['failed'] and not report['nonLocal'] and all(x[0]<400 for x in report['http'])
  report['passed']=True;print(tag,'PASS',report['moved'],'m',len(fallback),'fallback HTTP',len(report['http']),'total HTTP',flush=True)
  if mode=='packed'and not forced:
   p.close();ordinary_ui(b,u,root,report)
 finally:
  (dst/'report.json').write_text(json.dumps(report,indent=1));results[tag]=report;b.close();t.shutdown()
try:
 with sync_playwright()as pw:
  for forced in (False,True):
   run(pw,a.embedded.resolve(),'embedded',forced)
   run(pw,a.packed.resolve(),'packed',forced)
 parity=[]
 for kind in ('etc','fallback'):
  for name,_ in POSES:
   A=np.asarray(Image.open(O/('embedded-'+kind)/(name+'.png')).convert('RGB'),dtype=np.int16);B=np.asarray(Image.open(O/('packed-'+kind)/(name+'.png')).convert('RGB'),dtype=np.int16);assert A.shape==B.shape
   d=np.abs(A-B);rec={'path':kind,'view':name,'differentPixels':int(np.any(d>0,2).sum()),'max':int(d.max())};parity.append(rec);assert rec['differentPixels']==0,rec
 results['parity']=parity;results['modelWireSavedBytes']=results['embedded-etc']['modelWireBytes']-results['packed-etc']['modelWireBytes'];assert results['modelWireSavedBytes']>0
 results['passed']=True;results['ordinaryUIPassed']=results['packed-etc']['ordinaryUI']['passed'];results['ordinaryPointerPitchPassed']=results['packed-etc']['ordinaryUI']['pitchControlPassed'];results['visualNeedsManualReview']=True;print('PASS',len(parity),'matched 416x234 views, zero RGB difference in ETC and true terminal packed fallback. Actual W/P in all four paths.',results['modelWireSavedBytes'],'fewer normal model wire bytes.')
finally:(O/'report.json').write_text(json.dumps(results,indent=1))
