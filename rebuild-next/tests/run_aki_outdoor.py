"""Actual WARP outdoor foliage/coverage A/B/C, 4 matched views plus real input.
Only source leaf optics and sample coverage change. No old GI, no art mutation.
"""
import hashlib,http.server,json,mimetypes,math,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('aki-outdoor-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Actual WARP direct/sky renderer: A/B/C leaf transmission and multisample coverage, matched fixed legal viewpoints and separately ordinary movement. No art change, no GI, no publication or GPU FPS claim.','variants':[]}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  for leaves,quality in [(0,0),(1,0),(1,1)]:
   page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
   page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text) if x.type=='error' else None)
   page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&leaves={leaves}&quality={quality}',wait_until='domcontentloaded')
   page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
   assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
   page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
   before=page.evaluate('AkiSliceQA.state()');target=48 if quality else 8;start=time.monotonic();page.keyboard.down('w')
   while True:
    page.wait_for_timeout(1000);after=page.evaluate('AkiSliceQA.state()')
    if after['walking']>=target or time.monotonic()-start>150:break
   page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()')
   page.keyboard.press('Escape');page.wait_for_function("document.querySelector('#cover').hidden===false")
   page.evaluate("document.querySelector('#cover').hidden=true")
   inspections=[]
   for i in range(3,7):
    q=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i)
    page.locator('#world').screenshot(path=str(out/f'leaf-{leaves}-aa-{quality}-view-{i}.png'),timeout=90000);inspections.append(q)
   state=inspections[0]['stats'];moved=math.hypot(after['x']-before['x'],after['z']-before['z'])
   assert moved>1 and state['glError']==0 and not state['contextLost'] and 'Direct3D11' in state['renderer'] and state['sourceLeafDrawRows']>0
   assert state['leafOptics']==leaves and not state['pilotRawSHA256'] and state['artCandidate'] is None and not e and not h and not l
   if quality:assert state['samples']>1 and state['coverageAA']==1,'real MSAA unsupported on this runner'
   else:assert state['coverageAA']==0
   receipt['variants'].append(dict(leaves=leaves,quality=quality,before=before,after=after,movedM=moved,targetM=target,actualRouteTargetReached=after['walking']>=target,inspections=inspections,pageErrors=e,httpErrors=h,consoleErrors=l));page.close()
  assert all([i['view']for i in v['inspections']]==[i['view']for i in receipt['variants'][0]['inspections']]for v in receipt['variants'])
  receipt['status']='PASS'
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
