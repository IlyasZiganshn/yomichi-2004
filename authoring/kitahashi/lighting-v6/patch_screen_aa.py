"""Conservative edge-adaptive screen-space reconstruction after photographic tone map.
Reference: NVIDIA FXAA white paper (thresholds, subpixel contrast) and Intel CMAA2
technical note. Original compact GLSL: no blanket image, material, sky, or light blur.
Run on exact runtime source and compare actual matched captures with QA-only noScreenAA.
"""
from pathlib import Path
import argparse,json,hashlib
p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
s=a.input.read_text();old='uniform vec2 viewUV;uniform float exposure;\nvoid main(){vec2 m=texture(meter,vec2(.5)).rg;'
new='''uniform vec2 viewUV;uniform float exposure;uniform float yScreenAA;
vec3 mapPixel(vec2 q,float scale){vec2 t=1./vec2(textureSize(scene,0));return yPhotographic(texture(scene,clamp(q,t*.5,viewUV-t*.5)).rgb*scale);}
float screenLuma(vec3 c){return dot(c,vec3(.299,.587,.114));}
vec3 reconstructEdge(vec2 q,float scale){
 vec3 C=mapPixel(q,scale);if(yScreenAA<.001)return C;
 vec2 t=1./vec2(textureSize(scene,0));vec2 dx=vec2(t.x,0.),dy=vec2(0.,t.y);
 vec3 A=mapPixel(q+dy,scale),B=mapPixel(q-dy,scale),D=mapPixel(q+dx,scale),E=mapPixel(q-dx,scale);
 float c=screenLuma(C),n=screenLuma(A),s=screenLuma(B),e=screenLuma(D),w=screenLuma(E);
 float lo=min(c,min(min(n,s),min(e,w))),hi=max(c,max(max(n,s),max(e,w))),span=hi-lo;
 // Do not touch low-contrast surface detail, flat areas, or sky without edges.
 if(span<max(.0312,.125*hi))return C;
 vec3 NE=mapPixel(q+dx+dy,scale),NW=mapPixel(q-dx+dy,scale),SE=mapPixel(q+dx-dy,scale),SW=mapPixel(q-dx-dy,scale);
 float ne=screenLuma(NE),nw=screenLuma(NW),se=screenLuma(SE),sw=screenLuma(SW);
 // Weighted contrast isolates unresolved one-pixel detail rather than applying
 // broad blur. Smooth edges and repeated subpixel features differently.
 float lmean=(2.*(n+s+e+w)+ne+nw+se+sw)/12.;
 float sub=clamp(abs(c-lmean)/max(span,1e-6),0.,1.);
 sub=smoothstep(.30,.94,sub);
 vec3 neighbourhood=(2.*(A+B+D+E)+NE+NW+SE+SW)/12.;
 float gx=(ne+2.*e+se)-(nw+2.*w+sw),gy=(ne+2.*n+nw)-(se+2.*s+sw);
 float normalAmount=length(vec2(gx,gy));
 vec2 g=normalize(vec2(gx,gy)+vec2(1e-12));
 vec2 along=vec2(-g.y,g.x)*t*.35;
 vec3 edgeAligned=.5*(mapPixel(q-along,scale)+mapPixel(q+along,scale));
 float edgeBlend=normalAmount>span*.8?.16:0.;
 vec3 keep=mix(C,edgeAligned,edgeBlend*yScreenAA);
 return mix(keep,neighbourhood,.72*sub*yScreenAA);
}
void main(){vec2 m=texture(meter,vec2(.5)).rg;'''
assert s.count(old)==1;s=s.replace(old,new)
old='o=vec4(yPhotographic(texture(scene,uv*viewUV).rgb*scale),1.);}'
new='o=vec4(reconstructEdge(uv*viewUV,scale),1.);}'
assert s.count(old)==1;s=s.replace(old,new)
old="g.uniform1f(U(ton,'exposure'),c.lockExposure??-1);g.drawArrays"
new="g.uniform1f(U(ton,'exposure'),c.lockExposure??-1);const yAAFlags=new URL(location.href).searchParams;g.uniform1f(U(ton,'yScreenAA'),yAAFlags.get('qa')==='1'&&yAAFlags.has('noScreenAA')?0:PROFILE.kind==='night'?.45:samples>1?.45:1.);g.drawArrays"
assert s.count(old)==1;s=s.replace(old,new)
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(s)
sha=lambda b:hashlib.sha256(b).hexdigest()
(a.output.with_suffix('.screen-aa-proof.json')).write_text(json.dumps({'inputSHA256':sha(a.input.read_bytes()),'outputSHA256':sha(a.output.read_bytes()),'scope':'Only display sampling of the physically rendered frame; no source geometry, optical field, exposure, materials, sky bytes or interaction changes. Adaptive local edge/subpixel reconstruction, low contrast early-out. Diagnostic noScreenAA only with qa=1. Actual browser A/B required.'},indent=2)+'\n')
