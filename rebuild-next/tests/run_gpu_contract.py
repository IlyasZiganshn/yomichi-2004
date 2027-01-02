"""Real browser shader contract check; does not exercise playable world."""
import json,threading,http.server,time,os
from pathlib import Path
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
out=Path('gpu-contract-receipt');out.mkdir(exist_ok=True)
errors=[]
with sync_playwright() as p:
 args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'] if os.name=='nt' else ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']
 b=p.chromium.launch(headless=True,args=args)
 try:
  page=b.new_page(viewport={'width':1000,'height':700});page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{srv.server_port}/rebuild-next/diagnostic/',wait_until='domcontentloaded')
  page.get_by_role('button',name='Запустить проверку').click()
  page.wait_for_function('window.yomichiGpuContract!==undefined',timeout=120000)
  receipt=page.evaluate('window.yomichiGpuContract');receipt.update(pageErrors=errors,environment='GitHub Windows D3D11 WARP requested; no physical GPU performance claim' if os.name=='nt' else 'SwiftShader requested; no physical GPU performance claim')
  (out/'report.json').write_text(json.dumps(receipt,indent=2));page.screenshot(path=str(out/'report.png')); print(json.dumps(receipt,indent=2))
  assert not errors and receipt['webgl2']['status']=='PASS'
  assert receipt['webgpu']['status'] in ('BLOCKED','PASS')
 finally:b.close();srv.shutdown()
