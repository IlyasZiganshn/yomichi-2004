"""Ordinary actual-browser UI/player test on a disposable playable clone.

Uses synthetic non-musical diagnostic PCM files only. Browser must be assigned
exclusive by the release owner. Never modifies the game or sends any file.
"""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import argparse,threading,time,json,math,os,tempfile,wave,array,traceback
p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('--only',choices=['desktop','mobile']);a=p.parse_args()
root=a.root.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
server_requests=[]
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):server_requests.append(['GET',self.path]);return super().do_GET()
 def do_HEAD(self):server_requests.append(['HEAD',self.path]);return super().do_HEAD()
 def do_POST(self):server_requests.append(['POST',self.path]);return super().send_error(405)
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)));threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
report={'passed':False,'entrypoint':url,'cases':{},'failures':[]}
# Diagnostic signals, not music or game assets: two quiet fixed-frequency sine
# WAVs, short volume ramp at edges, no internet or uploaded user material.
tmp=tempfile.TemporaryDirectory(prefix='yomichi-ui-tone-');files=[]
for k,freq,secs in [(1,417,35),(2,613,38)]:
 path=Path(tmp.name)/f'diagnostic-{k}.wav';sr=12000;n=sr*secs;samples=array.array('h',(int(2200*math.sin(2*math.pi*freq*i/sr)*min(1,i/(sr*.02),(n-i)/(sr*.02))) for i in range(n)))
 with wave.open(str(path),'wb') as wf:wf.setparams((1,2,sr,0,'NONE','not compressed'));wf.writeframes(samples.tobytes())
 files.append(str(path))
obs="""(()=>{
 window.__uiWitness={events:[],blobCreated:[],blobRevoked:[],musicGain:null,musicSource:null};
 const w=__uiWitness,on=(e)=>{w.events.push([e.type,e.isTrusted,e.target?.id||e.target?.tagName,e.code||e.pointerType||''])}
 for(const k of ['click','keydown','keyup','pointerdown','pointerup','change'])document.addEventListener(k,on,true);
 const create=URL.createObjectURL,revoke=URL.revokeObjectURL;
 URL.createObjectURL=function(b){const u=create.call(URL,b);if(b instanceof File)w.blobCreated.push([u,b.name,b.size]);return u};
 URL.revokeObjectURL=function(u){w.blobRevoked.push(String(u));return revoke.call(URL,u)};
 const C=window.AudioContext||window.webkitAudioContext;
 if(C){const make=C.prototype.createMediaElementSource;C.prototype.createMediaElementSource=function(el){const n=make.call(this,el);if(el.id==='local-media')w.musicSource=n;return n};
 const connect=AudioNode.prototype.connect;AudioNode.prototype.connect=function(dst,...rest){if(this===w.musicSource&&dst instanceof GainNode)w.musicGain=dst;return connect.call(this,dst,...rest)}}
})()"""
def attach(page,case):
 case.update({'errors':[],'failed':[],'http':[],'requests':[],'consoleErrors':[],'checks':[]})
 page.on('pageerror',lambda e:case['errors'].append(str(e)))
 page.on('requestfailed',lambda q:case['failed'].append([q.url,q.failure]))
 page.on('request',lambda q:case['requests'].append([q.method,q.url]))
 page.on('response',lambda e:case['http'].append([e.status,e.url]))
 page.on('console',lambda c:case['consoleErrors'].append(c.text) if c.type=='error' else None)
def check(case,name,condition,detail=None):
 assert condition,(name,detail)
 case['checks'].append({'name':name,'detail':detail})
 print(name,detail if detail is not None else '',flush=True)
