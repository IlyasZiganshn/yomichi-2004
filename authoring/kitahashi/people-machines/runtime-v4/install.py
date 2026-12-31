#!/usr/bin/env python3
"""Final V4 dynamic stage for the V3 cascade/mixed-sun/visibility runtime.
Run on a fresh staged dist AFTER native V4 bake/cook, Kana, capsule and engine-next
install/visibility/cascade/mixed-sun/display sky. No static, train or GI asset rewrite.
"""
from pathlib import Path
import sys,subprocess,json,hashlib
R=Path(__file__).resolve().parent.parent;D=Path(sys.argv[1]).resolve()
if D.name in {'v3-sealed','candidate-v2-play','v2stage','v3-authored','v3-cooked-partial','v4-raw-preflight'}:raise SystemExit('Frozen/uncooked candidate forbidden; use a fresh final V4 dist.')
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError('Missing/ambiguous V4 hook: '+a[:130])
 return s.replace(a,b,1)
def patch(f,mark,func):
 p=D/f;s=p.read_text()
 if mark not in s:
  t=func(s);p.write_text(t)
# Fail if installing on stale/precook geometry.
assert (D/'cascade-shadow.mjs').exists() and (D/'mixed-sun.mjs').exists() and (D/'visibility.mjs').exists(), 'Required V3 engine ABI'
assert 'createResidentRenderer' in (D/'render.js').read_text() and 'cullM=vM' in (D/'render.js').read_text()
doc=json.loads((D/'imports/placements.json').read_text());assert {'rail-mast','rail-gearbox'}<={x['id']for x in doc['models']}, 'V4 static rail stage must precede optical bake'
assert 'radiance' in json.loads((D/'imports/irradiance.json').read_text()), 'native GI must be installed'
def run(f):subprocess.run([sys.executable,str(R/f),str(D)],check=True)
# The original two standalone installers are idempotent for main/runtime
# hooks but copy the actor module from its untouched original each invocation.
run('photographer/integrate.py');run('rail/integrate_rail.py')
def actor(s):
 s=rep(s,"import {loadGLTF}", "import {clipPlanes,intersects} from './visibility.mjs';import {loadGLTF}")
 s=rep(s,'const H=',"""// V4 ABI: do not bind a 2D material to unit3, which belongs to native
// per-triangle irradiance across ALL draw views (including mirrors).
const PHOTO_BOX=[[5.62,.10,4.30],[6.73,2.22,5.62]];
const H=""")
 # Conservative full animated bounds, not rest-pose LOD or mesh clipping.
 s=rep(s,"function draw(m,P,clip){if(!state)return;const ctr=[...target,1],p=[0,1,2,3].map(i=>m[i]*ctr[0]+m[4+i]*ctr[1]+m[8+i]*ctr[2]+m[12+i]),guard=1.9*Math.max(1,Math.abs(m[0]),Math.abs(m[5]));if(p[3]<-guard||Math.abs(p[0])>p[3]+guard||Math.abs(p[1])>p[3]+guard)return;", "function draw(m,P,clip,cullM=m){if(!state||!intersects(PHOTO_BOX,clipPlanes(cullM),clip)||imports.occluded(PHOTO_BOX))return;")
 s=rep(s,"[3,2,'normalMap']","[4,2,'normalMap']")
 # Match V3 imported shader's actual geometric receiver normal, TBN and micropixel specular variance.
 s=rep(s,"vec3 N=normalize(wn),dx=dFdx(wp),dy=dFdy(wp);vec2 s=dFdx(U),t=dFdy(U);vec3 q=cross(dy,N),v=cross(N,dx),T=q*s.x+v*t.x,B=q*s.y+v*t.y;float k=max(dot(T,T),dot(B,B));if(k>1e-18){vec3 Z=texture(normalMap,U).rgb*2.-1.;N=normalize(mat3(T*inversesqrt(k),B*inversesqrt(k),N)*Z);}","""vec3 V=normalize(eye-wp),Ng=normalize(wn);if(dot(Ng,V)<0.)Ng=-Ng;vec3 N=Ng,dx=dFdx(wp),dy=dFdy(wp);vec2 s=dFdx(U),t=dFdy(U);float det=s.x*t.y-s.y*t.x;
 if(abs(det)>1e-12){vec3 T=(dx*t.y-dy*s.y)/det,B=(dy*s.x-dx*t.x)/det;T-=Ng*dot(Ng,T);if(dot(T,T)>1e-12&&dot(B,B)>1e-12){T=normalize(T);B=normalize(cross(Ng,T))*sign(dot(cross(Ng,T),B));vec3 Z=texture(normalMap,U).rgb*2.-1.;N=normalize(mat3(T,B,Ng)*Z);}}""")
 s=rep(s,'wp+N*.013','wp+Ng*.016')
 s=rep(s,'crossingVisibility(wp,N)*importedVisibility(wp,N)','crossingVisibility(wp,Ng)*importedVisibility(wp,Ng)')
 s=rep(s,'vec3 V=normalize(eye-wp),L=sunDir,H=normalize(L+V);','vec3 L=sunDir,H=normalize(L+V);')
 s=rep(s,'r=clamp(orm.g,.16,.99)','r=clamp(sqrt(orm.g*orm.g+min(.16,.18*(dot(dFdx(N),dFdx(N))+dot(dFdy(N),dFdy(N))))),.16,.99)')
 # Use dedicated measured V4 head-height capture rather than blending a room and its entrance
 # when exact capture was baked; tolerate V3 field in CPU-only compatibility fixture.
 s=rep(s,'p[2]>3.30&&p[2]<11.30','p[2]>3.30&&p[2]<11.30&&p[1]>.55&&p[1]<2.30')
 s=rep(s,'const inside=irr.positions','let inside=irr.positions')
 s=rep(s,"if(!inside.length)throw Error('Missing precomputed Hoshino interior light probes');const sh=", "if(!inside.length)throw Error('Missing precomputed Hoshino interior light probes');if(inside[0][1]<.12)inside=inside.slice(0,1);const sh=")
 return s
