from playwright.sync_api import sync_playwright
import threading,http.server,functools,json
from pathlib import Path
server=http.server.ThreadingHTTPServer(("127.0.0.1",8767),functools.partial(http.server.SimpleHTTPRequestHandler,directory="r9"));threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'])
 page=b.new_page(viewport={'width':640,'height':360});errors=[];http=[]
 page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:http.append((r.status,r.url)) if r.status>=400 else None)
 page.goto('http://127.0.0.1:8767/?qa=1&forceFallback=1&gpu=compat',wait_until='domcontentloaded')
 page.wait_for_function("document.querySelector('#status')?.textContent.includes('Можно идти.')",timeout=180000)
 start=page.evaluate('YomichiQA.state()');page.locator('#start').click();page.keyboard.down('w');page.wait_for_timeout(1200);page.keyboard.up('w');page.wait_for_timeout(500)
 end=page.evaluate('YomichiQA.state()');dist=((end['x']-start['x'])**2+(end['z']-start['z'])**2)**.5
 result={'distance':dist,'texture':end['renderer']['imports']['textureStorage'],'models':end['renderer']['imports']['models'],'contextLost':end['renderer']['contextLost'],'glError':end['renderer']['glError'],'errors':errors,'httpErrors':http}
 print('RESULT',json.dumps(result),flush=True);Path('r10-qa/fallback-report.json').write_text(json.dumps(result,indent=2));page.screenshot(path='r10-qa/fallback-walk.png');b.close()
 assert dist>.01 and result['texture']['gpuFormat']=='embedded' and result['models']==139 and not result['contextLost'] and result['glError']==0 and not errors and not http
