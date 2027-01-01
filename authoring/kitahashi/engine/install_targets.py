"""Keep GPU render-target allocations stable while dynamic resolution changes.
Real RGBA16F MSAA with a small VRAM budget when supported; exact single-sample
fallback when not supported. No blur, artificial film or colour filter.
Run on assembled compatible Aki / Kitahashi dist after import/road installer.
"""
from pathlib import Path
import sys
d=Path(sys.argv[1]);p=d/'render.js';s=p.read_text()
if 'const sampleChoices='not in s:
 def one(a,b):
  global s
  if s.count(a)!=1:raise ValueError('Expected one stable-target anchor: '+a[:90]+' got '+str(s.count(a)))
  s=s.replace(a,b)
 one("uniform sampler2D scene;uniform sampler2D meter;uniform float exposure;", "uniform sampler2D scene;uniform sampler2D meter;uniform vec2 viewUV;uniform float exposure;")
 one("texture(scene,uv).rgb*scale","texture(scene,uv*viewUV).rgb*scale")
 one("function resize(w,h){if(w==ww&&h==hh)return;ww=w;hh=h;canvas.width=w;canvas.height=h;", """const sampleChoices=Array.from(g.getInternalformatParameter(g.RENDERBUFFER,hdr?g.RGBA16F:g.RGBA8,g.SAMPLES)||[]).filter(n=>n>1&&n<=4&&Array.from(g.getInternalformatParameter(g.RENDERBUFFER,g.DEPTH_COMPONENT24,g.SAMPLES)||[]).includes(n)).sort((a,b)=>b-a);
let aw=0,ah=0,samples=1,colorMulti=null,depthMulti=null,multiFbo=null,allocs=0;let viewUV=[1,1];
function resize(w,h,W,H){ww=w;hh=h;viewUV=[w/W,h/H];if(W===aw&&H===ah)return;aw=W;ah=H;allocs++;w=W;h=H;
if(canvas.width!==w)canvas.width=w;if(canvas.height!==h)canvas.height=h;""")
 one('g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);g.bindRenderbuffer(g.RENDERBUFFER,dr);','g.TEXTURE_MIN_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);g.bindRenderbuffer(g.RENDERBUFFER,dr);')
 one("throw Error('Display framebuffer incomplete');}","""throw Error('Display framebuffer incomplete');
 // Reuse persistent renderbuffers; no allocations caused by the adaptive
 // clock. Keep antialias cost bounded (max 28 MiB); preserve HDR first.
 const gpuInfo=g.getExtension('WEBGL_debug_renderer_info'),software=gpuInfo&&/swiftshader|llvmpipe|software rasterizer/i.test(g.getParameter(gpuInfo.UNMASKED_RENDERER_WEBGL));samples=(software?[]:sampleChoices).find(n=>W*H*n*(hdr?12:8)<=28*1024*1024)||1;
 if(samples>1){
  if(!multiFbo){multiFbo=g.createFramebuffer();colorMulti=g.createRenderbuffer();depthMulti=g.createRenderbuffer();}
  g.bindFramebuffer(g.FRAMEBUFFER,multiFbo);g.bindRenderbuffer(g.RENDERBUFFER,colorMulti);g.renderbufferStorageMultisample(g.RENDERBUFFER,samples,hdr?g.RGBA16F:g.RGBA8,W,H);g.framebufferRenderbuffer(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.RENDERBUFFER,colorMulti);
  g.bindRenderbuffer(g.RENDERBUFFER,depthMulti);g.renderbufferStorageMultisample(g.RENDERBUFFER,samples,g.DEPTH_COMPONENT24,W,H);g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,depthMulti);
  if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)samples=1;
 }
 g.bindFramebuffer(g.FRAMEBUFFER,target);}""")
 one('resize(w,h);let P=', 'const Wd=Math.max(w,Math.round(canvas.clientWidth*cap*(c.scale||1))),Hd=Math.max(h,Math.round(canvas.clientHeight*cap*(c.scale||1)));resize(w,h,Wd,Hd);let P=')
 one('mirrors.render(P,f,rt,up,mvp,w,h,hdr,','mirrors.render(P,f,rt,up,mvp,aw,ah,hdr,')
 one('g.bindFramebuffer(g.FRAMEBUFFER,target);drawView(mvp', 'g.bindFramebuffer(g.FRAMEBUFFER,samples>1?multiFbo:target);drawView(mvp')
 one('optics.meter(ct,dt);g.viewport(0,0,w,h);', '''if(samples>1){g.bindFramebuffer(g.READ_FRAMEBUFFER,multiFbo);g.bindFramebuffer(g.DRAW_FRAMEBUFFER,target);g.blitFramebuffer(0,0,w,h,0,0,w,h,g.COLOR_BUFFER_BIT,g.NEAREST);}
optics.meter(ct,dt,viewUV);g.viewport(0,0,aw,ah);''')
 one("g.uniform1i(U(ton,'scene'),4);","g.uniform1i(U(ton,'scene'),4);g.uniform2fv(U(ton,'viewUV'),viewUV);")
 one('fb:[ww,hh],crossing:', 'fb:[ww,hh],display:[aw,ah],hdrSamples:samples,displayAllocations:allocs,crossing:')
 p.write_text(s)
p=d/'optical-module.js';s=p.read_text()
if 'uniform vec2 viewUV;'not in s:
 assert 'uniform float dt;uniform int firstReading;'in s and 'meter(scene,dt){'in s
 s=s.replace('uniform float dt;uniform int firstReading;', 'uniform float dt;uniform int firstReading;uniform vec2 viewUV;').replace('texture(scene,q).rgb', 'texture(scene,q*viewUV).rgb').replace('meter(scene,dt){','meter(scene,dt,viewUV=[1,1]){').replace("g.uniform1i(g.getUniformLocation(m,'scene'),4);","g.uniform1i(g.getUniformLocation(m,'scene'),4);g.uniform2fv(g.getUniformLocation(m,'viewUV'),viewUV);")
 p.write_text(s)
print('Installed stable HDR targets + hardware MSAA where available.')