patch('photographer-render.mjs','V4 ABI:',actor)
def cross(s):
 s="import {cascadeShadowGLSL} from './cascade-shadow.mjs';\n"+s
 s=rep(s,'rough+railLightGLSL+dynamicShadowGLSL+', 'rough+railLightGLSL+dynamicShadowGLSL+cascadeShadowGLSL+')
 s=rep(s,'float vol=onRail==1?railSunVisibility(railS,p):1.;','float vol=onRail==1?railSunVisibility(railS,p):importedVisibility(p,n);')
 s=rep(s,'return min(sum/9.,vol)*crossingVisibility(p,n);','return (onRail==1?min(sum/9.,vol):(sum/9.)*vol)*crossingVisibility(p,n);')
 s=rep(s,'},bindShadow,draw(s,vM,P,clip){','},bindShadow,draw(s,vM,P,clip,bindImported){')
 s=rep(s,'rail.bind(pr);bindShadow(pr);g.activeTexture','rail.bind(pr);bindShadow(pr);bindImported(pr);g.activeTexture')
 return s
patch('crossing-render.js',"import {cascadeShadowGLSL}",cross)
def views(s):
 s=rep(s,'photographer.draw(vM,vP,clip);','photographer.draw(vM,vP,clip,cullM);')
 return rep(s,'moving.draw(c.crossing,vM,vP,clip);','moving.draw(c.crossing,vM,vP,clip,imports.bindShadow);')
patch('render.js','moving.draw(c.crossing,vM,vP,clip,imports.bindShadow)',views)
print('V4 dynamic ABI installed: 2D texture slots isolated, Hoshino cullM/mixed receiver and cascade-compatible moving rail, preserved train/Kana atlas.')