def st(page):return page.evaluate("""()=>{const a=document.querySelector('#local-media'),w=__uiWitness;return {paused:a.paused,ended:a.ended,time:a.currentTime,duration:Number.isFinite(a.duration)?a.duration:null,src:a.currentSrc||a.getAttribute('src')||null,srcAttribute:a.getAttribute('src'),track:document.querySelector('#track-title').textContent,list:document.querySelectorAll('#track-list li').length,volume:a.volume,gain:w.musicGain?.gain.value??null,musicGraphState:w.musicSource?.context.state??null,contextOpen:document.querySelector('#pocket-player').open,cover:!document.querySelector('#cover').hidden,ind:!document.querySelector('#player-indicator').hidden}}""")
def audio(page):return page.evaluate("async()=>{const a=await import('./audio/game-audio.js');const s=a.statusAudio();return {player:s.player,volume:s.atmosphereVolume,enabled:s.enabled,state:s.state}}")
def pos(page):return audio(page)['player']
def distance(a,b):return math.hypot(a['x']-b['x'],a['z']-b['z'])
def load(page,case):
 page.goto(url,wait_until='domcontentloaded',timeout=90000)
 page.wait_for_function("!document.querySelector('#start').disabled",timeout=150000)
 check(case,'ordinary load, start enabled',page.locator('#start').inner_text()=='Начать прогулку',page.locator('#status').inner_text())
 check(case,'no default track or autoplay',st(page)['src'] is None and st(page)['paused'] and st(page)['list']==0,st(page))
def native_files(page,touch,paths):
 with page.expect_file_chooser(timeout=25000) as chooser:
  (page.tap if touch else page.click)('#add-music')
 chooser.value.set_files(paths)
 page.wait_for_function(f"document.querySelectorAll('#track-list li').length==={len(paths)}")
def wait_play(page):page.wait_for_function("!document.querySelector('#local-media').paused && document.querySelector('#local-media').currentTime>0.2",timeout=30000)
def validation(page,case):
 case['renderer']=page.evaluate("""()=>{const g=document.querySelector('canvas').getContext('webgl2'),d=g.getExtension('WEBGL_debug_renderer_info');return {name:d?g.getParameter(d.UNMASKED_RENDERER_WEBGL):'unknown',error:g.getError(),lost:g.isContextLost()}}""")
 case['witness']=page.evaluate("()=>({events:__uiWitness.events,created:__uiWitness.blobCreated,revoked:__uiWitness.blobRevoked})")
 external=[x for x in case['requests'] if not (x[1].startswith(url) or x[1].startswith('blob:') or x[1].startswith('data:'))]
 writes=[x for x in case['requests'] if x[0] not in ['GET','HEAD']]
 people=[x for x in case['http'] if any(k in x[1] for k in ['resident-render','resident-life','photographer-render','photographer-life','/imports/residents/'])]
 check(case,'no file upload, external requests or people models',not external and not writes and not people,{'external':external,'writes':writes,'people':people})
 case['expectedBlobAborts']=[x for x in case['failed'] if x[0] in case['witness']['revoked'] and x[1]=='net::ERR_ABORTED'];unexpected=[x for x in case['failed'] if x not in case['expectedBlobAborts']];check(case,'no JS, HTTP or GL errors',not case['errors'] and not unexpected and not [x for x in case['http'] if x[0]>=400] and not case['renderer']['error'] and not case['renderer']['lost'],{'renderer':case['renderer'],'errors':case['errors'],'unexpectedFailed':unexpected,'expectedRevokedBlobAbortCount':len(case['expectedBlobAborts'])})
 check(case,'trusted interaction',any(x[1] and x[0]=='click' and x[2]=='add-music' for x in case['witness']['events']) and any(x[1] and x[0]=='change' and x[2]=='music-files' for x in case['witness']['events']),[x for x in case['witness']['events'] if x[2]=='music-files'])
 check(case,'blob-local source and revocation',all(x[0].startswith('blob:') for x in case['witness']['created']) and len(case['witness']['created'])>=1 and len(case['witness']['revoked'])>=1,{'created':len(case['witness']['created']),'revoked':len(case['witness']['revoked'])})
