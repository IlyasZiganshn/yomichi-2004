#!/usr/bin/env python3
"""Independent no-query NIGHT/EVENING actual ordinary browser smoke.

Requires root's exclusive browser GO. Does not touch the sealed game.
Default is actual portrait Chromium touch emulation (not real iPhone/Safari).
All player controls are trusted native browser inputs; observers only read the
main WebGL view direction and real WebAudio decoder/source results.
"""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, unquote
from collections import Counter
import argparse, array, hashlib, json, math, os, sys, tempfile, threading, time, traceback, wave
from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE))
from walk_nav import Navigator

def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(Path(p).read_text())
def encode(x): return json.dumps(x,ensure_ascii=False,indent=2)+'\n'
CLOCK={'night':'2004-08-16T22:00:00+09:00','evening':'2004-08-16T18:20:00+09:00'}
FIELD={'night':('night-insects.mp3','63c2b795e026f60cbf2778a6ce455271006124ed1a7dbc69e394a0cb7b9ebd6c'),
       'evening':('higurashi.mp3','4f5f84c85b235ee9022ba76905092908ff6488a62b1be0426ca3c8555ee4fb4b')}
REQUIRED_NATIVE={'light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz','probe.json','probe.bin.gz',
                 'rough-ibl.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz',
                 'imports/ground-receivers.bin.gz','imports/irradiance.json','imports/district-specular.bin.gz'}
REQUIRED_HTTP={'night-sky-cube.mjs','night-sky-cube.json','night-sky-cube.bin.gz','lighting-profile.json','imports/irradiance.json','optical-module.js','index.html','main.js','render.js','lighting-profile.mjs','sky-angular.bin.gz',
               'imports/placements.json','world.json',
               'imports-render.mjs','imports-gltf.mjs','pocket-player.mjs','audio/game-audio.js'}
GOALS=[('gate',[13.6,23.05]),('open-sky',[23,23.95]),('suzuran-lamp',[29.0,23.75]),('alley',[34,23.95])]
SPAWN=[10.6,23.95]
FORBIDDEN=('resident-render','resident-life','photographer-render','photographer-life','/imports/residents/','kana-resident')
def no_actors(placement):
    ids=[m['id'] for m in placement['models'] if any(k in (m['id']+' '+m.get('url','')).lower() for k in ('resident','photographer','/people/'))]
    assert not ids,('people model in exact placement manifest',ids)

def route_check(root):
    world=load(root/'world.json'); placement=load(root/'imports/placements.json'); no_actors(placement)
    routes=[]; nav=Navigator(world,margin=.29,step=.14); here=SPAWN
    for label,goal in GOALS:
        path=nav.route(here,goal); assert path[-1]==goal
        routes.append({'label':label,'goal':goal,'staticPath':path,'pathMeters':sum(math.dist(x,y)for x,y in zip([here]+path[:-1],path))})
        here=goal
    lamps=[i for i in placement['instances'] if i['model']=='suzuran-light']; lamp=min(lamps,key=lambda i:math.dist([i['position'][0],i['position'][2]],GOALS[2][1]))
    assert lamp['position']==[29.4,.076,26.28] and lamp['scale']==1,('lamp source moved',lamp)
    gates=[i for i in placement['instances'] if i['model']=='kitahashi-gate']; assert len(gates)==1
    assert gates[0]['position']==[18.2,.045,23.95],gates
    import gzip,struct
    lm=next(m for m in placement['models']if m['id']=='suzuran-light')
    with gzip.open(root/'imports'/lm['url'],'rb')as f:
        hdr=f.read(20);size=struct.unpack_from('<I',hdr,12)[0];glb=json.loads(f.read(size))
    indices=[i for i,m in enumerate(glb['materials']) if m['name']=='MAT_SG_Light_suzuran-three']; assert len(indices)==1
    boxes=[glb['accessors'][p['attributes']['POSITION']] for m in glb['meshes'] for p in m['primitives'] if p.get('material')==indices[0]]
    low=min(b['min'][1] for b in boxes)+lamp['position'][1];high=max(b['max'][1] for b in boxes)+lamp['position'][1]
    assert 4.0<low<high<4.5
    return world,nav,{'worldSHA256':digest(root/'world.json'),'placementSHA256':digest(root/'imports/placements.json'),
        'spawn':SPAWN,'route':routes,'pathMeters':sum(r['pathMeters']for r in routes),
        'lamp':{'model':'suzuran-light','material':'MAT_SG_Light_suzuran-three','instance':lamp,'emitterYRange':[low,high],'lookTarget':[lamp['position'][0],(low+high)/2,lamp['position'][2]]},
        'gate':gates[0]}

