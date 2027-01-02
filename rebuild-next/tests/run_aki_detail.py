"""Exact source maps, matched fixed legal facade views, actual ordinary movement."""
import hashlib,http.server,json,mimetypes,math,threading,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('aki-detail-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Narrow W4 source texture residency comparison (other source maps shared only if identical); no geometry/lighting change; fixed legal close building views and ordinary walk separately. Actual WARP not user GPU.','variants':[]}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  for detail in (0,1):
   page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
   page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text) if x.type=='error' else None)
   page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&art=1&room=1&candidateLight=1&leaves=1&detail={detail}',wait_until='domcontentloaded')
   page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
   assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
   page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
   before=page.evaluate('AkiSliceQA.state()');page.keyboard.down('w');page.wait_for_timeout(16000);page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()')
   page.keyboard.press('Escape');page.wait_for_function("document.querySelector('#cover').hidden===false")
   page.evaluate("document.querySelector('#cover').hidden=true")
   views=[]
   for i in range(7,16):
    v=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i);s=v['stats'];assert s['detail']==detail and s['candidateMode']==2 and not s['glError'] and not s['contextLost'] and 'Direct3D11' in s['renderer']
    page.locator('#world').screenshot(path=str(out/f'detail-{detail}-view-{i}.png'),timeout=90000);views.append(v)
   moved=math.hypot(after['x']-before['x'],after['z']-before['z']);assert moved>1 and not e and not h and not l
   receipt['variants'].append({'detail':detail,'views':views,'before':before,'after':after,'movedM':moved,'pageErrors':e,'httpErrors':h,'consoleErrors':l});page.close()
  a,c=[v['views'][0]['stats']for v in receipt['variants']]
  delta=c['importedTextureBytes']-a['importedTextureBytes'];receipt['textureDeltaBytes']=delta
  assert c['importedTextureLarge']>a['importedTextureLarge'] and c['contentCacheHits']>0 and delta<=48*1024**2
  assert a['sourceTriangles']==c['sourceTriangles'] and a['placements']==c['placements'] and a['candidateFieldSHA256']==c['candidateFieldSHA256']
  assert all(v['view']==w['view'] for v,w in zip(receipt['variants'][0]['views'],receipt['variants'][1]['views']))
  receipt['status']='PASS'
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