def shot(page,name):page.screenshot(path=str(out/(name+'.png')),timeout=45000,animations='disabled')
try:
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path=os.environ.get('YOMI_TEST_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
  if a.only!='mobile':
   d=report['cases']['desktop']={};c=b.new_context(viewport={'width':860,'height':590},accept_downloads=True,device_scale_factor=1);c.add_init_script(obs);page=c.new_page();attach(page,d);load(page,d);shot(page,'desktop-cover')
   page.click('#player-cover');check(d,'player accessible before walk',st(page)['contextOpen']);native_files(page,False,files)
   check(d,'2-file playlist selected without autoplay',st(page)['list']==2 and st(page)['paused'] and st(page)['track']=='diagnostic-1',st(page))
   page.click('#music-play');wait_play(page);check(d,'actual audio source, duration and playback',st(page)['duration']>34 and st(page)['src'].startswith('blob:') and st(page)['gain'] is not None,st(page));shot(page,'desktop-player')
   page.click('#music-play');page.wait_for_function("document.querySelector('#local-media').paused")
   seek=page.locator('#music-seek');seek.focus();seek.press('Home')
   for i in range(13):seek.press('ArrowRight')
   page.wait_for_timeout(200);check(d,'native keyboard seek to 1.3 seconds',abs(st(page)['time']-1.3)<.25,st(page))
   page.locator('#music-volume').focus();page.keyboard.press('Home')
   for i in range(23):page.keyboard.press('ArrowRight')
   page.wait_for_timeout(300);check(d,'native independent music gain 23%',abs(st(page)['gain']-.23)<.02,st(page))
   page.click('#music-next');page.wait_for_function("document.querySelector('#track-title').textContent==='diagnostic-2' && document.querySelector('#local-media').duration>37")
   check(d,'next selects second local file while paused',st(page)['paused'],st(page))
   page.click('#music-prev');page.wait_for_function("document.querySelector('#track-title').textContent==='diagnostic-1'")
   page.click('#music-play');wait_play(page);page.keyboard.press('Escape');check(d,'Escape closes player',not st(page)['contextOpen'])
   page.click('#start');page.wait_for_function("document.querySelector('#cover').hidden");page.wait_for_timeout(1500)
   before=pos(page);page.keyboard.down('w');page.wait_for_timeout(4200);page.keyboard.up('w');after=pos(page)
   check(d,'ordinary walking with music',distance(before,after)>.4 and not st(page)['paused'],{'distance':distance(before,after),'media':st(page)})
   page.keyboard.press('l');page.wait_for_selector('#pocket-player',state='visible');p1=pos(page);t1=st(page)['time'];page.keyboard.down('w');page.wait_for_timeout(1000);page.keyboard.up('w');p2=pos(page)
   check(d,'player modal does not move player while music advances',distance(p1,p2)<.02 and st(page)['time']>t1+.1,{'distance':distance(p1,p2),'mediaDelta':st(page)['time']-t1})
   page.click('#music-next');page.wait_for_function("document.querySelector('#track-title').textContent==='diagnostic-2' && !document.querySelector('#local-media').paused")
   page.keyboard.press('Escape');page.keyboard.press('m');page.wait_for_selector('.kh-map',state='visible')
   check(d,'map native shortcut',page.locator('.kh-map').is_visible());page.keyboard.press('Escape')
   page.keyboard.press('j');page.wait_for_selector('.kh-journal',state='visible');check(d,'journal shortcut',page.locator('.kh-journal').is_visible());page.keyboard.press('Escape')
   with page.expect_download(timeout=45000) as download:page.keyboard.press('p')
   png=out/'ordinary-photo.png';download.value.save_as(str(png));check(d,'ordinary photo download',png.stat().st_size>10000,png.stat().st_size)
   page.keyboard.press('Escape');page.wait_for_selector('#cover',state='visible');page.wait_for_function("document.querySelector('#local-media').paused");stop_time=st(page)['time'];page.wait_for_timeout(500)
   check(d,'game pause also pauses music without time jump',abs(st(page)['time']-stop_time)<.1,st(page))
   page.click('#settings summary')
   page.locator('#ambience-level').focus();page.keyboard.press('Home')
   for i in range(37):page.keyboard.press('ArrowRight')
   check(d,'atmosphere independent from music gain',abs(audio(page)['volume']-.37)<.015 and abs(st(page)['gain']-.23)<.02,{'game':audio(page),'media':st(page)})
   check(d,'root camera checkbox retained',page.locator('#headbob').is_visible());shot(page,'desktop-settings')
   page.click('#start');page.wait_for_function("document.querySelector('#cover').hidden && !document.querySelector('#local-media').paused",timeout=30000)
   check(d,'Continue resumes intended music',abs(st(page)['time']-stop_time)<5 and not st(page)['paused'],st(page));shot(page,'desktop-hud')
   page.keyboard.press('l');page.wait_for_selector('#pocket-player',state='visible');page.click('#clear-music');page.wait_for_function("document.querySelector('#local-media').getAttribute('src')===null && document.querySelector('#local-media').networkState===0",timeout=10000);check(d,'clear revokes and empties local files',st(page)['list']==0 and st(page)['paused'] and st(page)['srcAttribute'] is None,st(page));page.keyboard.press('Escape')
   validation(page,d);d['passed']=True;c.close()
  if a.only!='desktop':
   # One real browser, second context, physical viewport in CSS px; touch
   # emulation is not a claim of Safari/physical iPhone verification.
   m=report['cases']['mobile']={};c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,accept_downloads=True);c.add_init_script(obs);page=c.new_page();attach(page,m);load(page,m);shot(page,'portrait-cover')
   page.tap('#player-cover');native_files(page,True,[files[0]]);page.tap('#music-play');wait_play(page)
   check(m,'portrait actual file picker + music playback',st(page)['duration']>34 and st(page)['src'].startswith('blob:'),st(page));shot(page,'portrait-player')
   bounds=page.evaluate("()=>{const x=document.querySelector('#pocket-player'),r=x.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height,scroll:x.scrollWidth,client:x.clientWidth,inner:[innerWidth,innerHeight]}}")
   check(m,'portrait dialog fits viewport without horizontal scrolling',bounds['x']>=0 and bounds['y']>=0 and bounds['right']<=390 and bounds['bottom']<=844 and bounds['scroll']<=bounds['client']+1,bounds)
   page.tap('#player-close');page.tap('#start');page.wait_for_function("document.querySelector('#cover').hidden");page.wait_for_timeout(1000)
   box=page.locator('#stick').bounding_box();check(m,'touch joystick visible',box and box['width']>=90,box)
   cd=c.new_cdp_session(page);x=box['x']+box['width']/2;y=box['y']+box['height']/2;p1=pos(page)
   cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y-27,'id':1}]});page.wait_for_timeout(4000);cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});p2=pos(page)
   check(m,'portrait ordinary joystick movement',distance(p1,p2)>.3,{'distance':distance(p1,p2),'music':st(page)})
   toolbar=page.evaluate("()=>[...document.querySelectorAll('.walk-tools button')].map(x=>{const r=x.getBoundingClientRect();return [x.id,r.width,r.height,r.x,r.right,r.y,r.bottom]})")
   check(m,'touch tools have 44px targets within viewport',all(t[1]>=44 and t[2]>=44 and t[3]>=0 and t[4]<=390 and t[5]>=0 and t[6]<=844 for t in toolbar),toolbar);shot(page,'portrait-hud')
   page.tap('#player-hud');page.wait_for_selector('#pocket-player',state='visible');check(m,'hud player reopens during walk',st(page)['contextOpen'])
   page.tap('#music-play');page.wait_for_function("document.querySelector('#local-media').paused");page.tap('#clear-music');check(m,'touch pause and clear',st(page)['list']==0 and st(page)['paused'])
   page.tap('#player-close');page.tap('#pause');page.wait_for_selector('#cover',state='visible');page.tap('#map-cover');page.wait_for_selector('.kh-map',state='visible');check(m,'portrait pause map accessible',page.locator('.kh-map').is_visible());page.locator('.kh-paper button',has_text='Вернуться на улицу').tap();page.wait_for_selector('.kh-paper',state='hidden')
   validation(page,m);m['passed']=True;c.close()
  b.close()
 report['passed']=True
except Exception as e:
 report['failures'].append({'error':str(e),'trace':traceback.format_exc()});print('FAIL',e,flush=True);raise
finally:
 report['httpServer']=server_requests;report['serverNonRead']=[x for x in server_requests if x[0] not in ['GET','HEAD']]
 srv.shutdown();tmp.cleanup();(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('PASS desktop and portrait',flush=True)