def preflight(root,kind,manifest,native,expected):
    profile=load(root/'lighting-profile.json'); ps=digest(root/'lighting-profile.json')
    assert profile['kind']==kind and profile['localTime']==CLOCK[kind],profile
    assert profile['skyDisplaySHA256']==digest(root/'sky-display.bin.gz') and profile['skyAngularSHA256']==digest(root/'sky-angular.bin.gz')
    if kind=='night':
        assert profile['starInfo']['visibleStars']>0 and not profile['nightMoon']['included'] and profile['solarElevationDegrees']<0
    else: assert profile['solarElevationDegrees']>0 and profile['solarElevationDegrees']<10
    assert profile['emissiveOverrides'] and any(r['modelId']=='suzuran-light' and r['operating'] for r in profile['emissiveOverrides'])
    mr=load(manifest); ms=digest(manifest)
    assert ms==expected,('manifest mismatch',ms,expected)
    assert digest(root/'manifest.sha256.json')==ms
    files=mr['files']; n=load(native); ns=digest(native)
    assert n['status']=='PASS' and n['kind']==kind and n['profileSHA256']==ps and not n.get('diagnosticOnly')
    assert len(n['nativeReports'])>=6 and REQUIRED_NATIVE<=n['files'].keys()
    registered={'lighting-profile.json':ps,'sky-angular.bin.gz':profile['skyAngularSHA256'],'sky-display.bin.gz':profile['skyDisplaySHA256'],**n['files']}
    for rel,h in registered.items():
        f=root/rel; assert digest(f)==h==files[rel]['sha256'] and f.stat().st_size==files[rel]['bytes'],rel
    for rel in REQUIRED_HTTP:
        assert digest(root/rel)==files[rel]['sha256'] and (root/rel).stat().st_size==files[rel]['bytes'],rel
    field,fieldsha=FIELD[kind]; rel='audio/assets/'+field; cr=load(root/'audio/assets/FIELD-TIME-CREDITS.json')[field]
    assert cr['runtimeSHA256']==fieldsha==files[rel]['sha256']==digest(root/rel),rel
    assert field.removesuffix('.mp3') in (root/'audio/game-audio.js').read_text()
    return profile,files,{'profileSHA256':ps,'opticalManifestSHA256':ms,'nativeReceiptSHA256':ns,
        'canonicalGeometry':n['canonicalGeometry'],'nativeInputDigest':n['nativeInputDigest'],
        'nativeRequiredFileCount':len(registered),'profile':profile,'fieldRecording':{'path':rel,'sha256':fieldsha,'credit':cr}}

# The native methods still run with identical arguments and return values. No
# camera/time/audio state is assigned, and no fetch is intercepted or substituted.
OBS=r"""(()=>{
 let W=window.__modeWitness={seq:0,forward:null,eye:null,lost:0,events:[],created:[],revoked:[],decoded:[],sources:[],decodeErrors:[],meterSeconds:0,meterFrames:0,meterDts:[],musicGain:null,musicSource:null};
 let G=WebGL2RenderingContext.prototype,U=G.getUniformLocation,V=G.uniform3fv,F=G.uniform1f,L=new WeakMap;
 G.getUniformLocation=function(p,n){let result=U.apply(this,arguments);if(result&&(n==='eye'||n==='fw'||n==='dt'))L.set(result,n);return result};
 G.uniform3fv=function(l,x){const n=L.get(l);if(n==='eye')W.eye=Array.from(x).slice(0,3);if(n==='fw'){W.forward=Array.from(x).slice(0,3);W.seq++}return V.apply(this,arguments)};
 G.uniform1f=function(l,x){if(L.get(l)==='dt'&&Number.isFinite(x)){W.meterSeconds+=Math.min(4,Math.max(0,x));W.meterFrames++;if(W.meterDts.length<20000)W.meterDts.push(x)}return F.apply(this,arguments)};
 for(const k of ['click','keydown','keyup','pointerdown','pointerup','pointermove','mousemove','touchstart','touchmove','touchend','change'])
 document.addEventListener(k,e=>{if(!e.repeat&&W.events.length<20000)W.events.push([e.type,e.isTrusted,e.target?.closest?.('button,input,[id]')?.id||e.target?.id||e.target?.tagName||'',e.code||e.pointerType||'',e.movementX??null,e.movementY??null])},true);
 window.addEventListener('webglcontextlost',()=>W.lost++,true);
 let c=URL.createObjectURL,r=URL.revokeObjectURL;
 URL.createObjectURL=function(b){let x=c.call(URL,b);if(b instanceof File)W.created.push([x,b.name,b.size]);return x};
 URL.revokeObjectURL=function(u){W.revoked.push(String(u));return r.call(URL,u)};
 let B=BaseAudioContext.prototype,decode=B.decodeAudioData,known=new WeakMap;
 B.decodeAudioData=function(data,...args){
   let copy=data.slice(0), size=copy.byteLength, h=crypto.subtle.digest('SHA-256',copy).then(a=>Array.from(new Uint8Array(a),x=>x.toString(16).padStart(2,'0')).join(''));
   let promise=decode.call(this,data,...args);
   promise.then(b=>{let row={sha256:null,bytes:size,duration:b.duration,sampleRate:b.sampleRate,channels:b.numberOfChannels};
     known.set(b,row);W.decoded.push(row);h.then(x=>row.sha256=x)},e=>W.decodeErrors.push(String(e)));
   return promise;
 };
 let start=AudioBufferSourceNode.prototype.start;
 AudioBufferSourceNode.prototype.start=function(...a){
   let z=start.apply(this,a),row=known.get(this.buffer);
   if(row&&W.sources.length<3000)W.sources.push({decoded:row,loop:this.loop,when:a[0]??0,offset:a[1]??0});
   return z;
 };
 let C=window.AudioContext||window.webkitAudioContext,ms=C.prototype.createMediaElementSource,co=AudioNode.prototype.connect;
 C.prototype.createMediaElementSource=function(el){let n=ms.call(this,el);if(el.id==='local-media')W.musicSource=n;return n};
 AudioNode.prototype.connect=function(dst,...rest){if(this===W.musicSource&&dst instanceof GainNode)W.musicGain=dst;return co.call(this,dst,...rest)};
})()"""
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a): pass

