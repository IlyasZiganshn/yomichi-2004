#!/usr/bin/env python3
import os
"""Four sequential browser runs: embedded/packed, ETC/forced no-ETC.
Run only after lead grants sole browser slot. Requires exact physically verified V6 core and duplicate pre-packing reference.
This is texture-transport parity; independent ordinary full route remains QA.
"""
import argparse,json,time,hashlib,threading,functools,base64,math
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
q=argparse.ArgumentParser();q.add_argument('embedded',type=Path);q.add_argument('packed',type=Path);q.add_argument('out',type=Path);q.add_argument('--browser',default=os.environ.get('CHROMIUM_EXECUTABLE') or None);a=q.parse_args()
O=a.out.resolve();O.mkdir(parents=True,exist_ok=True)
# Check actual source profile and optical fields at both sides before browser startup.
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
roots=[a.embedded.resolve(),a.packed.resolve()];P=[json.loads((r/'lighting-profile.json').read_text())for r in roots];assert P[0]==P[1] and P[0]['kind']=='day','not the exact same baked day profile'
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
results={'profileSHA256':sha(roots[0]/'lighting-profile.json'),'matchedPhysicalFields':{f:sha(roots[0]/f) for f in expectedFields},'contactActive':bool(contactRef)}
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
  p.evaluate("()=>YomichiQA.pose(12.25,23.95,1.57,-.04)");p.locator('#start').click(force=True);p.wait_for_function('document.querySelector("#cover").hidden',timeout=30000)
  first=p.evaluate('YomichiQA.state()');p.keyboard.down('w');p.wait_for_timeout(1600);p.keyboard.up('w');p.wait_for_timeout(700);last=p.evaluate('YomichiQA.state()')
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
 results['passed']=True;print('PASS',len(parity),'matched 416x234 views, zero RGB difference in ETC and true terminal packed fallback. Actual W/P in all four paths.',results['modelWireSavedBytes'],'fewer normal model wire bytes.')
finally:(O/'report.json').write_text(json.dumps(results,indent=1))
