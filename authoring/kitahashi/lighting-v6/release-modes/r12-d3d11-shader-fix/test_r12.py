from playwright.sync_api import sync_playwright
from pathlib import Path
import threading,http.server,functools,json,base64,hashlib,math,time
from PIL import Image,ImageChops,ImageStat
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
PORT=8780;h=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),functools.partial(H,directory='.'));threading.Thread(target=h.serve_forever,daemon=True).start()
root=f'http://127.0.0.1:{PORT}/';out=Path('r12-qa');out.mkdir(exist_ok=True)
errors=[];bad=[];warnings=[];report={}
helper=Path('r12-shadow-compare.mjs').read_text().split('`')[1]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'])
 # Exact hardware-comparison versus integer fetch + bilinear compare.
 f=b.new_page(viewport={'width':128,'height':64})
 f.goto(root+'r11/CREDITS.txt',wait_until='domcontentloaded')
 cmp=f.evaluate(r"""helper=>{
 const c=document.createElement('canvas');c.width=128;c.height=64;const g=c.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true});if(!g)throw Error('webgl');
 const data=new Uint32Array(16*16);for(let i=0;i<data.length;i++)data[i]=Math.floor((.07+((i*37)%243)/270)*4294967295);
 const make=cmp=>{const t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,16,16);g.texSubImage2D(g.TEXTURE_2D,0,0,0,16,16,g.DEPTH_COMPONENT,g.UNSIGNED_INT,data);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,cmp?g.COMPARE_REF_TO_TEXTURE:g.NONE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_FUNC,g.LEQUAL);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,cmp?g.LINEAR:g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,cmp?g.LINEAR:g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);return t};
 const a=make(true),d=make(false);let initial=g.getError();if(initial)throw Error('depth upload '+initial);
 const vs='#version 300 es\nvoid main(){vec2 P=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(P*2.-1.,0.,1.);}';
 const fs='#version 300 es\nprecision highp float;precision highp int;uniform highp sampler2DShadow hw;uniform highp sampler2D raw;out vec4 o;\n'+helper+'\nvoid main(){vec2 p=gl_FragCoord.xy;vec3 q=vec3((p.x+.37)/112.-.07,fract(p.y*.071+p.x*.031)*1.18-.09,fract(p.x*.039+p.y*.087));float a=texture(hw,q),b=yDepthCompare(raw,q);o=vec4(a,b,abs(a-b),1.);}';
 const pr=g.createProgram();for(const [type,src] of [[g.VERTEX_SHADER,vs],[g.FRAGMENT_SHADER,fs]]){const sh=g.createShader(type);g.shaderSource(sh,src);g.compileShader(sh);if(!g.getShaderParameter(sh,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(sh));g.attachShader(pr,sh);}
 g.linkProgram(pr);if(!g.getProgramParameter(pr,g.LINK_STATUS))throw Error(g.getProgramInfoLog(pr));g.useProgram(pr);g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,a);g.uniform1i(g.getUniformLocation(pr,'hw'),0);g.activeTexture(g.TEXTURE1);g.bindTexture(g.TEXTURE_2D,d);g.uniform1i(g.getUniformLocation(pr,'raw'),1);g.viewport(0,0,128,64);g.drawArrays(g.TRIANGLES,0,3);let pixels=new Uint8Array(128*64*4);g.readPixels(0,0,128,64,g.RGBA,g.UNSIGNED_BYTE,pixels);let max=0,sum=0,diff=0;for(let i=0;i<pixels.length;i+=4){let e=Math.abs(pixels[i]-pixels[i+1]);max=Math.max(max,e);sum+=e;if(e>1)diff++}return {points:pixels.length/4,maxLSB:max,meanLSB:sum/(pixels.length/4),overOne:diff,glError:g.getError()};}""",helper)
 print('COMPARE_FIXTURE',cmp,flush=True);report['compare']=cmp;assert cmp['glError']==0 and cmp['maxLSB']<=2 and cmp['overOne']<20,cmp;f.close()
 poses=[(10.60,23.95,1.5685,.100),(-.28,14.15,.035,.051),(-13.0,-55.2,0.,.035)]
 def visit(folder,mode):
  q=b.new_page(viewport={'width':640,'height':360})
  q.on('pageerror',lambda e:errors.append([folder,mode,str(e)]));q.on('response',lambda r:bad.append([r.status,r.url]) if r.status>=400 else None)
  q.on('console',lambda m:warnings.append([folder,mode,m.type,m.text[:200]]) if m.type in ['warning','error'] else None)
  q.add_init_script("""(()=>{const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const v=get.call(this,t,...a);if(t==='webgl2'&&this.id==='world'&&v)window.testGL=v;return v;};window.sources=[];const f=WebGL2RenderingContext.prototype.shaderSource;WebGL2RenderingContext.prototype.shaderSource=function(sh,s){window.sources.push(s);return f.call(this,sh,s)}})();""")
  q.goto(root+folder+'/'+('' if mode=='day' else mode+'/')+'?qa=1',wait_until='domcontentloaded')
  q.wait_for_function("window.YomichiQA&&document.querySelector('#status').textContent.includes('Можно идти.')",timeout=200000)
  state=q.evaluate('YomichiQA.state()');print(folder,mode,'READY',state['renderer']['glError'],state['renderer']['imports']['models'],flush=True)
  assert state['renderer']['glError']==0 and not state['renderer']['contextLost'] and state['renderer']['imports']['models']==139
  sources=q.evaluate('window.sources');sd=out/(folder+'-'+mode+'-shaders');sd.mkdir(exist_ok=True)
  for i,s in enumerate(sources):(sd/f'{i:02d}.glsl').write_text(s)
  q.locator('#start').click();q.wait_for_function("document.querySelector('#cover').hidden");q.keyboard.down('w');q.wait_for_timeout(1100);q.keyboard.up('w');q.wait_for_timeout(500)
  end=q.evaluate('YomichiQA.state()');walk=math.hypot(end['x']-state['x'],end['z']-state['z']);assert walk>.01 and end['renderer']['glError']==0;print(folder,mode,'WALK',walk,flush=True)
  q.screenshot(path=str(out/f'{folder}-{mode}-walk.png'))
  for i,(x,z,yaw,pitch) in enumerate(poses):
   uri=q.evaluate("a=>{YomichiQA.pose(...a);return YomichiQA.capture()}",[x,z,yaw,pitch]);(out/f'{folder}-{mode}-pose{i}.png').write_bytes(base64.b64decode(uri.split(',')[1]));assert not q.evaluate('YomichiQA.state().renderer.contextLost')
  report[folder+'-'+mode]={'walk':walk,'shaders':len(sources),'glError':q.evaluate('YomichiQA.state().renderer.glError')}
  q.close()
 for mode in ['day','evening','night']:
  visit('r11base',mode);visit('r11',mode)
  for i in range(len(poses)):
   a=Image.open(out/f'r11base-{mode}-pose{i}.png').convert('RGB');c=Image.open(out/f'r11-{mode}-pose{i}.png').convert('RGB');di=ImageChops.difference(a,c);stat=ImageStat.Stat(di);mean=sum(stat.mean)/3;maxdiff=max(v[1]for v in di.getextrema());frac=sum(max(px)>8 for px in di.getdata())/(a.width*a.height);print('MATCH',mode,i,'MAE',mean,'max',maxdiff,'>8',frac,flush=True);report[f'match-{mode}-{i}']={'mae':mean,'max':maxdiff,'fraction_gt8':frac}
 b.close()
 report.update({'pageErrors':errors,'httpErrors':bad,'console':warnings});(out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print('FINAL_ERRORS',errors,bad,warnings[:10],flush=True);assert not errors and not bad
