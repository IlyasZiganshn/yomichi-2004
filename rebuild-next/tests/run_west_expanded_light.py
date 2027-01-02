"""Actual same-eight-asset expanded physical HDR WARP comparison.
Direct/sky diagnostic versus fresh E/GGX, same exposure, source geometry and
camera poses. Fixed inspections not ordinary traversal."""
import hashlib,http.server,json,mimetypes,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('west-expanded-light-receipt');out.mkdir(exist_ok=True);receipt={'scope':'Exact eight source assets with nominal fixture and 44 verified west sheets. Same physical geometry/modes: 0 direct sky, 2 fresh measured E+GGX, identical fixed exposure. Actual ordinary spawn/W separate. No garden because source field excludes it.','variants':[]}
meta=Path('generated/aki-slice/west-neighborhood-lightfield/west-neighborhood-lightfield.json');SHA=hashlib.sha256(meta.read_bytes()).hexdigest()
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
  page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text)if x.type=='error'else None)
  page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&context=2&west=1&leaves=1&yards=1&loop=1&art=1&roof=1&room=1&lived=1&hdr=1&expandedLight=1',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
  assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
  page.evaluate("document.querySelector('#cover').hidden=true")
  for mode in (0,2):
   page.evaluate('(m)=>AkiSliceQA.candidate(m)',mode);views=[]
   for i in (0,1,3,4,11,14,26,27,29,31,34,36,38,39,41):
    v=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i);s=v['stats']
    assert s['expandedLight']==1 and s['candidateFieldSHA256']==SHA and s['candidateMode']==mode and s['hdrFormat']=='RGBA16F' and s['hdrMode']==3 and s['westTriangles']==32374 and s['loopTriangles']==1704 and s['yardTriangles']==3400 and s['yardPlantTriangles']==147252 and s['gardenTriangles']==0 and not s['glError'] and not s['contextLost']
    assert s['roomCandidate']=='80564d5cc5c2451d8664a9baaccc1d2a453b68cf9df83b6ce939024f5735e58c' and s['taggedSheetRanges']>=978
    v['linearHDR']=page.evaluate('AkiSliceQA.hdrProbe()');assert not v['linearHDR']['bad']
    page.locator('#world').screenshot(path=str(out/f'expanded-{mode}-view-{i}.png'),timeout=90000);views.append(v)
   receipt['variants'].append({'mode':mode,'views':views})
  page.evaluate("document.querySelector('#cover').hidden=false");page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
  before=page.evaluate('AkiSliceQA.state()');start=time.monotonic();page.keyboard.down('w')
  while True:
   page.wait_for_timeout(500);after=page.evaluate('AkiSliceQA.state()')
   if after['walking']>=8 or time.monotonic()-start>100:break
  page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()');page.keyboard.press('Escape')
  moved=after['walking']-before['walking'];assert moved>1 and not e and not h and not l and not after['stats']['glError'] and not after['stats']['contextLost']
  receipt.update(route={'before':before,'after':after,'movedM':moved,'elapsed':time.monotonic()-start},pageErrors=e,httpErrors=h,consoleErrors=l,status='PASS')
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in out.glob('*.png')};(out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
