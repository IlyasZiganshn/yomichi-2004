#!/usr/bin/env python3
"""Targeted ordinary real-browser shoulder vs shoulder+linear-AA night A/B.
One browser slot, separate sequential contexts. No diagnostic query/pose/clock
writes. Same actual spawn star view; genuine live resize to portrait; ordinary
joystick to previous measured gate and alley. Live screen AND native P.
"""
from night_visual_retest import *
PREV_STREET=BASE/'qa-v6/night-live-r7-visualfix-v2/report.json'
PREV_SKY=BASE/'qa-v6/night-open-sky-r7-visualfix-v2/report.json'
ROOTS={
 'shoulder':('v6-r7-night-v3-shoulder-pages','a0945f9ea6c96310da331911dd45bf06f91b3f8ff39cde7b4c86998e2b0f3d74'),
 'aa':('v6-r7-night-v3-aa-pages','ade00068c0ecd0419b6c15cf32b96913cc85dd35a4d724629ba245d93e9807ba')}
NATIVE=BASE/'v6-r7-night-cook-cache/physical-profile-receipt-v6-r7-runtime-night.json'
OBS_AB=OBS.replace("meterDts:[]","meterDts:[],screenAA:null,viewUV:null,exposure:null").replace("F=G.uniform1f,L=", "F=G.uniform1f,F2=G.uniform2fv,L=").replace("n==='fw'||n==='dt'","n==='fw'||n==='dt'||n==='yScreenAA'||n==='viewUV'||n==='exposure'").replace("return F.apply(this,arguments)};", "if(L.get(l)==='yScreenAA')W.screenAA=x;if(L.get(l)==='exposure')W.exposure=x;return F.apply(this,arguments)};\n G.uniform2fv=function(l,x){if(L.get(l)==='viewUV')W.viewUV=Array.from(x).slice(0,2);return F2.apply(this,arguments)};")
def inputs(kind):
    rel,h=ROOTS[kind];root=BASE/rel
    profile,files,seal=preflight(root,'night',root/'manifest.sha256.json',NATIVE,h)
    for k in ('photographic.mjs','render.js','optical-module.js','night-sky-cube.bin.gz'):
        assert digest(root/k)==files[k]['sha256']
    w,nav,plan=route_check(root)
    return root,files,seal,w,nav
def target_rows():
    sky=load(PREV_SKY);street=load(PREV_STREET);assert sky['passed'] and street['passed']
    by={x['label']:x for x in street['photos']};sky=next(x for x in sky['photos']if x['file']=='01-actual-open-sky-east.png')
    targets=[{'label':'01-open-sky-east','target':[sky['actual']['p']['x'],sky['actual']['p']['z'],sky['actual']['p']['yaw'],sky['actual']['pitch']], 'oldFile':str(PREV_SKY.parent/sky['file']),'oldSha256':sky['sha256'],'viewport':[720,600],'settleSeconds':10.}]
    for num,label in [('02','01-gate'),('03','05-trading-alley'),('04','06-alley-reverse')]:
        s=by[label];q=s['actualBefore'];targets.append({'label':num+'-'+label[3:],'target':[q['x'],q['z'],q['yaw'],q['pitch']],'oldFile':str(PREV_STREET.parent/s['file']),'oldSha256':s['sha256'],'viewport':[390,844],'settleSeconds':6.})
    for t in targets:assert digest(t['oldFile'])==t['oldSha256']
    return targets

