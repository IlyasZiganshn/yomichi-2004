"""Install into a copy of the GPU driver. Refuse unrecognized or changed anchors."""
from pathlib import Path
import sys,re,shutil
p=Path(sys.argv[1]);out=Path(sys.argv[2]);s=p.read_text()
def sub(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError('expected one renderer marker: '+a[:60]+' (found '+str(s.count(a))+')')
 s=s.replace(a,b,1)
def span(a,b,new):
 end=s.index(b,s.index(a))+len(b);sub(s[s.index(a):end],new)
sub("import {normalize","import {probeGLSL,skyGLSL,loadOptics} from './optical-module.js';\nimport {normalize")
sub("const lit=II+material+`uniform","const lit=II+material+probeGLSL+skyGLSL+`uniform")
span('vec3 sky(vec3 v){','+.115*g*vec3(1.,.88,.70);}', 'vec3 sky(vec3 v){return ySky(normalize(v));}')
span('if(kind==4||kind==1){','if(kind==1){vec3 R=reflect(-V,N);float f=.04+.96*pow(1.-nv,5.);vec3 reflection=sky(R)*mix(.21,.85,smoothstep(-.03,.80,R.y));outColor=vec4(reflection,clamp(f+.055,.07,.85));return;}','''if(kind==4){vec3 R=reflect(-V,N);vec3 glossy=yReflection(p,R,r);vec3 Fv=F0+(1.-F0)*pow(1.-nv,5.);L+=glossy*Fv;}
if(kind==1){float f=.04258+.95742*pow(1.-nv,5.);float R=2.*f/(1.+f);vec3 capture=yWindowReflection(p,V,N,.07);float T=(1.-R)*.994;outColor=vec4(capture*R/max(1.-T,.00001),1.-T);return;}''')
sub("const atmosphere=II+`in vec2 uv;","const atmosphere=II+skyGLSL+`in vec2 uv;")
span("float t=clamp(d.y+.01,0.,1.);float g=max(dot(d,sunDir),0.);","o=vec4(s,1.);",'''float g=max(dot(d,sunDir),0.);
float antialias=max(.0000004,fwidth(g));float disk=smoothstep(.99998922-antialias,.99998922+antialias,g);
vec3 s=ySky(d)+disk*vec3(176000.,162300.,132170.);
o=vec4(min(vec3(60000.),s),1.);''')
sub("uniform sampler2D scene;uniform float exposure;vec3 display", "uniform sampler2D scene;uniform sampler2D meter;uniform float exposure;vec3 display")
sub("void main(){o=vec4(display(texture(scene,uv).rgb*exposure),1.);}","void main(){vec2 m=texture(meter,vec2(.5)).rg;float autoEV=(m.r+m.g/255.)*7.-4.;float expGain=exposure>0.?exposure:exp2(autoEV);o=vec4(display(texture(scene,uv).rgb*expGain),1.);}")
sub("let main=program(g,unpack,lit),","let optics=await loadOptics(g,bytes,program,II,full);let main=program(g,unpack,lit),")
sub("g.useProgram(sSky);g.bindVertexArray(null);","g.useProgram(sSky);optics.bindSky(sSky);g.bindVertexArray(null);")
sub("g.useProgram(main);bindTex(2,","g.useProgram(main);optics.bind(main);bindTex(2,")
sub("g.bindFramebuffer(g.FRAMEBUFFER,null);g.disable(g.DEPTH_TEST);g.bindVertexArray(null);g.useProgram(ton);","optics.meter(ct,dt);g.viewport(0,0,w,h);g.bindFramebuffer(g.FRAMEBUFFER,null);g.disable(g.DEPTH_TEST);g.bindVertexArray(null);g.useProgram(ton);optics.bindMeter(ton);")
span("let targetE=c.inside?.93:.82;","g.uniform1f(U(ton,'exposure'),c.lockExposure??ex);","g.uniform1f(U(ton,'exposure'),c.lockExposure??-1);")
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(s);shutil.copy(Path(__file__).with_name('optical-module.js'),out.parent/'optical-module.js')
