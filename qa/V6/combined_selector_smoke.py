#!/usr/bin/env python3
"""Actual normal one-origin day→evening→night→day selector QA.
Requires parent exclusive browser GO and final merged sealed candidate. No QA
queries, direct mode navigation after initial page, hidden player writes,
artificial time or external music. A local non-musical test tone verifies real
playlist lifecycle across each ordinary user-visible full reload.
"""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlsplit,urljoin,unquote
import argparse,array,collections,hashlib,json,math,os,tempfile,threading,time,wave,traceback
from PIL import Image,ImageStat
from playwright.sync_api import sync_playwright
P=argparse.ArgumentParser();P.add_argument('root',type=Path);P.add_argument('out',type=Path);P.add_argument('--day-manifest',required=True);P.add_argument('--evening-manifest',required=True);P.add_argument('--night-manifest',required=True);P.add_argument('--url',help='Optional exact canonical HTTPS root ending slash (otherwise isolated local serving)');P.add_argument('--browser',default=os.environ.get('YOMI_TEST_CHROMIUM')or('/tmp/chromium'if Path('/tmp/chromium').exists()else None));P.add_argument('--w',type=int,default=480);P.add_argument('--h',type=int,default=320);a=P.parse_args();root=a.root.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
sha=lambda b:hashlib.sha256(b).hexdigest();fileSha=lambda f:sha(Path(f).read_bytes());modes=['day','evening','night'];dirs={'day':root,'evening':root/'evening','night':root/'night'};hrefs={'day':'./','evening':'evening/','night':'night/'};expect={'day':a.day_manifest,'evening':a.evening_manifest,'night':a.night_manifest};profiles={};R={'scope':'Genuine ordinary combined same-origin selector path root→evening→night→root; actual native keyboard W/P and actual local file chooser/playback. No diagnostic URL. Physical hardware and visual reference parity not asserted.','expectedManifests':expect,'stages':[],'requests':[],'http':[],'failures':[],'errors':[],'navigation':[],'transitions':[],'passed':False};t0=time.monotonic()
for mode in modes:
 d=dirs[mode];mf=d/'manifest.sha256.json';ps=d/'lighting-profile.json';assert fileSha(mf)==expect[mode],('manifest',mode,fileSha(mf),expect[mode]);j=json.loads(ps.read_text());assert j['kind']==mode and j['localTime'].endswith('+09:00');clock=j['localTime'][11:16];profiles[mode]={'kind':mode,'localTime':j['localTime'],'clock':clock,'manifestSHA256':expect[mode],'profileSHA256':fileSha(ps),'photoName':'Yomichi-'+j['localTime'][:10]+'-'+clock.replace(':','')+'.png'}
R['expectedProfiles']=profiles
modeMF={k:json.load(open(v/'manifest.sha256.json'))for k,v in dirs.items()};canonicalTextures={n:v for n,v in modeMF['day']['files'].items()if n.startswith('imports/texture-pages/')};assert 'imports/texture-pages/index.json'in canonicalTextures
for mode in modes:
 p0=dirs[mode]/'imports/placements.json';doc0=json.load(open(p0));mf=modeMF[mode];assert fileSha(p0)==mf['files']['imports/placements.json']['sha256']
 expectPath='texture-pages/index.json'if mode=='day'else '../../imports/texture-pages/index.json';assert doc0.get('textureStorage')==expectPath,(mode,doc0.get('textureStorage'),expectPath);assert (p0.parent/expectPath).resolve()==(root/'imports/texture-pages/index.json').resolve()
 if mode!='day':assert mf.get('sharedAssets',{}).get('textureStorage')==expectPath and mf['sharedAssets'].get('canonicalSitePaths')==canonicalTextures,('nested canonical texture mapping mismatch',mode)
