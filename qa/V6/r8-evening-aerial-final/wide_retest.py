#!/usr/bin/env python3
"""Short ordinary-source evening sky follow-up; run only with root browser GO.
Primary ordinary QA already tests walking/media/decoding; this checks open-sky
position at actual default spawn, outside the covered commercial arcade.
"""
from pathlib import Path
import sys
BASE=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(BASE/'mode-smoke-v6'))
from ordinary_mode_smoke import *
from night_visual_retest import OBS
P=argparse.ArgumentParser();P.add_argument('root',type=Path);P.add_argument('out',type=Path);P.add_argument('--native-receipt',type=Path,required=True);P.add_argument('--expect-manifest',required=True);P.add_argument('--previous',type=Path,default=BASE/'qa-v6/evening-open-sky-r7/report.json');a=P.parse_args()
root=a.root.resolve();out=a.out.resolve();assert not out.exists();out.mkdir(parents=True)
old=load(a.previous);assert old['passed'] and old['ordinaryGameplay'];prior={x['file']:x for x in old['photos']}
profile,files,seal=preflight(root,'evening',root/'manifest.sha256.json',a.native_receipt,a.expect_manifest)
R={'previousReportSHA256':digest(a.previous),'meterObservation':'actual submitted meter dt; no readback or hidden state','solarDirection':profile['solarDirection'],'solarElevationDegrees':profile['solarElevationDegrees'],'passed':False,'ordinaryGameplay':True,'purpose':'actual open-sky outside arcade; supplemental visual witness only','profileSHA256':seal['profileSHA256'],'opticalManifestSHA256':seal['opticalManifestSHA256'],'nativeReceiptSHA256':seal['nativeReceiptSHA256'],'photos':[],'http':[],'failures':[],'jsErrors':[],'requests':[]}
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{s.server_port}/';t0=time.monotonic()
def save():R['wallSeconds']=time.monotonic()-t0;(out/'report.json').write_text(encode(R))
try:
 with sync_playwright()as pw:
  b=pw.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']);W,H=720,600;c=b.new_context(viewport={'width':W,'height':H},has_touch=True,is_mobile=True,device_scale_factor=1,accept_downloads=True);c.add_init_script(OBS);p=c.new_page();cd=c.new_cdp_session(p)
  try:
   responses={}
   p.on('response',lambda q:responses.__setitem__(urlsplit(q.url).path.lstrip('/'),q) if q.url.startswith(url) and q.status<400 else None)
   p.on('pageerror',lambda e:R['jsErrors'].append(str(e)));p.on('console',lambda e:R['jsErrors'].append(e.text)if e.type=='error'else None);p.on('request',lambda q:R['requests'].append([q.method,q.url]));p.on('response',lambda q:R['http'].append([q.status,q.url]));p.on('requestfailed',lambda q:R['failures'].append([q.url,q.failure]))
   p.goto(url,wait_until='domcontentloaded',timeout=90000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=120000);assert p.url==url and p.evaluate('!window.YomichiQA')
   p.evaluate("async()=>{const m=await import(new URL('audio/game-audio.js',location.href));window.__modeAudioRead=m.statusAudio}")
   m=p.evaluate("""async()=>{let b=await(await fetch('manifest.sha256.json',{cache:'no-store'})).arrayBuffer();return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),i=>i.toString(16).padStart(2,'0')).join('')}""");assert m==a.expect_manifest
   p.locator('#start').tap();p.wait_for_function("document.querySelector('#cover').hidden && __modeAudioRead().state==='running'")
   def frame():
    old=p.evaluate('__modeWitness.seq');p.wait_for_function('n=>__modeWitness.seq>n',arg=old,timeout=40000)
   def state():
    d=p.evaluate('()=>({p:__modeAudioRead().player,forward:__modeWitness.forward,seq:__modeWitness.seq})');d['pitch']=math.asin(max(-1,min(1,d['forward'][1])));return d
   def touch(ty,x=0,y=0):cd.send('Input.dispatchTouchEvent',{'type':ty,'touchPoints':[]if ty=='touchEnd'else[{'x':x,'y':y,'id':1,'radiusX':3,'radiusY':3}]})
   frame();q=state();assert math.dist([q['p']['x'],q['p']['z']],SPAWN)<.25
   sun=profile['solarDirection'];west=math.atan2(sun[0],-sun[2])
   for label in ['01-actual-west-horizon','02-actual-west-open-sky','03-gate-approach-wide']:
    target=prior[label+'.png']['actual'];yaw=target['p']['yaw'];pitch=target['pitch']
    for _ in range(12):
     q=state();dy=(yaw-q['p']['yaw']+math.pi)%(2*math.pi)-math.pi;dp=pitch-q['pitch']
     if abs(dy)<.04 and abs(dp)<.04:break
     x=max(-260,min(260,dy/.0032));y=max(-205,min(205,-dp/.0032));cx=W/2;cy=H/2
     touch('touchStart',cx,cy)
     for i in range(1,5):touch('touchMove',cx+x*i/4,cy+y*i/4)
     touch('touchEnd');frame()
    else:raise RuntimeError('native look did not reach target')
    frame();m0=p.evaluate('()=>({seconds:__modeWitness.meterSeconds,frames:__modeWitness.meterFrames})');t=time.monotonic()
    p.wait_for_function('s=>__modeWitness.meterSeconds>=s',arg=m0['seconds']+5.6,timeout=90000)
    remain=5.6-(time.monotonic()-t)
    if remain>0:p.wait_for_timeout(int(remain*1000))
    frame();q=state();m1=p.evaluate('()=>({seconds:__modeWitness.meterSeconds,frames:__modeWitness.meterFrames})')
    settling={'requestedSeconds':5.6,'actualSubmittedMeterSeconds':m1['seconds']-m0['seconds'],'actualMeterFrames':m1['frames']-m0['frames'],'realWallSeconds':time.monotonic()-t}
    assert settling['actualSubmittedMeterSeconds']>=5.6
    delta={'positionMeters':math.hypot(q['p']['x']-target['p']['x'],q['p']['z']-target['p']['z']),'yawRad':abs((q['p']['yaw']-yaw+math.pi)%(2*math.pi)-math.pi),'pitchRad':abs(q['pitch']-pitch)}
    assert delta['positionMeters']<.03 and delta['yawRad']<.04 and delta['pitchRad']<.04,(label,delta)
    with p.expect_download(timeout=45000)as d:p.locator('#shot').tap()
    dst=out/(label+'.png');d.value.save_as(str(dst));assert d.value.suggested_filename=='Yomichi-2004-08-16-1820.png'
    im=Image.open(dst).convert('RGB');R['photos'].append({'file':dst.name,'sha256':digest(dst),'actual':q,'size':list(im.size),'meanRGB':ImageStat.Stat(im).mean,'rgbExtrema':im.getextrema(),'meterSettling':settling,'deltaVsOriginal':delta,'originalSHA256':prior[label+'.png']['sha256']});print(label,R['photos'][-1]['sha256'],flush=True);save()
   R['trustedLook']=p.evaluate("()=>__modeWitness.events.some(e=>e[0]==='touchmove'&&e[1])")
   R['renderer']=p.evaluate("()=>{const g=document.querySelector('canvas').getContext('webgl2');return{error:g.getError(),lost:g.isContextLost()}}")
   assert R['trustedLook'] and not any(R['renderer'].values()) and not R['jsErrors'] and not R['failures'] and all(q[0]<400 for q in R['http']) and all(q[0]in ('GET','HEAD')and q[1].startswith(url) for q in R['requests'])
   R['actualSkyHashes']={}
   for rel in ('sky-display.json','sky-display.bin.gz','sky-angular.bin.gz','lighting-profile.mjs','optical-module.js','render.js','aerial-perspective.mjs','imports-render.mjs','crossing-render.js'):
    actual=sha(responses[rel].body());assert actual==files[rel]['sha256'];R['actualSkyHashes'][rel]=actual
   R['passed']=True
  finally:c.close();b.close()
finally:s.shutdown();s.server_close();save()