def main(a):
    root=a.root.resolve()
    world,nav,plan=route_check(root)
    if a.route_only: print(encode({'routeOnly':True,'browserStarted':False,**plan}));return
    assert a.kind and a.native_receipt and a.expect_manifest
    manifest=root/'manifest.sha256.json'
    profile,manifest_files,seal=preflight(root,a.kind,manifest,a.native_receipt,a.expect_manifest)
    if a.preflight_only: print(encode({'preflightOnly':True,'browserStarted':False,**seal,'route':plan}));return
    out=a.out.resolve(); assert not out.exists() or not any(out.iterdir()),('new empty report dir required',out);out.mkdir(parents=True,exist_ok=True)
    assert not out.is_relative_to(root),'write evidence outside sealed game'
    oldReport=load(a.previous);assert oldReport['passed'] and oldReport['kind']=='night'
    previousPhotos={x['label']:x for x in oldReport['photos']}
    oldGoal=[previousPhotos[k]['actualBefore']for k in ('01-gate','02-open-sky-north','04-physical-suzuran-lamp','05-trading-alley')]
    global GOALS
    GOALS=[(g[0],[q['x'],q['z']])for g,q in zip(GOALS,oldGoal)]
    world,nav,plan=route_check(root)
    R={'previousBrowserReportSHA256':digest(a.previous),'actualPoseToleranceMeters':.16,'actualAngleToleranceRad':.08,'meterObservation':'actual submitted meter dt (clamped 0..4 in shader); no readback or hidden scene state','kind':a.kind,'passed':False,'ordinaryGameplay':True,'visualReviewRequired':True,
       'allVisualDefectsProvenAbsent':False,'physicalIPhoneSafariTested':False,'controls':a.controls,
       'profileSHA256':seal['profileSHA256'],'opticalManifestSHA256':seal['opticalManifestSHA256'],
       'nativeReceiptSHA256':seal['nativeReceiptSHA256'],'preflight':seal,'routePlan':plan,'checks':[],'photos':[],
       'requests':[],'http':[],'failures':[],'consoleErrors':[],'jsErrors':[],'navigation':[],'stages':[]}
    start_time=time.monotonic()
    def save():
        R['wallSeconds']=round(time.monotonic()-start_time,3)
        (out/'report.json').write_text(encode(R))
    def check(label,value,detail=None):
        R['checks'].append({'name':label,'passed':bool(value),'detail':detail})
        print(('PASS 'if value else 'FAIL ')+label, str(detail)[:320] if detail is not None else '',flush=True);save()
        assert value,(label,detail)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start()
    url=a.url or f'http://127.0.0.1:{server.server_port}/'
    assert url.endswith('/') and not urlsplit(url).query and not urlsplit(url).fragment
    R['entrypoint']=url
    temp=tempfile.TemporaryDirectory(prefix='yomichi-mode-diagnostic-')
    tone=[]
    # Synthetic nonmusical calibration signals only, outside game/outputs, never uploaded.
    for i,freq in enumerate((417,613)):
        p=Path(temp.name)/f'diagnostic-{i+1}.wav';sr=8000;n=sr*90
        with wave.open(str(p),'wb')as w:
            w.setparams((1,2,sr,0,'NONE','not compressed'))
            w.writeframes(array.array('h',(int(1000*math.sin(2*math.pi*freq*j/sr)*min(1,j/(sr*.02),(n-j)/(sr*.02))) for j in range(n))).tobytes())
        tone.append(str(p))
    try:
      with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
        touch=a.controls=='touch';W,H=(390,844)if touch else (a.width,a.height)
        ctx=b.new_context(viewport={'width':W,'height':H},device_scale_factor=1,is_mobile=touch,has_touch=touch,accept_downloads=True)
        try:
          ctx.add_init_script(OBS);p=ctx.new_page();p.set_default_timeout(30000);cd=ctx.new_cdp_session(p) if touch else None
          responses={};prefix=urlsplit(url).path
          def relative(u):
            z=urlsplit(u)
            if z.scheme not in ('http','https') or not u.startswith(url):return None
            return unquote(z.path[len(prefix):]) or 'index.html'
          def response(r):
            R['http'].append([r.status,r.url]);rel=relative(r.url)
            if rel and r.status<400:responses[rel]=r
          p.on('request',lambda q:R['requests'].append([q.method,q.url]))
          p.on('response',response)
          p.on('requestfailed',lambda q:R['failures'].append([q.url,q.failure]))
          p.on('pageerror',lambda e:R['jsErrors'].append(str(e)))
          p.on('console',lambda c:R['consoleErrors'].append(c.text)if c.type=='error'else None)
          p.on('framenavigated',lambda f:R['navigation'].append(f.url)if f==p.main_frame else None)
          p.goto(url,wait_until='domcontentloaded',timeout=90000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=240000)
          R['readySeconds']=round(time.monotonic()-start_time,3)
          check('ordinary exact entrypoint, no diagnostic hooks',p.url==url and p.evaluate('!window.YomichiQA'),p.url)
          check('actual rendered-profile date/time',p.locator('#walk-time').get_attribute('datetime')==CLOCK[a.kind],p.locator('#walk-time').inner_text())
          p.evaluate("async()=>{const m=await import(new URL('audio/game-audio.js',location.href));window.__modeAudioRead=m.statusAudio}")
          # Explicit read-only asset identity; recorded original browser requests
          # are separately required below, not confused with this manifest witness.
          remote=p.evaluate("""async()=>{let r=await fetch('manifest.sha256.json',{cache:'no-store'});if(!r.ok)throw Error(r.status);let x=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());return Array.from(new Uint8Array(x),i=>i.toString(16).padStart(2,'0')).join('')}""")
          check('actual HTTP local manifest exact',remote==a.expect_manifest,remote)
          def tap(s): (p.locator(s).tap() if touch else p.locator(s).click())
          def audio():return p.evaluate('__modeAudioRead()')
          def state():
            x=p.evaluate("""()=>{let a=__modeAudioRead(),w=__modeWitness;return {player:a.player,eye:w.eye,forward:w.forward,seq:w.seq,cover:!document.querySelector('#cover').hidden,visibility:document.visibilityState,clock:document.querySelector('#walk-time').dateTime,lost:w.lost,pointerLocked:!!document.pointerLockElement}}""")
            q=x['player'];x['x'],x['y'],x['z'],x['yaw']=q['x'],q['y'],q['z'],q['yaw'];x['pitch']=math.asin(max(-1,min(1,x['forward'][1])))if x['forward']else None;return x
          def media(): return p.evaluate("""()=>{let m=document.querySelector('#local-media'),w=__modeWitness;return {paused:m.paused,time:m.currentTime,duration:Number.isFinite(m.duration)?m.duration:null,src:m.currentSrc||m.getAttribute('src')||null,items:document.querySelectorAll('#track-list li').length,track:document.querySelector('#track-title').textContent,gain:w.musicGain?.gain.value??null,graphState:w.musicSource?.context.state??null}}""")
          def frames(n=1):
            old=p.evaluate('__modeWitness.seq');p.wait_for_function('v=>__modeWitness.seq>=v',arg=old+n,timeout=45000)
          def tick(n=1):p.evaluate('(n)=>new Promise(r=>{let k=0;function f(){if(++k>=n)r();else requestAnimationFrame(f)}requestAnimationFrame(f)})',n)
          def touch_event(ty,x=0,y=0,id=1):cd.send('Input.dispatchTouchEvent',{'type':ty,'touchPoints':[]if ty=='touchEnd'else[{'x':x,'y':y,'id':id,'radiusX':3,'radiusY':3}]})
          def wait_play():p.wait_for_function("!document.querySelector('#local-media').paused && document.querySelector('#local-media').currentTime>.2",timeout=30000)
          def close_player():tap('#player-close')if touch else p.keyboard.press('Escape')
          check('empty playlist, no default music',media()['paused']and media()['src']is None and media()['items']==0,media())
          tap('#player-cover')
          with p.expect_file_chooser(timeout=30000)as fc:tap('#add-music')
          fc.value.set_files(tone);p.wait_for_function("document.querySelectorAll('#track-list li').length===2")
          check('trusted chooser produced two local files, not autoplay',media()['items']==2 and media()['paused'],media())
          tap('#music-play');wait_play();check('actual local file playback via WebAudio gain and blob URL',media()['duration']>89 and media()['src'].startswith('blob:')and media()['gain']is not None,media())
          tap('#music-play');p.wait_for_function("document.querySelector('#local-media').paused")
          seek=p.locator('#music-seek');seek.focus();seek.press('Home')
          for _ in range(13):seek.press('ArrowRight')
          check('actual native media seek',abs(media()['time']-1.3)<.25,media())
          tap('#music-next');p.wait_for_function("document.querySelector('#track-title').textContent==='diagnostic-2' && document.querySelector('#local-media').duration>89")
          check('next track selected while paused',media()['paused'],media());tap('#music-play');wait_play();close_player()
          check('default entrance still Kitahashi',p.locator('#arrival').input_value()=='market')
          tap('#start');p.wait_for_function("document.querySelector('#cover').hidden && __modeAudioRead().state==='running'");frames(2)
          before=state()
          check('trusted Start, actual initial player position',math.dist([before['x'],before['z']],SPAWN)<.25 and not before['cover'] and not media()['paused'],before)
          # Closed-loop native motion. In touch mode there are no keyboard pose
          # controls: a real virtual joystick drag drives every route segment.
          held=set()
          def motion(want):
            nonlocal held
            for k in sorted(held-want):p.keyboard.up(k)
            for k in sorted(want-held):p.keyboard.down(k)
            held=set(want)
          def aim_yaw(y):
            for _ in range(120):
              d=(y-state()['yaw']+math.pi)%(2*math.pi)-math.pi
              if abs(d)<.095:motion(set());return
              motion({'ArrowRight'if d>0 else'ArrowLeft'});tick(3 if abs(d)>.7 else 1);motion(set())
            raise RuntimeError('trusted keyboard turning stalled')
          def walk_to(goal,tol=.09):
            cur=state();path=nav.route([cur['x'],cur['z']],goal)
            for pt in path:
              began=lastgood=time.monotonic();best=1e9
              if touch:
                box=p.locator('#stick').bounding_box();assert box and box['width']>=90
                cx,cy=box['x']+box['width']/2,box['y']+box['height']/2
                active=False
              try:
                while True:
                  s=state();dx,dz=pt[0]-s['x'],pt[1]-s['z'];d=math.hypot(dx,dz)
                  if d<tol:break
                  if d<best-.035:best=d;lastgood=time.monotonic()
                  if time.monotonic()-began>120 or time.monotonic()-lastgood>25:raise RuntimeError('trusted movement stalled '+str((pt,s,best)))
                  if touch:
                    yaw=s['yaw'];force=min(1,max(.30,d/.85));right=(math.cos(yaw)*dx+math.sin(yaw)*dz)/d;forward=(math.sin(yaw)*dx-math.cos(yaw)*dz)/d
                    touch_event('touchMove'if active else'touchStart',cx+32*force*right,cy-32*force*forward);active=True;tick(2 if d>1 else 1)
                  else:
                    dest=math.atan2(dx,-dz);err=(dest-s['yaw']+math.pi)%(2*math.pi)-math.pi
                    if abs(err)>.17:motion(set());aim_yaw(dest);continue
                    motion({'w','Shift'}if d>2.5 else {'w','c'}if d<.8 else {'w'});tick(2 if d>1 else 1)
              finally:
                if touch and active:touch_event('touchEnd')
                motion(set())
            frames(1);s=state();R['stages'].append({'goal':goal,'actual':s,'errorM':math.dist(goal,[s['x'],s['z']])});save();return s
          def aim(yaw,pitch):
            pitch=max(-1.15,min(1.17,pitch))
            if not touch:aim_yaw(yaw)
            px,py=W/2,H/2
            for _ in range(25):
                s=state();err_yaw=(yaw-s['yaw']+math.pi)%(2*math.pi)-math.pi;err_pitch=pitch-s['pitch']
                if abs(err_yaw)<.035 and abs(err_pitch)<.035:return s
                if touch:
                    x=max(-120,min(120,err_yaw/.0032));y=max(-195,min(195,-err_pitch/.0032))
                    touch_event('touchStart',px,py)
                    for i in range(1,5):touch_event('touchMove',px+x*i/4,py+y*i/4)
                    touch_event('touchEnd')
                else:
                    if abs(err_yaw)>.13:aim_yaw(yaw)
                    # Native mouse relative motion under pointer lock. Use
                    # recorded physical movementY; do not synthesize DOM events.
                    delta=max(-235,min(235,-err_pitch/.0016))
                    py+=delta;px=W/2
                    if not s['pointerLocked']:
                        p.mouse.move(W/2,H/2);p.mouse.down();p.mouse.move(W/2,H/2+delta,steps=3);p.mouse.up()
                    else:p.mouse.move(px,py,steps=3)
                frames(1)
            raise RuntimeError('trusted look direction stalled '+str((yaw,pitch,state())))
          def toward(target,pitchn=None):
            s=state();dx=target[0]-s['x'];dz=target[2]-s['z'];pitch=math.atan2(target[1]-s['y'],math.hypot(dx,dz))if pitchn is None else pitchn
            return aim(math.atan2(dx,-dz),pitch)
          def photo(label,settle=6.0):
            motion(set()); target=previousPhotos[label]['actualBefore']
            aim(target['yaw'],target['pitch']);frames(1)
            m0=p.evaluate('()=>({seconds:__modeWitness.meterSeconds,frames:__modeWitness.meterFrames})');wall0=time.monotonic()
            p.wait_for_function('t=>__modeWitness.meterSeconds>=t',arg=m0['seconds']+settle,timeout=90000)
            # Meet the real elapsed-time floor as well; this is natural
            # adaptation, not a simulated clock or meter texture readback.
            remain=settle-(time.monotonic()-wall0)
            if remain>0:p.wait_for_timeout(int(1000*remain))
            frames(1);s=state();m1=p.evaluate('()=>({seconds:__modeWitness.meterSeconds,frames:__modeWitness.meterFrames})')
            delta={'positionMeters':math.hypot(s['x']-target['x'],s['z']-target['z']),'yawRad':abs((s['yaw']-target['yaw']+math.pi)%(2*math.pi)-math.pi),'pitchRad':abs(s['pitch']-target['pitch'])}
            assert delta['positionMeters']<.16 and delta['yawRad']<.08 and delta['pitchRad']<.08,(label,delta)
            settling={'requestedSeconds':settle,'actualSubmittedMeterSeconds':m1['seconds']-m0['seconds'],'actualMeterFrames':m1['frames']-m0['frames'],'realWallSeconds':time.monotonic()-wall0,'noReadback':True}
            assert settling['actualSubmittedMeterSeconds']>=settle
            with p.expect_download(timeout=75000)as down:
              tap('#shot')if touch else p.keyboard.press('p')
            file=out/(label+'.png');down.value.save_as(str(file));im=Image.open(file).convert('RGB');stat=ImageStat.Stat(im);lohi=im.getextrema()
            # Informative only: a low-light sky can be genuinely dark. Native P
            # and actual view direction are the evidence; stars need visual review.
            expected='Yomichi-2004-08-16-'+('2200'if a.kind=='night'else'1820')+'.png'
            assert down.value.suggested_filename==expected,(expected,down.value.suggested_filename)
            assert im.width>=250 and im.height>=250 and file.stat().st_size>1500 and max(hi-lo for lo,hi in lohi)>1,('blank screenshot',label,lohi)
            row={'label':label,'file':file.name,'suggestedFilename':down.value.suggested_filename,'sha256':digest(file),'size':list(im.size),'byteCount':file.stat().st_size,
                'meanRGB':stat.mean,'rgbExtrema':lohi,'rgbStd':stat.stddev,'actualBefore':s,'actualAfter':state(),'trustedNativePhoto':True,'deltaVsOriginal':delta,'meterSettling':settling,'originalSHA256':previousPhotos[label]['sha256']}
            R['photos'].append(row);print('PHOTO',label,row['sha256'],flush=True);save();return row
          g=walk_to(GOALS[0][1]);check('ordinary movement with local player still playing',math.dist([g['x'],g['z']],[before['x'],before['z']])>2.1 and not media()['paused'],{'actual':g,'media':media()})
          tap('#pause')if touch else p.keyboard.press('Escape')
          p.wait_for_function("!document.querySelector('#cover').hidden && document.querySelector('#local-media').paused");mt=media()['time'];p.wait_for_timeout(400)
          check('ordinary pause freezes local media',abs(media()['time']-mt)<.1,media())
          tap('#start');p.wait_for_function("document.querySelector('#cover').hidden && !document.querySelector('#local-media').paused");frames(1)
          check('ordinary Continue resumes local media',abs(media()['time']-mt)<8,media())
          tap('#player-hud')if touch else p.keyboard.press('l')
          p.wait_for_selector('#pocket-player',state='visible');tap('#clear-music');p.wait_for_function("document.querySelector('#local-media').getAttribute('src')===null");check('local playlist cleared and paused',media()['items']==0 and media()['paused'],media());close_player()
          p.wait_for_function('__modeAudioRead().ready===47 && __modeAudioRead().expected===47 && Object.keys(__modeAudioRead().errors).length===0',timeout=90000)
          check('47/47 real field recordings decoded',audio()['ready']==47 and audio()['expected']==47, audio())
          # Verify actual insect BufferSource loop before captures: no substituted
          # file and no diagnostic signal qualifies as a scene sound.
          fieldsha=seal['fieldRecording']['sha256'];p.wait_for_function("h=>__modeWitness.sources.some(x=>x.loop&&x.decoded.sha256===h)",arg=fieldsha,timeout=40000)
          check('actual field insect playing spatial loop',bool(p.evaluate("h=>__modeWitness.sources.some(x=>x.loop&&x.decoded.sha256===h)",fieldsha)),{'field':seal['fieldRecording'],'activeLoops':audio()['active'],'masterPeakRecent':audio()['peak']})
          if a.kind=='night':check('closed night laundry has no active washer loop','washer'not in audio()['active'],audio()['active'])
          photo('01-gate',settle=6.)
          walk_to(GOALS[1][1]);photo('02-open-sky-north',settle=6.)
          photo('03-open-sky-east',settle=6.)
          walk_to(GOALS[2][1]);photo('04-physical-suzuran-lamp',settle=6.)
          walk_to(GOALS[3][1]);photo('05-trading-alley',settle=6.)
          photo('06-alley-reverse',settle=6.)
          check('real controlled upward sky-facing look (under canopy; open-sky tested separately)',R['photos'][1]['actualBefore']['pitch']>.96 and R['photos'][2]['actualBefore']['pitch']>.96)
          # Real user map and pause still available after changing camera view.
          if touch:
            tap('#pause');p.wait_for_function("!document.querySelector('#cover').hidden");tap('#map-cover')
          else:p.keyboard.press('m')
          p.wait_for_selector('.kh-map',state='visible')
          check('ordinary map image actually decoded',p.locator('.kh-map').evaluate('async img=>{await img.decode();return img.naturalWidth>0}'))
          if touch:p.locator('.kh-paper button',has_text='Вернуться на улицу').tap()
          else:p.keyboard.press('Escape')
          p.wait_for_selector('.kh-paper',state='hidden')
          if touch:tap('#start');p.wait_for_function("document.querySelector('#cover').hidden");frames(1)
          R['renderer']=p.evaluate("""()=>{let gl=document.querySelector('canvas').getContext('webgl2'),d=gl.getExtension('WEBGL_debug_renderer_info');return {name:d?gl.getParameter(d.UNMASKED_RENDERER_WEBGL):'undisclosed',glError:gl.getError(),contextLost:gl.isContextLost()}}""")
          R['final']=state();R['audio']=audio();R['witness']=p.evaluate("""()=>{let w=__modeWitness;return {events:w.events,created:w.created,revoked:w.revoked,decoded:w.decoded,sources:w.sources,decodeErrors:w.decodeErrors,lost:w.lost}}""")
          observed={}; audio_hashes=[]
          for rel,r in responses.items():
            if rel not in REQUIRED_HTTP and not (rel.startswith('audio/assets/')and rel.endswith('.mp3')):continue
            actual=sha(r.body());assert rel in manifest_files and actual==manifest_files[rel]['sha256'],('received bytes differ',rel,actual)
            observed[rel]={'sha256':actual,'status':r.status}
            if rel.startswith('audio/assets/')and rel.endswith('.mp3'):audio_hashes.append(actual)
          R['actualHttpHashes']=observed
          check('required scene/optics/profile modules delivered exact bytes',REQUIRED_HTTP<=observed.keys(),sorted(REQUIRED_HTTP-observed.keys()))
          check('all 47 actual field-response bytes match manifest and decoder inputs',len(audio_hashes)==47 and Counter(audio_hashes)==Counter(x['sha256']for x in R['witness']['decoded']) and not R['witness']['decodeErrors'],{'httpRecordings':len(audio_hashes),'realDecodes':len(R['witness']['decoded']),'fieldHash':fieldsha})
          old='audio/assets/cicada.mp3';check('pole-safe sky cube actually requested, old display sky not used',{'night-sky-cube.bin.gz','night-sky-cube.json','night-sky-cube.mjs'}<=observed.keys() and 'sky-display.bin.gz' not in responses and 'sky-display.json' not in responses,{'cube':observed.get('night-sky-cube.bin.gz'),'oldDisplayRequested':'sky-display.bin.gz' in responses})
          check('mode field recording received exact bytes, no daytime cicada request',seal['fieldRecording']['path']in observed and old not in observed,seal['fieldRecording']['path'])
          events=R['witness']['events']
          # App internally calls input.click() from the trusted Add gesture,
          # which emits one known untrusted click on the hidden file input. It
          # must not be mistaken for a harness-dispatched synthetic control.
          internal=[e for e in events if not e[1]and e[0]=='click'and e[2]=='music-files']
          unexpected_input=[e for e in events if not e[1]and e not in internal]
          R['knownAppGeneratedInput']=internal
          check('trusted actual chooser and photo controls, no test synthetic input',not unexpected_input and any(e[:3]==['click',True,'add-music']for e in events) and any(e[:3]==['change',True,'music-files']for e in events)and (any(e[0]=='pointerup'and e[1]and e[2]=='shot'for e in events)if touch else any(e[0]=='keydown'and e[1]and e[3]=='KeyP'for e in events)),{'events':len(events),'internalFilePickerClick':internal,'unexpectedUntrusted':unexpected_input})
          check('trusted actual look motion',any(e[0]=='touchmove'and e[1]for e in events) if touch else any(e[0]=='mousemove' and e[1]and abs(e[5]or 0)>0 for e in events))
          check('local File URLs created and revoked, no transfer',{z[1]for z in R['witness']['created']}=={'diagnostic-1.wav','diagnostic-2.wav'} and all(z[0].startswith('blob:')and z[0]in R['witness']['revoked']for z in R['witness']['created']),{'created':R['witness']['created'],'revoked':R['witness']['revoked']})
          R['externalRequests']=[v for v in R['requests']if not(v[1].startswith(url)or v[1].startswith('blob:')or v[1].startswith('data:'))]
          R['nonReadRequests']=[v for v in R['requests']if v[0]not in ('GET','HEAD')]
          R['actorRequests']=[v for v in R['requests']if any(k in v[1]for k in FORBIDDEN)]
          R['expectedRevokedBlobAborts']=[v for v in R['failures']if v[0]in R['witness']['revoked']and v[1]=='net::ERR_ABORTED']
          R['unexpectedFailures']=[v for v in R['failures']if v not in R['expectedRevokedBlobAborts']]
          check('no people, upload, external requests, or extra navigation',not(R['externalRequests']or R['nonReadRequests']or R['actorRequests'])and R['navigation']==[url],{'external':R['externalRequests'],'nonRead':R['nonReadRequests'],'actors':R['actorRequests'],'navigation':R['navigation']})
          check('no HTTP/JS/GL/context/audio failures',not R['unexpectedFailures']and not R['consoleErrors']and not R['jsErrors']and not any(x[0]>=400 for x in R['http'])and not R['renderer']['glError']and not R['renderer']['contextLost']and not R['witness']['lost']and not R['audio']['errors']and R['final']['visibility']=='visible',{'renderer':R['renderer'],'expectedBlobAborts':R['expectedRevokedBlobAborts'],'unexpected':R['unexpectedFailures'],'consoleErrors':R['consoleErrors'],'jsErrors':R['jsErrors']})
          R['passed']=True;R['technicalGate']='PASS';save()
        finally: ctx.close();b.close()
    except Exception as exc:
        R['exception']={'message':str(exc),'trace':traceback.format_exc()};save();raise
    finally:
        server.shutdown();server.server_close();temp.cleanup();save()
    # Deliberately not the release PASS wrapper: visual inspection is root's
    # distinct decision. This draft binds the unedited raw browser report.
    (out/'qa-draft.json').write_text(encode({'status':'BROWSER_PASS_VISUAL_REVIEW_REQUIRED','ordinaryGameplay':True,'kind':a.kind,
      'profileSHA256':R['profileSHA256'],'opticalManifestSHA256':R['opticalManifestSHA256'],'nativeReceiptSHA256':R['nativeReceiptSHA256'],
      'rawBrowserReportSHA256':digest(out/'report.json'),'rawBrowserReportFile':'report.json','visualReviewRequired':True}))
    print('ORDINARY TECHNICAL PASS, manual photo review required',str(out/'report.json'),flush=True)

if __name__=='__main__':
    P=argparse.ArgumentParser(description=__doc__);P.add_argument('root',type=Path);P.add_argument('out',type=Path,nargs='?',default=Path('/tmp/yomichi-mode-smoke'));P.add_argument('--previous',type=Path,default=BASE/'r7-night-rejected/ordinary-technical-pass.json');P.add_argument('--kind',choices=['night'],default='night');P.add_argument('--native-receipt',type=Path);P.add_argument('--expect-manifest');P.add_argument('--browser',default=os.environ.get('YOMI_TEST_CHROMIUM','/tmp/chromium'));P.add_argument('--url');P.add_argument('--controls',choices=['touch','desktop'],default='touch');P.add_argument('--width',type=int,default=720);P.add_argument('--height',type=int,default=480);P.add_argument('--route-only',action='store_true');P.add_argument('--preflight-only',action='store_true');main(P.parse_args())