R['canonicalSharedTextureManifest']={'rootPath':'imports/texture-pages/','count':len(canonicalTextures),'bytes':sum(x['bytes']for x in canonicalTextures.values()),'indexSHA256':canonicalTextures['imports/texture-pages/index.json']['sha256'],'allNestedMappingExactDeepEqual':True}
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)));threading.Thread(target=srv.serve_forever,daemon=True).start();base=a.url or f'http://127.0.0.1:{srv.server_port}/';assert base.endswith('/')and not urlsplit(base).query and not urlsplit(base).fragment;R['rootURL']=base
OBS="""(()=>{let W=window.__selectorWitness={input:[],created:[],revoked:[],lost:0,frames:0};let c=URL.createObjectURL,r=URL.revokeObjectURL;URL.createObjectURL=function(x){let u=c.call(URL,x);if(x instanceof File)W.created.push([u,x.name,x.size]);return u};URL.revokeObjectURL=function(u){W.revoked.push(String(u));return r.call(URL,u)};for(const k of ['keydown','keyup','click','change','pointerdown','pointerup'])document.addEventListener(k,e=>{if(!e.repeat)W.input.push([e.type,e.isTrusted,e.code||e.target?.id||e.target?.tagName||'',e.pointerType||''])},true);document.addEventListener('webglcontextlost',()=>W.lost++,true);let proto=WebGL2RenderingContext.prototype,U=proto.getUniformLocation,F=proto.uniform3fv,L=new WeakMap;proto.getUniformLocation=function(p,n){let u=U.apply(this,arguments);if(u&&n==='fw')L.set(u,true);return u};proto.uniform3fv=function(u,x){if(L.has(u))W.frames++;return F.apply(this,arguments)}})();"""
def save():R['elapsedWallSeconds']=time.monotonic()-t0;(out/'report.json').write_text(json.dumps(R,ensure_ascii=False,indent=2))
def check(label,v,details=None,stage=None):
 row={'label':label,'passed':bool(v),'detail':details};(stage if stage is not None else R).setdefault('checks',[]).append(row);save();assert v,(label,details)
def actual_identity(p):return p.evaluate("""async()=>{const get=async name=>{const r=await fetch(name,{cache:'no-store'});if(!r.ok)throw Error(name+' '+r.status);const a=await r.arrayBuffer(),p=await crypto.subtle.digest('SHA-256',a);return {sha:Array.from(new Uint8Array(p),x=>x.toString(16).padStart(2,'0')).join(''),text:new TextDecoder().decode(a)}};let [m,j,u,z]=await Promise.all([get('manifest.sha256.json'),get('lighting-profile.json'),get('pocket-player.mjs'),get('imports/placements.json')]);let mf=JSON.parse(m.text),pl=JSON.parse(z.text);return {manifestSHA256:m.sha,manifestSharedAssets:mf.sharedAssets||null,profileSHA256:j.sha,profile:JSON.parse(j.text),actualPlacementSHA256:z.sha,actualTextureStorage:pl.textureStorage,pocketPlayerSHA256:u.sha,delegatedAppClickSource:u.text.includes(\"add.addEventListener('click',()=>{choosing=true;try{files.click()}\")&&u.text.includes(\"files=$('music-files')\")}}""")
def media(p):return p.evaluate("()=>{let m=document.querySelector('#local-media');return {paused:m.paused,t:m.currentTime,src:m.currentSrc||m.getAttribute('src')||null,items:document.querySelectorAll('#track-list li').length,duration:Number.isFinite(m.duration)?m.duration:null}}")
def empty(m):return m['paused']and m['src']is None and m['items']==0
def classify(w,sourceOK,actualLocal):
 known=[];bad=[];ev=w['input']
 for i,x in enumerate(ev):
  if x[1]:continue
  before=ev[i-1]if i else[];after=ev[i+1]if i+1<len(ev)else[];valid=sourceOK and actualLocal and x==['click',False,'music-files','']and before[:3]==['click',True,'add-music']and after[:3]==['change',True,'music-files']
  (known if valid else bad).append({'event':x,'previous':before,'next':after,'index':i})
 return {'rawCount':len(ev),'rawAllTrusted':all(x[1]for x in ev),'knownAppDelegatedFileInput':known,'unexplainedUntrusted':bad,'externalControlsTrusted':bool(ev)and not bad and len(known)<=1}