def case(pw,b,kind,out,target):
    root,files,seal,w,nav=inputs(kind);D=out/kind;D.mkdir(exist_ok=False)
    R={'passed':False,'kind':kind,'manifestSHA256':seal['opticalManifestSHA256'],'profileSHA256':seal['profileSHA256'],'nativeReceiptSHA256':seal['nativeReceiptSHA256'],
       'ordinaryGameplay':True,'visualReviewRequired':True,'physicalIPhoneSafariTested':False,'photos':[],'requests':[],'http':[],'errors':[],'badResponses':[],'failed':[],'navigation':[],
       'targetEvidence':target,'meterObservation':'actual submitted dt only, no readback','previousStreetReportSHA256':digest(PREV_STREET),'previousSkyReportSHA256':digest(PREV_SKY)}
    t0=time.monotonic()
    def save():R['wallSeconds']=time.monotonic()-t0;(D/'report.json').write_text(encode(R))
    srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)));threading.Thread(target=srv.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{srv.server_port}/';R['entrypoint']=url
    c=b.new_context(viewport={'width':720,'height':600},device_scale_factor=1,is_mobile=True,has_touch=True,accept_downloads=True)
    try:
        c.add_init_script(OBS_AB);p=c.new_page();cd=c.new_cdp_session(p);responses={}
        def res(q):
            R['http'].append([q.status,q.url])
            if q.status>=400:R['badResponses'].append([q.status,q.url])
            elif q.url.startswith(url):responses[urlsplit(q.url).path.lstrip('/')or'index.html']=q
        p.on('response',res);p.on('pageerror',lambda e:R['errors'].append(str(e)));p.on('console',lambda e:R['errors'].append(e.text)if e.type=='error'else None);p.on('request',lambda q:R['requests'].append([q.method,q.url]));p.on('requestfailed',lambda q:R['failed'].append([q.url,q.failure]));p.on('framenavigated',lambda f:R['navigation'].append(f.url)if f==p.main_frame else None)
        p.goto(url,wait_until='domcontentloaded',timeout=90000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=180000)
        assert p.url==url and p.evaluate('!window.YomichiQA') and p.locator('#walk-time').get_attribute('datetime')==CLOCK['night']
        p.evaluate("async()=>{let m=await import(new URL('audio/game-audio.js',location.href));window.__modeAudioRead=m.statusAudio}")
        mf=p.evaluate("""async()=>{let b=await(await fetch('manifest.sha256.json',{cache:'no-store'})).arrayBuffer();return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),i=>i.toString(16).padStart(2,'0')).join('')}""")
        assert mf==R['manifestSHA256'];R['readySeconds']=time.monotonic()-t0
        p.locator('#start').tap();p.wait_for_function("document.querySelector('#cover').hidden && __modeAudioRead().state==='running'")
        def frame():
            old=p.evaluate('__modeWitness.seq');p.wait_for_function('s=>__modeWitness.seq>s',arg=old,timeout=45000)
        def tick(n=1):p.evaluate('(n)=>new Promise(r=>{let k=0;function f(){if(++k>=n)r();else requestAnimationFrame(f)}requestAnimationFrame(f)})',n)
        def state():
            q=p.evaluate("""()=>{let a=__modeAudioRead(),w=__modeWitness,c=document.querySelector('canvas');return {p:a.player,eye:w.eye,fw:w.forward,seq:w.seq,meterSeconds:w.meterSeconds,meterFrames:w.meterFrames,screenAA:w.screenAA,viewUV:w.viewUV,exposure:w.exposure,canvasPixels:[c.width,c.height],viewport:[innerWidth,innerHeight],visible:document.visibilityState,cover:!document.querySelector('#cover').hidden,lost:w.lost}}""")
            q['pitch']=math.asin(max(-1,min(1,q['fw'][1])));return q
        def touch(t,x=0,y=0):
            cd.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[]if t=='touchEnd'else[{'x':x,'y':y,'id':1,'radiusX':3,'radiusY':3}]})
        frame();q=state();assert math.dist([q['p']['x'],q['p']['z']],SPAWN)<.03
        def aim(yaw,pitch):
            for _ in range(18):
                q=state();dy=(yaw-q['p']['yaw']+math.pi)%(2*math.pi)-math.pi;dp=pitch-q['pitch']
                if abs(dy)<.03 and abs(dp)<.03:return
                W,H=q['viewport'];cx,cy=W/2,H/2;dx=max(-min(260,W/2-26),min(min(260,W/2-26),dy/.0032));dz=max(-min(205,H/2-60),min(min(205,H/2-60),-dp/.0032))
                touch('touchStart',cx,cy)
                for i in range(1,5):touch('touchMove',cx+dx*i/4,cy+dz*i/4)
                touch('touchEnd');frame()
            raise RuntimeError('ordinary trusted look failed '+str((yaw,pitch,state())))
        def walk(goal):
            q=state();cur=[q['p']['x'],q['p']['z']]
            if math.dist(cur,goal)<.085:return
            for pt in nav.route(cur,goal):
                box=p.locator('#stick').bounding_box();assert box and box['width']>=90
                cx,cy=box['x']+box['width']/2,box['y']+box['height']/2;active=False;beg=good=time.monotonic();best=1e9
                try:
                    while True:
                        q=state();dx,dz=pt[0]-q['p']['x'],pt[1]-q['p']['z'];d=math.hypot(dx,dz)
                        if d<.085:break
                        if d<best-.03:best=d;good=time.monotonic()
                        if time.monotonic()-beg>160 or time.monotonic()-good>30:raise RuntimeError('actual joystick movement stalled '+str((goal,q,best)))
                        y=q['p']['yaw'];force=min(1,max(.3,d/.85));r=(math.cos(y)*dx+math.sin(y)*dz)/d;f=(math.sin(y)*dx-math.cos(y)*dz)/d
                        touch('touchMove'if active else'touchStart',cx+32*force*r,cy-32*force*f);active=True;tick(2 if d>1 else 1)
                finally:
                    if active:touch('touchEnd')
            frame()
        for i,T in enumerate(target):
            x,z,yaw,pitch=T['target'];q=state()
            if q['viewport']!=T['viewport']:
                # A real ordinary live viewport resize, never force renderer
                # scale, state, camera or adaptive quality. Match reference CSS px.
                p.set_viewport_size({'width':T['viewport'][0],'height':T['viewport'][1]})
                p.wait_for_function('v=>innerWidth===v[0]&&innerHeight===v[1]',arg=T['viewport'],timeout=30000);frame()
            if i>0:walk([x,z])
            aim(yaw,pitch);frame();q0=state();t1=time.monotonic();settle=T['settleSeconds']
            p.wait_for_function('t=>__modeWitness.meterSeconds>=t',arg=q0['meterSeconds']+settle,timeout=90000)
            remain=settle-(time.monotonic()-t1)
            if remain>0:p.wait_for_timeout(int(remain*1000))
            frame();q=state()
            err={'positionM':math.hypot(x-q['p']['x'],z-q['p']['z']),'yawRad':abs((yaw-q['p']['yaw']+math.pi)%(2*math.pi)-math.pi),'pitchRad':abs(pitch-q['pitch'])}
            assert err['positionM']<.16 and err['pitchRad']<.06 and err['yawRad']<.06,(T,err)
            assert q['meterSeconds']-q0['meterSeconds']>=settle and q['exposure']==-1 and q['screenAA']>0 and not q['cover'] and q['visible']=='visible'
            # Actual live screenshot with HUD intact (no overlays hidden). Native
            # P then captures same ordinary canvas, not a separate photo-only path.
            live=D/(T['label']+'-live.png');p.screenshot(path=str(live),timeout=60000,animations='disabled')
            q1=state()
            with p.expect_download(timeout=75000)as d:p.locator('#shot').tap()
            dst=D/(T['label']+'-P.png');d.value.save_as(str(dst));assert d.value.suggested_filename=='Yomichi-2004-08-16-2200.png'
            q2=state();im=Image.open(dst).convert('RGB');assert list(im.size)==q2['canvasPixels']
            row={'label':T['label'],'file':dst.name,'sha256':digest(dst),'liveFile':live.name,'liveSHA256':digest(live),
                'actualBeforeLive':q,'actualBeforeP':q1,'actualAfterP':q2,'target':T,'deltaVsV2':err,'actualSubmittedMeterSeconds':q['meterSeconds']-q0['meterSeconds'],'actualMeterFrames':q['meterFrames']-q0['meterFrames'],'actualWallSettling':time.monotonic()-t1,
                'PSize':list(im.size),'liveSize':list(Image.open(live).size),'meanRGB':ImageStat.Stat(im).mean}
            R['photos'].append(row);print(kind,T['label'],row['sha256'],err,q['viewUV'],flush=True);save()
        R['audio']=p.evaluate('__modeAudioRead()')
        assert R['audio']['ready']==R['audio']['expected']==47 and not R['audio']['errors']
        R['renderer']=p.evaluate("()=>{let g=document.querySelector('canvas').getContext('webgl2');let d=g.getExtension('WEBGL_debug_renderer_info');return {name:d?g.getParameter(d.UNMASKED_RENDERER_WEBGL):'unknown',error:g.getError(),lost:g.isContextLost()}}")
        R['witness']=p.evaluate("()=>({events:__modeWitness.events,decoded:__modeWitness.decoded,sources:__modeWitness.sources,lost:__modeWitness.lost})")
        assert not R['errors'] and not R['failed'] and not R['badResponses'] and not R['renderer']['error'] and not R['renderer']['lost'] and not R['witness']['lost'] and R['navigation']==[url]
        assert all(v[0]in('GET','HEAD')and v[1].startswith(url)for v in R['requests'])
        assert not any(k in u for _,u in R['requests']for k in FORBIDDEN)
        assert any(e[0]=='touchmove'and e[1]for e in R['witness']['events']) and any(e[0]=='pointerup'and e[1]and e[2]=='shot'for e in R['witness']['events'])
        required=REQUIRED_HTTP|{'photographic.mjs','audio/assets/night-insects.mp3'}
        R['actualHttpHashes']={}
        for k in required:
            value=sha(responses[k].body());assert value==files[k]['sha256'];R['actualHttpHashes'][k]=value
        assert 'sky-display.json'not in responses and 'sky-display.bin.gz'not in responses
        field=FIELD['night'][1];assert any(x['loop']and x['decoded']['sha256']==field for x in R['witness']['sources'])
        assert math.hypot(R['photos'][-1]['actualBeforeP']['p']['x']-SPAWN[0],R['photos'][-1]['actualBeforeP']['p']['z']-SPAWN[1])>22
        R['passed']=True;R['technicalGate']='TARGETED_ORDINARY_PASS_NOT_FULL_RELEASE_SMOKE'
    except BaseException as e:
        R['exception']={'error':str(e),'traceback':traceback.format_exc()};raise
    finally:c.close();srv.shutdown();srv.server_close();save()

if __name__=='__main__':
    P=argparse.ArgumentParser(description=__doc__);P.add_argument('out',type=Path);P.add_argument('--case',choices=['both','shoulder','aa'],default='both');P.add_argument('--preflight-only',action='store_true');a=P.parse_args();kinds=['shoulder','aa']if a.case=='both'else[a.case]
    targets=target_rows()
    for k in kinds:inputs(k)
    if a.preflight_only:
        print(encode({'browserStarted':False,'preflightPassed':kinds,'manifests':{k:ROOTS[k][1]for k in kinds},'targetRows':targets}));sys.exit(0)
    D=a.out.resolve();assert not D.exists();D.mkdir(parents=True)
    with sync_playwright()as w:
        b=w.chromium.launch(executable_path=os.environ.get('YOMI_TEST_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
        try:
            for k in kinds:case(w,b,k,D,targets)
        finally:b.close()
    print('Targeted ordinary technical PASS; visual review required, not release wrapper.',flush=True)
