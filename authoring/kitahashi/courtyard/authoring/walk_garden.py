import os
"""An ordinary Start, trusted touchscreen joystick, ordinary KeyE and pause. Diagnostic pose API is absent: observe the ordinary game's real Web Audio listener."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
import argparse,json,math,threading,time,sys,traceback,base64
p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('route',type=Path);p.add_argument('--w',type=int,default=400);p.add_argument('--h',type=int,default=280);p.add_argument('--survey',type=Path);p.add_argument('--browser',default=os.environ.get('CHROMIUM_EXECUTABLE') or None);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
r={'lab':f'Chromium emulated touch, software SwiftShader, {a.w}x{a.h}, not Safari or user device','method':'Native Start/touchstick/KeyE/pause, unmodified ordinary URL, read-only Audio listener. No QA hooks, teleport or pose.', 'http':0,'bad':[],'failed':[],'js':[],'waypoints':[]}
class H(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(a.root.resolve())));threading.Thread(target=s.serve_forever,daemon=True).start();clk=time.monotonic()
def save():r['seconds']=round(time.monotonic()-clk,3);(a.out/'on-foot.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
import hashlib
r['currentBuildSha256']={n:hashlib.sha256((a.root/n).read_bytes()).hexdigest() for n in ['index.html','world.json','main.js','render.js','imports/placements.json','garden-ground.mjs','imports/irradiance.json','imports/district-specular.bin.gz','manifest.sha256.json'] if (a.root/n).is_file()}
route=json.loads(a.route.read_text())['route']
try:
 with sync_playwright() as pl:
  b=pl.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']);c=b.new_context(viewport={'width':a.w,'height':a.h},accept_downloads=True,has_touch=True,is_mobile=True,device_scale_factor=1);g=c.new_page();cd=c.new_cdp_session(g)
  g.on('pageerror',lambda e:r['js'].append(str(e)));g.on('requestfailed',lambda v:r['failed'].append([v.failure,v.url]))
  def resp(v):
   r['http']+=1
   if v.status>=400:r['bad'].append([v.status,v.url])
  g.on('response',resp);g.goto('http://127.0.0.1:%d/'%s.server_port,wait_until='domcontentloaded',timeout=170000);g.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=170000);assert g.evaluate('!window.YomichiQA');r['ready_s']=round(time.monotonic()-clk,2);print('ready',r['ready_s'],flush=True)
  g.locator('#settings summary').tap(force=True);g.locator('#quality').select_option('0.7');g.locator('#settings summary').tap(force=True);g.evaluate("""async()=>{const {gardenGround}=await import('./garden-ground.mjs');const {statusAudio}=await import('./audio/game-audio.js');window.gardenAudio=statusAudio;window.steps=[];window.toasts=[];window.events={};const counts=e=>{const k=e.type+':'+(e.isTrusted?'trusted':'script')+(e.code?':'+e.code:'');window.events[k]=(window.events[k]||0)+1};for(const t of ['pointerdown','pointerup','touchstart','keydown','click'])document.addEventListener(t,counts,true);const e=document.querySelector('#toast');new MutationObserver(()=>{if(e.textContent)window.toasts.push(e.textContent)}).observe(e,{subtree:true,childList:true,characterData:true});function sample(){let st=gardenAudio(),a=st.player,p=steps.at(-1);if(document.querySelector('#cover').hidden&&st.walkSeconds>0&&st.ready>0&&(!p||p[0]!=a.x||p[1]!=a.z))steps.push([a.x,a.z,gardenGround(a.x,a.z)?1:0]);requestAnimationFrame(sample)}requestAnimationFrame(sample)}""");g.locator('#start').tap(force=True);g.wait_for_function("document.querySelector('#cover').hidden");g.wait_for_function("gardenAudio().ready>0&&gardenAudio().walkSeconds>0&&Math.abs(gardenAudio().player.x-10.6)<.15",timeout=65000)
  def pos():return g.evaluate('()=>{let s=gardenAudio().player;return [s.x,s.z,s.yaw]}')
  r['start']=pos();bd=g.locator('#stick').bounding_box();cx=bd['x']+bd['width']/2;cy=bd['y']+bd['height']/2
  def touch(ty,x=0,y=0):
   cd.send('Input.dispatchTouchEvent',{'type':ty,'touchPoints':[] if ty=='touchEnd' else [{'x':x,'y':y,'radiusX':3,'radiusY':3,'id':1}]})
  down=False
  def stop():
   global down
   if down:touch('touchEnd');down=False
  def aim(x,z):
   X,Z,yaw=pos();heading=math.atan2(x-X,-(z-Z));delta=(heading-yaw+math.pi)%(2*math.pi)-math.pi
   for j in range(10):
    if abs(delta)<.065:break
    dx=max(-132.,min(132.,delta/(.00064*5)));touch('touchStart',208,112);touch('touchMove',208+dx,112);touch('touchEnd');g.wait_for_function('(last)=>Math.abs(gardenAudio().player.yaw-last)>.012',arg=yaw,timeout=8500);X,Z,yaw=pos();delta=(heading-yaw+math.pi)%(2*math.pi)-math.pi
  def interact(i):
   stop();aim(*( [11.97,21.06]if i==2 else[20.70,10.54]));g.wait_for_timeout(120);label=g.locator('#use').inner_text(timeout=6000);print('read',i,label,flush=True);g.keyboard.press('KeyE');text=g.locator('#toast').text_content(timeout=6000);r.setdefault('read',[]).append([i,label,text]);return text
  for ix,(x,z) in enumerate(route):
   t0=time.monotonic();best=1e5;tick=0
   while 1:
    X,Z,yaw=pos();dx=x-X;dz=z-Z;d=math.hypot(dx,dz)
    if d<(.085 if ix in [2,3,4,5,6,18,19,20] else .13):break
    if time.monotonic()-t0>85:raise RuntimeError('Stalled %i: actual %s target %s best=%s'%(ix,[X,Z],[x,z],best))
    best=min(d,best);gain=min(1,d/.63);A=(dx*math.cos(yaw)+dz*math.sin(yaw))/d*gain;F=(dx*math.sin(yaw)-dz*math.cos(yaw))/d*gain
    if not down:touch('touchStart',cx,cy);down=True
    touch('touchMove',cx+A*32,cy-F*32);g.wait_for_timeout(90);tick+=1
   stop();r['waypoints'].append({'index':ix,'target':[x,z],'actual':[round(X,4),round(Z,4)],'errorM':round(d,4),'s':round(time.monotonic()-clk,2)});print('WP',ix,[round(X,3),round(Z,3)],flush=True);save()
   if ix in [2,16]:interact(ix)
   if ix in [3,7,11,14,18,21]:
    goal=route[min(len(route)-1,ix+2)];aim(*goal)
   if ix==13:
    # Ordinary documented P action while standing below the canopy; verify the actual downloadable image.
    with g.expect_download(timeout=40000) as qn:g.keyboard.press('KeyP')
    shot=qn.value;dst=a.out/'native-P-garden.png';shot.save_as(str(dst));from PIL import Image,ImageStat
    pi=Image.open(dst).convert('RGB');assert max(ImageStat.Stat(pi.resize((48,32))).stddev)>5
    import hashlib
    r['nativePhoto']={'filename':shot.suggested_filename,'size':pi.size,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'ordinaryKeyP':True}
   if ix in [9,13,16]:
    # A native framebuffer held by the ordinary camera, no re-posing.
    sf=a.out/('ordinary-%02d.png'%ix);g.screenshot(path=str(sf),timeout=18000)
    from PIL import Image,ImageStat
    assert max(ImageStat.Stat(Image.open(sf).convert('RGB').resize((45,30))).stddev)>7
  stop();r['finish']=pos();r['observed']=g.evaluate('({toasts,events,steps})');q=r['observed'].pop('steps');(a.out/'actual-footfalls.json').write_text(json.dumps(q,separators=(',',':')));dist=[math.hypot(A[0]-B[0],A[1]-B[1])for A,B in zip(q,q[1:])];r['changeFrames']=len(q);
  if a.survey:
   from PIL import Image
   import numpy as np
   from scipy.ndimage import distance_transform_edt
   cm=np.asarray(Image.open(a.survey).convert('L'));ed=distance_transform_edt(1-cm/255)/80;xy=np.array(q)[:,:2];clear=ed[np.clip(((xy[:,1]-4)*80).astype(int),0,ed.shape[0]-1),np.clip(((xy[:,0]-9)*80).astype(int),0,ed.shape[1]-1)];r['minSixSliceRenderedClearanceM']=round(float(clear.min()),4);r['closestFootfallXY']=xy[int(clear.argmin())].round(4).tolist();assert r['minSixSliceRenderedClearanceM']>=.21
  r['distanceM']=round(sum(dist),4);r['maxFrameDisplacementM']=round(max(dist),5);r['gravelSamples']=sum(i[2]for i in q);r['maxWaypointError']=max(i['errorM']for i in r['waypoints']);r['glLost']=g.evaluate("document.querySelector('canvas').getContext('webgl2').isContextLost()");g.locator('#pause').tap(force=True);r['paused']=not g.evaluate("document.querySelector('#cover').hidden");g.locator('#start').tap(force=True);r['resumed']=g.evaluate("document.querySelector('#cover').hidden");sta=g.evaluate('gardenAudio()');r['audio']={'ready':sta['ready'],'expected':sta['expected'],'errors':sta['errors'],'events':sta['events']};r['gravelStepsPlayed']=sum(v for k,v in sta['events'].items()if k.startswith('gravel'));assert r['gravelStepsPlayed']>12 and not sta['errors'];assert r['distanceM']>35 and max(dist)<.235 and r['gravelSamples']>90 and len(r['read'])==2 and r['paused'] and r['resumed'] and not(r['bad']or r['failed']or r['js']or r['glLost']);assert any('Скамейки' in v for v in r['observed']['toasts'])and any('вторую калитку'in v for v in r['observed']['toasts']);r['observed']['events']=g.evaluate('window.events');r['allInputsTrusted']=not any(':script' in k for k in r['observed']['events']);assert r['allInputsTrusted'] and r['observed']['events'].get('keydown:trusted:KeyE',0)>=2;assert r['observed']['events'].get('keydown:trusted:KeyP',0)==1;r['passed']=True;b.close()
except Exception as e:r['passed']=False;r['exception']=str(e);traceback.print_exc();raise
finally:save();s.shutdown()