# Ephemeral local diagnostic non-musical signal, not part of the product.
tmp=tempfile.TemporaryDirectory(prefix='yomichi-selector-audio-');tone=Path(tmp.name)/'selector-local-diagnostic.wav';sr=8000;n=sr*90
with wave.open(str(tone),'wb')as f:f.setparams((1,2,sr,0,'NONE','not compressed'));f.writeframes(array.array('h',(int(900*math.sin(2*math.pi*419*i/sr)*min(1,i/(sr*.02),(n-i)/(sr*.02)))for i in range(n))).tobytes())
allCreated=[];allRevoked=[];textureResponses=[];textureBodiesVerified={}
def observe_response(x):
 R['http'].append([x.status,x.url]);
 if '/imports/texture-pages/'in urlsplit(x.url).path:textureResponses.append(x)
def actual_texture_stage(p,mode,stage,req_start,response_start):
 # This inspects the ordinary loader's observed response bodies, not a new
 # texture fetch; GPU upload was part of the genuine loading/start sequence.
 # A genuine HTTP304 may reuse an earlier body verified in this same context.
 canonicalPrefix=urljoin(base,'imports/texture-pages/');rq=[q for q in R['requests'][req_start:]if '/imports/texture-pages/'in urlsplit(q[1]).path];rs=textureResponses[response_start:];assert rq and rs and all(q[0]=='GET'and q[1].startswith(canonicalPrefix)and not urlsplit(q[1]).query for q in rq),('ordinary texture requests not canonical shared paths',mode,rq)
 rows=[];seen=set()
 for response in rs:
  url=response.url;assert url.startswith(canonicalPrefix)and not urlsplit(url).query;rel='imports/texture-pages/'+unquote(urlsplit(url[len(canonicalPrefix):]).path);assert rel in canonicalTextures and urljoin(base,rel)==url,('unmanifested texture URL',url,rel);expected=canonicalTextures[rel]
  try:
   body=response.body();actualSHA=sha(body);actualSize=len(body);assert actualSHA==expected['sha256']and actualSize==expected['bytes'],('actual shared GPU page bytes differ',mode,rel,actualSHA,actualSize);textureBodiesVerified[rel]=actualSHA;how='actual ordinary response body SHA256';del body
  except Exception:
   assert response.status==304 and textureBodiesVerified.get(rel)==expected['sha256'],('unverified actual shared texture response',mode,rel,response.status);actualSHA=textureBodiesVerified[rel];actualSize=expected['bytes'];how='actual HTTP304 reuse of earlier independently verified same-context response'
  rows.append({'url':url,'canonicalSitePath':rel,'status':response.status,'sha256':actualSHA,'bytes':actualSize,'proof':how});seen.add(url)
 assert set(q[1]for q in rq)==seen and urljoin(base,'imports/texture-pages/index.json')in seen and len(seen)>1,('incomplete actual shared GPU page requests',mode,sorted(seen),rq)
 stage['actualSharedTextureNetwork']={'allCanonicalSameOrigin':True,'allActualRequestedResponseBytesVerifiedOrPrior304':True,'count':len(seen),'bytes':sum(x['bytes']for x in rows),'responses':rows};return stage['actualSharedTextureNetwork']
