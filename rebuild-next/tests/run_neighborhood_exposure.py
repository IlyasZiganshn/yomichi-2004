"""Actual full five-asset geometry with fresh exact lightfield, fixed HDR
exposure, same legal viewpoints. Raised view clearly diagnostic only."""
import hashlib,http.server,json,mimetypes,math,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('neighborhood-exposure-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Same exact physical E+GGX and HDR. 0 hard nearest receiver range gate (actual previous block artifact), 1 continuous range-gated volume atlas fixed .23, 2 same atlas fixed exposure metered to 18% display-linear neutral target from actual outdoor median. No tone or material change.','variants':[]}
field=Path('generated/aki-slice/neighborhood-lightfield/neighborhood-lightfield.json');fieldSHA=hashlib.sha256(field.read_bytes()).hexdigest()
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
  page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text) if x.type=='error' else None)
  page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&art=1&room=1&roof=1&lived=1&neighborhoodLight=1&hdr=1&leaves=1',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
  assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
  # Same measured source glass in all modes; mode0 has no measured spec
  # (shader explicitly returns zero). Glass composition stays linear.
  for mode in (0,1,2):
   page.evaluate('(m)=>AkiSliceQA.neighborhoodComparison(m)',mode)
   page.evaluate("document.querySelector('#cover').hidden=true");views=[]
   for i in (0,1,2,3,4,5,6,11,14,18,20):
    v=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i);s=v['stats']
    assert s['candidateMode']==2 and s['indoorRangeDiagnostic']==(1 if mode==0 else 0) and abs(s['exposure']-(.23 if mode<2 else (.18/.82)/.1927763531759926))<1e-8 and s['neighborhoodLight']==1 and s['candidateFieldSHA256']==fieldSHA and s['hdrMode']==3 and s['hdrFormat']=='RGBA16F' and s['livedTriangles']==17688 and s['roofTiles']==796 and s['roomReplacedFaces']==34 and s['removedLegacyFaces']==3780 and s['closedPaneTriangles']==756 and s['taggedSheetRanges']==934 and not s['pilotEnabled'] and not s['glError'] and not s['contextLost'] and 'Direct3D11' in s['renderer']
    probe=page.evaluate('AkiSliceQA.hdrProbe()');assert probe['bad']==0 and probe['peak']>=0;v['linearReadback']=probe
    page.locator('#world').screenshot(path=str(out/f'exposure-{mode}-view-{i}.png'),timeout=90000);views.append(v)
   receipt['variants'].append({'mode':mode,'views':views})
  assert all([i['view']for i in v['views']]==[i['view']for i in receipt['variants'][0]['views']]for v in receipt['variants'])
  page.evaluate("document.querySelector('#cover').hidden=false")
  page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
  before=page.evaluate('AkiSliceQA.state()');start=time.monotonic();page.keyboard.down('w')
  while True:
   page.wait_for_timeout(1000);after=page.evaluate('AkiSliceQA.state()')
   if after['walking']>=8 or time.monotonic()-start>80:break
  page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()');page.keyboard.press('Escape')
  receipt['route']={'before':before,'after':after,'movedM':math.hypot(after['x']-before['x'],after['z']-before['z']),'targetM':8,'reached':after['walking']>=8,'elapsed':time.monotonic()-start}
  receipt.update(pageErrors=e,httpErrors=h,consoleErrors=l)
  assert receipt['route']['movedM']>1 and not e and not h and not l and after['stats']['glError']==0 and not after['stats']['contextLost']
  receipt['status']='PASS'
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
