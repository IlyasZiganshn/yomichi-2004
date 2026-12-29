from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
import pathlib,threading,base64,json,sys,time
from playwright.sync_api import sync_playwright
S,D,C=map(pathlib.Path,sys.argv[1:4]);D.mkdir(parents=True,exist_ok=True)
class H(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(S)));threading.Thread(target=server.serve_forever,daemon=True).start();start=time.monotonic()
with sync_playwright()as pw:
 b=pw.chromium.launch(executable_path=str(C),args=['--no-sandbox','--disable-dev-shm-usage','--no-zygote','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']);p=b.new_page(viewport={'width':480,'height':270});messages=[]
 p.on('pageerror',lambda e:messages.append(str(e)));p.on('console',lambda c:messages.append(c.text)if c.type=='error'else None)
 try:
  p.goto(f'http://127.0.0.1:{server.server_port}/?qa=1',wait_until='domcontentloaded');p.wait_for_function('!!window.YomichiQA || document.querySelector("#status").textContent.includes("Не удалось")',timeout=60000)
  print('init',p.locator('#status').inner_text(),messages,flush=True);assert p.evaluate('!!window.YomichiQA'),messages
  state=p.evaluate('YomichiQA.state()');print(state,flush=True)
  for name,pose in [('main',[-.28,14.15,.035,.051]),('glass',[-.35,5.3,1.58,.04])]:
   img=p.evaluate('''v=>{YomichiQA.pose(...v);return YomichiQA.capture().split(',')[1]}''',pose)
   (D/(name+'.png')).write_bytes(base64.b64decode(img));print('shot',name,flush=True)
  # Pure photometric check with the exact camera-transformation GLSL running on WebGL.
  chart=p.evaluate('''async()=>{const {transferGLSL,daylightGain}=await import('./photographic.mjs'),c=document.createElement('canvas');c.width=4;c.height=1;let g=c.getContext('webgl2'),p=g.createProgram(),verts='#version 300 es\\nvoid main(){vec2 a=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(a*2.-1.,0.,1.);}',frag='#version 300 es\\nprecision highp float;'+transferGLSL+'out vec4 o;void main(){float c=(int(gl_FragCoord.x)==0?.03:int(gl_FragCoord.x)==1?.06:int(gl_FragCoord.x)==2?.18:.9);o=vec4(yPhotographic(vec3(c*4.04953548*'+daylightGain.toFixed(9)+')),1.);}';for(const [k,s]of [[g.VERTEX_SHADER,verts],[g.FRAGMENT_SHADER,frag]]){let h=g.createShader(k);g.shaderSource(h,s);g.compileShader(h);if(!g.getShaderParameter(h,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(h));g.attachShader(p,h)}g.linkProgram(p);g.useProgram(p);g.viewport(0,0,4,1);g.drawArrays(g.TRIANGLES,0,3);let v=new Uint8Array(16);g.readPixels(0,0,4,1,g.RGBA,g.UNSIGNED_BYTE,v);return [...v];}''');assert abs(chart[8]-118)<=1,chart
  print('actual WebGL reference cards',chart,flush=True);(D/'metrics.json').write_text(json.dumps(dict(state=state,chart=chart,errors=messages,seconds=time.monotonic()-start),indent=2));assert state['renderer']['glError']==0
 finally:b.close();server.shutdown()
