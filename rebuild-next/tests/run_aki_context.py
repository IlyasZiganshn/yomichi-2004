"""Actual source roof candidate A/B, same legal views, unchanged collisions;
direct-only, fresh GI required after geometry selection."""
import hashlib,http.server,json,mimetypes,math,threading,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('aki-context-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Actual WARP direct-only existing source context A/B/C; 0 corridor, 1 all reused context, 2 all remaining source instances including distant horizon; raised roof view explicitly separate; no new art nor GI acceptance.','variants':[]}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  for context in (0,1,2):
   page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
   page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text) if x.type=='error' else None)
   page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&leaves=1&context={context}',wait_until='domcontentloaded')
   page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
   assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
   page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
   before=page.evaluate('AkiSliceQA.state()');page.keyboard.down('w');page.wait_for_timeout(14000);page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()')
   page.keyboard.press('Escape');page.wait_for_function("document.querySelector('#cover').hidden===false");page.evaluate("document.querySelector('#cover').hidden=true")
   views=[]
   for i in (3,5,6,22,23,24,25):
    v=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i);s=v['stats'];assert s['contextMode']==context and s['contextExtraPlacements']==[0,557,793][context] and s['contextExtraModels']==[0,0,44][context] and not s['pilotEnabled'] and not s['candidateMode'] and not s['glError'] and not s['contextLost'] and 'Direct3D11' in s['renderer']
    page.locator('#world').screenshot(path=str(out/f'context-{context}-view-{i}.png'),timeout=90000);views.append(v)
   moved=math.hypot(after['x']-before['x'],after['z']-before['z']);assert moved>1 and not e and not h and not l
   receipt['variants'].append({'context':context,'views':views,'before':before,'after':after,'movedM':moved,'pageErrors':e,'httpErrors':h,'consoleErrors':l});page.close()
  a,b0,c=[v['views'][0]['stats']for v in receipt['variants']]
  assert b0['sourceTriangles']-a['sourceTriangles']==1438489 and c['sourceTriangles']-b0['sourceTriangles']==1438480
  assert a['importedTextureBytes']==b0['importedTextureBytes'] and b0['contextTextureBytes']==0
  assert 0<c['contextTextureBytes']<=96*1024**2
  assert all([k['view']for k in v['views']]==[k['view']for k in receipt['variants'][0]['views']]for v in receipt['variants'])
  receipt['raisedStaticViewIndex']=22
  receipt['status']='PASS'
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
