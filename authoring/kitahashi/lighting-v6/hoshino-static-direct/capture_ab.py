"""PRIVATE fixed-camera shader ablation. Run only after root exclusive Chromium slot authorization. No ordinary gameplay claim."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import threading,time,json,math,hashlib,base64,argparse
from PIL import Image
import numpy as np
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1];R=P.parent;cli=argparse.ArgumentParser();cli.add_argument('--physical',type=Path,default=P/'variants/coarse-physical-matched-diagnostic');cli.add_argument('--baseline',type=Path,default=P/'variants/baseline-ablation');cli.add_argument('--out',type=Path,required=True);cli.add_argument('--browser',default='/tmp/chromium');cli.add_argument('--width',type=int,default=720);cli.add_argument('--height',type=int,default=480);cli.add_argument('--exposure',type=float,default=5.45,help='Common locked exposure: estimated ordinary from existing dark witness, not asserted actual original meter');cli.add_argument('--cases',default='baseline,direct-off,spec-off,physical');a=cli.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False);q=json.load(open(R/'qa-v6/r7-live-rerun/report.json'));m=next(x for x in q['photos']if x['file']=='desktop-33-Hoshino-actual-public-counter.png');p=m['actualBefore'];eye=p['eye'];fw=p['fw'];pose=[*eye,p['yaw'],math.asin(fw[1]),66.,a.exposure];sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();allres={};
class H(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass

def host(root):
 s=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root.resolve())));threading.Thread(target=s.serve_forever,daemon=True).start();return s,f'http://127.0.0.1:{s.server_port}/'
with sync_playwright()as pw:
 browser=pw.chromium.launch(executable_path=a.browser,args=['--no-sandbox','--disable-dev-shm-usage','--no-zygote','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
 try:
  for mode in a.cases.split(','):
   assert mode in ['baseline','direct-off','spec-off','physical'];root=a.physical if mode=='physical'else a.baseline;host0,url=host(root);scope={'mode':mode,'runtime':str(root),'poseXYZYawPitchFovFixedExposure':pose,'exactRuntimeHashes':{str(i):sha(root/i)for i in ['render.js','main.js','surface-field.bin.gz','scene.bin.gz','world.json','lighting-profile.mjs']},'http':[],'errors':[],'failed':[],'passed':False};t=time.monotonic();ctx=browser.new_context(viewport={'width':a.width,'height':a.height},device_scale_factor=1);page=ctx.new_page();page.on('pageerror',lambda e:scope['errors'].append(str(e)));page.on('console',lambda e:scope['errors'].append(e.text)if e.type=='error'else None);page.on('requestfailed',lambda e:scope['failed'].append([e.url,e.failure]));page.on('response',lambda e:scope['http'].append([e.status,e.url]));
   try:
    url+='?qa=1'+('&hoshinoSolarDiag='+mode if mode in ['direct-off','spec-off']else '');page.goto(url,wait_until='domcontentloaded',timeout=90000);page.wait_for_function("window.YomichiQA&&YomichiQA.opticalPose&&document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=180000);scope['readySeconds']=time.monotonic()-t;ok=False
    for _ in range(50):
     z=page.evaluate('v=>{if(!YomichiQA.opticalPose(...v))return null;return {png:YomichiQA.capture(),state:YomichiQA.state()}}',pose)
     if z:ok=True;data=z;break
     time.sleep(.17)
    assert ok,'frame never submitted';state=data['state'];rr=state['renderer'];assert rr['glError']==0 and not rr['contextLost'];assert all(abs(state[k]-v)<1e-7 for k,v in zip(['x','y','z','yaw','pitch','fov','lockExposure'],pose));f=O/(mode+'.png');f.write_bytes(base64.b64decode(data['png'].split(',')[1]));assert Image.open(f).size==(a.width,a.height);rgb=np.array(Image.open(f).convert('RGB'));assert np.std(rgb)>8 and np.mean(rgb)>2,('empty canvas despite reported frame',mode,float(np.std(rgb)),float(np.mean(rgb)));scope.update(photoSHA256=sha(f),actualRenderer={k:rr.get(k)for k in ['frames','display','fb','hdrSamples','nativeWallAtlas','displayAllocations','contextLost','glError']},actualEyeXYZ=[state[k]for k in ['x','y','z']],passed=not scope['errors']and not scope['failed']and all(x[0]<400 for x in scope['http']));assert scope['passed'],scope['errors'];print(mode,'PASS',scope['photoSHA256'],scope['readySeconds'],flush=True)
   finally:
    allres[mode]=scope;(O/'report.json').write_text(json.dumps({'scope':'Private exact locked-camera matched shader-component diagnostic, not ordinary gameplay or actual exposure meter guarantee','cases':allres},indent=2));ctx.close();host0.shutdown();time.sleep(.2)
 finally:browser.close()
# Point-aligned luma comparison across matching pose; low-res actual photo is only source witness target, all new captures exact same high-res camera.
Q=json.load(open(R/'transport-v6/r7-room-audit/independent-physical-report.json'));W=[x for x in Q['points']if 'Hoshino'in x['view']];ims={m:np.array(Image.open(O/(m+'.png')).convert('RGB'),dtype=float)for m in allres};p=[];coef=np.array([.2126,.7152,.0722]);
for w in W:
 x,y=w['pixel'];X=round((x+.5)*a.width/480-.5);Y=round((y+.5)*a.height/320-.5);r={m:float(v[max(0,Y-1):Y+2,max(0,X-1):X+2].mean((0,1))@coef)for m,v in ims.items()};p.append({'sourcePhotoPixel':[x,y],'matchedStrongSample':[X,Y],'photoWitnessLuma':w['photoLuma'],'nativeActualPhysicalE':w['actualMeanEoverPiLuma'],'actualPhysicalSolar':[w['actualSunDiskVisibilityA'],w['actualSunDiskVisibilityB']],'luma':r})
q={'scope':'Private matched-camera diagnostic, exact same pose/fov/lock-exposure; no ordinary gameplay claim','allCasesPassed':all(z['passed']for z in allres.values()),'originalPhotoSHA256':m['sha256'],'evidence':allres,'sourceWallPixelComparisons':p};(O/'report.json').write_text(json.dumps(q,indent=2));print('complete',list(allres),flush=True)
