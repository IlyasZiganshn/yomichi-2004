"""Apply new camera/planars to the driver's already optics-integrated copy; no mutation of original by default."""
from pathlib import Path
import shutil,sys
inp,out=map(Path,sys.argv[1:3]);s=inp.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(a[:60]+f': {s.count(a)} matches')
 s=s.replace(a,b,1)
one("import {probeGLSL","import {planarGLSL,makePlanars} from './planars.mjs';\nimport {daylightGain,transferGLSL} from './photographic.mjs';\nimport {probeGLSL")
one("material+probeGLSL+skyGLSL+","material+probeGLSL+skyGLSL+planarGLSL+")
one("void main(){if((transparentOnly==0","void main(){if(dot(yClip,vec4(p,1.))<0.)discard;if((transparentOnly==0")
one("vec3 capture=yWindowReflection(p,V,N,.07);","vec3 capture=yMirroredGlass(p,V,N,.07);")
beg=s.index('const tonemap=II+');end=s.index('function program(',beg)
s=s[:beg]+"""const tonemap=II+transferGLSL+`in vec2 uv;out vec4 o;uniform sampler2D scene;uniform sampler2D meter;uniform float exposure;
void main(){vec2 m=texture(meter,vec2(.5)).rg;float autoEV=(m.x+m.y/255.)*7.-4.;float scale=exposure>0.?exposure*\${daylightGain.toFixed(9)}:exp2(autoEV);
o=vec4(yPhotographic(texture(scene,uv).rgb*scale),1.);}`;
""".replace('\\$','$')+s[end:]
one('let mid=[0,3,-11]','let mirrors=makePlanars(g,geo,mul,U);let mid=[0,3,-11]')
beg=s.index('g.bindFramebuffer(g.FRAMEBUFFER,target);g.viewport(0,0,w,h);g.clear(g.DEPTH_BUFFER_BIT);g.disable(g.DEPTH_TEST);g.useProgram(sSky);')
end=s.index('if(W.glassCount){g.uniform1i',beg);body=s[beg:end]
body=body.replace('g.bindFramebuffer(g.FRAMEBUFFER,target);g.viewport(0,0,w,h);','g.viewport(0,0,Wv,Hv);')
body=body.replace("['fw',f],['rt',rt],['up',up]","['fw',vf],['rt',vrt],['up',vup]").replace("'aspect'),w/h","'aspect'),Wv/Hv")
body=body.replace("g.useProgram(main);optics.bind(main);","g.useProgram(main);optics.bind(main);if(passMirror)mirrors.disable(main);else mirrors.bind(main);g.uniform4fv(U(main,'yClip'),clip);")
body=body.replace("'eye'),P","'eye'),vP").replace("'mvp'),false,mvp","'mvp'),false,vM").replace("drawn=groups.draw(0,mvp,P)","const ct=groups.draw(0,vM,vP);if(!passMirror)drawn=ct")
s=s[:beg]+'''function drawView(vM,vP,vf,vrt,vup,clip,Wv,Hv,passMirror){
'''+body+'''}
mirrors.render(P,f,rt,up,mvp,w,h,hdr,v=>drawView(v.mvp,v.P,v.f,v.rt,v.up,v.clip,v.w,v.h,true));
g.bindFramebuffer(g.FRAMEBUFFER,target);drawView(mvp,P,f,rt,up,[0,0,0,0],w,h,false);
'''+s[end:]
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(s)
base=Path(__file__).parent
for n in ('planars.mjs','photographic.mjs'):shutil.copy(base/n,out.parent/n)
op=(inp.parent/'optical-module.js').read_text()
op=op.replace("let e=(Math.log2(.82)+4)/7","let e=(Math.log2(.24694190)+4)/7")
op=op.replace("float target=clamp(log2(.25)-logs/wsum,-2.8,1.25);","float target=clamp(log2(.15)-logs/wsum,log2(.24694190)-.7,log2(.24694190)+1.85);")
(out.parent/'optical-module.js').write_text(op)