try:
 with sync_playwright()as pw:
  b=pw.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
  try:
   ctx=b.new_context(viewport={'width':a.w,'height':a.h},device_scale_factor=1,accept_downloads=True);ctx.add_init_script(OBS);p=ctx.new_page();p.set_default_timeout(30000)
   p.on('request',lambda x:R['requests'].append([x.method,x.url]));p.on('response',observe_response);p.on('requestfailed',lambda x:R['failures'].append([x.url,x.failure]));p.on('console',lambda x:R['errors'].append(x.text)if x.type=='error'else None);p.on('pageerror',lambda x:R['errors'].append(str(x)));p.on('framenavigated',lambda f:R['navigation'].append(f.url)if f==p.main_frame else None)
   reqStart=0;texResponseStart=0
   p.goto(base,wait_until='domcontentloaded',timeout=90000)
   seq=['day','evening','night','day'];
   for idx,mode in enumerate(seq):
    label=f'{idx+1:02d}-{mode}';s={'label':label,'mode':mode,'checks':[]};R['stages'].append(s);ready=time.monotonic();expectedURL=urljoin(base,hrefs[mode]);p.wait_for_url(expectedURL,wait_until='domcontentloaded',timeout=90000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=240000);s['readySeconds']=time.monotonic()-ready
    check('ordinary exact mode path, no QA or query',p.url==expectedURL and not urlsplit(p.url).query and not p.evaluate('!!window.YomichiQA'),p.url,s)
    # Exact actual mode-local manifest + profile + file-player source bytes.
    witness=actual_identity(p);pr=profiles[mode];s['actualIdentity']={k:v for k,v in witness.items()if k not in ('profile','manifestSharedAssets')};s['actualProfile']=witness['profile'];check('exact actual mode manifest/profile',witness['manifestSHA256']==pr['manifestSHA256']and witness['profileSHA256']==pr['profileSHA256']and witness['profile']['kind']==mode and witness['profile']['localTime']==pr['localTime'],s['actualIdentity'],s)
    expectedStorage='texture-pages/index.json'if mode=='day'else '../../imports/texture-pages/index.json';check('actual HTTP mode placement points to exact common texture root and nested manifest references',witness['actualPlacementSHA256']==modeMF[mode]['files']['imports/placements.json']['sha256']and witness['actualTextureStorage']==expectedStorage and (witness['manifestSharedAssets'] is None if mode=='day'else witness['manifestSharedAssets']==modeMF[mode]['sharedAssets']),{'actualPlacementSHA256':witness['actualPlacementSHA256'],'actualTextureStorage':witness['actualTextureStorage'],'actualNestedManifestSharedAssetsMatches':True if mode=='day'else witness['manifestSharedAssets']==modeMF[mode]['sharedAssets']},s)
    tex=actual_texture_stage(p,mode,s,reqStart,texResponseStart);check('actual ordinary GPU textures all fetched at same canonical root and hashes verified',tex['allCanonicalSameOrigin']and tex['allActualRequestedResponseBytesVerifiedOrPrior304'],{'count':tex['count'],'bytes':tex['bytes']},s)
    check('actual profile date UI',p.locator('#walk-time').get_attribute('datetime')==pr['localTime'] and p.locator('#plate-clock').inner_text()=='2004 · '+pr['clock'],{'time':p.locator('#walk-time').inner_text(),'plate':p.locator('#plate-clock').inner_text()},s)
    p.evaluate("async()=>{let m=await import(new URL('audio/game-audio.js',location.href));window.__selectorAudioRead=m.statusAudio}")
    check('fresh mode empty local playlist',empty(media(p)),media(p),s);check('new page has no prior file blob',p.evaluate('window.__selectorWitness.created.length===0'),None,s)
    if idx<3:
     p.locator('#player-cover').click();withChooser=p.expect_file_chooser(timeout=30000)
     with withChooser as fc:p.locator('#add-music').click()
     fc.value.set_files(str(tone));p.wait_for_function("document.querySelectorAll('#track-list li').length===1");check('selected local file, no autoplay',media(p)['paused']and media(p)['items']==1,media(p),s);p.locator('#music-play').click();p.wait_for_function("!document.querySelector('#local-media').paused&&document.querySelector('#local-media').currentTime>.2",timeout=45000);s['localFilePlaying']=media(p);check('actual selected local File playback',s['localFilePlaying']['src'].startswith('blob:')and s['localFilePlaying']['duration']>89,s['localFilePlaying'],s);p.keyboard.press('Escape');p.wait_for_function("!document.querySelector('#pocket-player').open")
    p.locator('#start').click();p.wait_for_function("document.querySelector('#cover').hidden&&__selectorAudioRead().state==='running'&&__selectorWitness.frames>=2",timeout=90000)
    pos0=p.evaluate('__selectorAudioRead().player');p.keyboard.down('w')
    try:p.wait_for_function('v=>{let p=__selectorAudioRead().player;return Math.hypot(p.x-v[0],p.z-v[1])>.35}',arg=[pos0['x'],pos0['z']],timeout=50000)
    finally:p.keyboard.up('w')
    pos1=p.evaluate('__selectorAudioRead().player');s['actualMovedM']=math.hypot(pos1['x']-pos0['x'],pos1['z']-pos0['z']);check('ordinary trusted W real displacement',s['actualMovedM']>.35,s['actualMovedM'],s)
    if idx<3:check('playlist remains playing during walk',not media(p)['paused'],media(p),s)
    live=out/(label+'-actual-live.png');p.screenshot(path=str(live),timeout=60000,animations='disabled');s['liveFrameSHA256']=fileSha(live)
    with p.expect_download(timeout=90000)as dl:p.keyboard.press('p')
    fn=out/(label+'-actual-native-P.png');dl.value.save_as(str(fn));im=Image.open(fn).convert('RGB');s['actualPhoto']={'filename':dl.value.suggested_filename,'sha256':fileSha(fn),'size':list(im.size)};check('actual native P correct mode clock',s['actualPhoto']['filename']==pr['photoName']and max(ImageStat.Stat(im.resize((48,32))).stddev)>5,s['actualPhoto'],s)
    p.keyboard.press('Escape');p.wait_for_function("!document.querySelector('#cover').hidden",timeout=30000);check('ordinary pause visible',p.locator('#start').inner_text().find('Продолжить')>=0,None,s)
    if idx<3:check('pause halts actual local playback without deleting playlist',media(p)['paused']and media(p)['items']==1,media(p),s)
    p.wait_for_function("a=>{let s=__selectorAudioRead();return s.ready===s.expected&&s.expected>0}",timeout=45000);s['actualAudio']=p.evaluate('__selectorAudioRead()');check('all actual mode audio decoded, no errors',s['actualAudio']['ready']==s['actualAudio']['expected']and not s['actualAudio']['errors'],{'ready':s['actualAudio']['ready'],'expected':s['actualAudio']['expected']},s)
    s['renderer']=p.evaluate("()=>{let g=document.querySelector('#world').getContext('webgl2');return {glError:g.getError(),lost:g.isContextLost(),lossEvents:__selectorWitness.lost,frames:__selectorWitness.frames}}")
    check('actual WebGL zero errors/lost',s['renderer']['glError']==0 and not s['renderer']['lost']and s['renderer']['lossEvents']==0 and s['renderer']['frames']>1,s['renderer'],s)
    if idx<3:
     if not p.locator('#settings').evaluate('e=>e.open'):p.locator('#settings summary').click()
     sel=p.locator('#lighting-mode');p.wait_for_selector('#lighting-mode',state='visible');s['actualOptions']=sel.evaluate('e=>[...e.options].map(o=>[o.value,o.textContent])');check('all three actual selector options, current mode', [x[0]for x in s['actualOptions']]==modes and sel.input_value()==mode and p.locator('#lighting-apply').is_disabled(),s['actualOptions'],s)
     config=json.loads(p.locator('#lighting-availability').evaluate('e=>e.textContent'));rows=config['profiles'];check('actual mode registry verified status and mode root paths',config['siteRoot']==('./'if mode=='day'else'../')and all(z['status']=='PASS'and z['href']==hrefs[z['id']]and z['localTime']==profiles[z['id']]['localTime']and z['profileSHA256']==profiles[z['id']]['profileSHA256']for z in rows) and set(z['id']for z in rows)==set(modes),config,s)
     target=seq[idx+1];sel.focus();sel.press('Home');
     for _ in range(modes.index(target)):sel.press('ArrowDown')
     p.wait_for_function('v=>document.querySelector("#lighting-mode").value===v&&!document.querySelector("#lighting-apply").disabled',arg=target);note=p.locator('#lighting-note').inner_text();check('actual selector explicit reload and playlist-empty notice','Локальный плейлист после перехода будет пуст.'in note,note,s)
     s['beforeApplyMedia']=media(p);r0=p.evaluate('__selectorWitness');check('actual trusted native selector change',any(e[:3]==['change',True,'lighting-mode']for e in r0['input']),None,s)
    s['inputWitness']=p.evaluate('__selectorWitness');w=s['inputWitness'];selected=idx<3 and any(z[0]==s['localFilePlaying']['src']and z[1]==tone.name and z[2]==tone.stat().st_size for z in w['created']);s['inputTrust']=classify(w,witness['delegatedAppClickSource'],bool(selected));check('actual external controls trusted; only exact app file-picker click excluded',s['inputTrust']['externalControlsTrusted'],s['inputTrust'],s);allCreated.extend(z[0]for z in w['created']);allRevoked.extend(w['revoked']);s['passed']=True;save();print(label,'actual PASS',s['actualMovedM'],'m, clock',pr['clock'], 'manifest',pr['manifestSHA256'][:12],flush=True)
    reqStart=len(R['requests']);texResponseStart=len(textureResponses)
    if idx<3:
     nextURL=urljoin(base,hrefs[target]);tr={'from':p.url,'target':target,'expectedURL':nextURL,'playlistBefore':s['beforeApplyMedia'],'visibleNotice':note,'selectedByTrustedKeys':True};R['transitions'].append(tr);save();p.locator('#lighting-apply').click();p.wait_for_url(nextURL,wait_until='domcontentloaded',timeout=90000);tr['actualURL']=p.url;save()
   assert R['navigation']==[urljoin(base,hrefs[z])for z in seq],R['navigation'];assert len(R['stages'])==4 and all(x['passed']for x in R['stages']);assert len(R['transitions'])==3 and all(x['actualURL']==x['expectedURL']for x in R['transitions']);assert len(allCreated)==3 and len(set(allCreated))==3
   # Reload destroys prior page's actual local Blob. Any browser abort is
   # permitted only for one of the three exact local user-selected File URLs,
   # never ordinary HTTP resources or any unknown request.
   R['expectedLocalBlobAborts']=[x for x in R['failures']if x[0]in allCreated and x[1]=='net::ERR_ABORTED'];R['unexpectedFailures']=[x for x in R['failures']if x not in R['expectedLocalBlobAborts']];R['unexpectedHTTP']=[x for x in R['http']if x[0]>=400 or (x[0]==206 and x[1]not in allCreated and not x[1].startswith(base))];R['externalRequests']=[x for x in R['requests']if not(x[1].startswith(base)or x[1].startswith('blob:')or x[1].startswith('data:'))];R['writeRequests']=[x for x in R['requests']if x[0]not in ('GET','HEAD')];R['peopleRequests']=[x for x in R['requests']if any(n in x[1]for n in ('resident-render','resident-life','photographer-render','photographer-life','/imports/residents/','kana-resident'))];check('all three real selector reloads and final root return',len(R['navigation'])==4 and len(R['transitions'])==3 and all(x['passed']for x in R['stages']),R['navigation']);check('no unexpected network, JS, uploads or actor loads',not(R['unexpectedFailures']or R['unexpectedHTTP']or R['errors']or R['externalRequests']or R['writeRequests']or R['peopleRequests']),{'unexpectedFailures':R['unexpectedFailures'],'errors':R['errors']});R['httpStatusCounts']=dict(collections.Counter(x[0]for x in R['http']));R['passed']=True;save();ctx.close()
  finally:b.close()
except BaseException as e:R['exception']=str(e)[:3000];R['traceback']=traceback.format_exc();save();raise
finally:save();srv.shutdown();tmp.cleanup()
