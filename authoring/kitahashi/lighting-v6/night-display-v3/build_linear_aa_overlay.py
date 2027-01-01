"""Night-only live screen reconstruction: exact HDR-alpha geometry evidence.
Existing screen edge filter retained, pure sky bypass, narrowly bounded boost
for silhouettes/bright subpixel geometry. No new target/sampler/AA passes."""
from pathlib import Path
import hashlib,json,argparse,re
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('stage',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
D,O=a.stage,a.out;assert not O.exists()
profile=json.loads((D/'lighting-profile.json').read_text());assert profile['kind']=='night'
old=(D/'render.js').read_text()
assert sha(D/'render.js')=='a2ab3dc222702a4b5325fb0919fcea47a4d93baf6df252f41c21264747a78387'
assert sha(D/'optical-module.js')=='1f76a3f253dee9d4ad7c9b63de0fabd7c9f21132880746a62ac845db74441210'
assert sha(D/'night-sky-cube.mjs')=='e46d2ea3a3a97b5dffc3c2d64449ce98d1a9ff3ea1d9db5532074f8126858202'
assert sha(D/'photographic.mjs') in ['c031684c00d905c7ee296a57c9f17730fb117a5236939af36dccf5a08f1b4d42','f920bc006a5a0787b8bf483de8ea11d1ae73b0f4bc83f9e33a573e7e1b691b7c']
assert 'o=vec4(min(vec3(60000.),s),0.);' in old and 'outColor=vec4(max(L,vec3(0.)),1.);' in old
start=old.index('vec3 mapPixel(vec2 q,float scale)');end=old.index('void main(){vec2 m=texture(meter',start)
before=old[start:end]
assert before.count('vec3 reconstructEdge(')==1 and before.endswith('}\n')
new='''// The HDR alpha marks sky (0) versus opaque geometry (1); blended
// glass may have intermediate alpha. It is evidence, not sample-perfect coverage.
vec4 scenePixel(vec2 q){vec2 t=1./vec2(textureSize(scene,0));return texture(scene,clamp(q,t*.5,viewUV-t*.5));}
vec3 mapPixel(vec2 q,float scale){return yPhotographic(scenePixel(q).rgb*scale);}
float screenLuma(vec3 c){return dot(c,vec3(.299,.587,.114));}
vec3 reconstructEdge(vec2 q,float scale){
 vec4 c0=scenePixel(q);vec3 C=yPhotographic(c0.rgb*scale);if(yScreenAA<.001)return C;
 vec2 t=1./vec2(textureSize(scene,0));vec2 dx=vec2(t.x,0.),dy=vec2(0.,t.y);
 vec4 a0=scenePixel(q+dy),b0=scenePixel(q-dy),d0=scenePixel(q+dx),e0=scenePixel(q-dx);
 vec3 A=yPhotographic(a0.rgb*scale),B=yPhotographic(b0.rgb*scale),D=yPhotographic(d0.rgb*scale),E=yPhotographic(e0.rgb*scale);
 float c=screenLuma(C),n=screenLuma(A),s=screenLuma(B),e=screenLuma(D),w=screenLuma(E);
 float lo=min(c,min(min(n,s),min(e,w))),hi=max(c,max(max(n,s),max(e,w))),span=hi-lo;
 if(span<max(.0312,.125*hi))return C;
 vec4 ne0=scenePixel(q+dx+dy),nw0=scenePixel(q-dx+dy),se0=scenePixel(q+dx-dy),sw0=scenePixel(q-dx-dy);
 float alo=min(c0.a,min(min(a0.a,b0.a),min(d0.a,e0.a))),ahi=max(c0.a,max(max(a0.a,b0.a),max(d0.a,e0.a)));
 alo=min(alo,min(min(ne0.a,nw0.a),min(se0.a,sw0.a)));ahi=max(ahi,max(max(ne0.a,nw0.a),max(se0.a,sw0.a)));
 // Do not filter a purely celestial footprint. In particular, never reinterpret
 // catalog stars as unresolved material detail. This retains the original point flux sampling.
 if(ahi<=.0001)return C;
 vec3 NE=yPhotographic(ne0.rgb*scale),NW=yPhotographic(nw0.rgb*scale),SE=yPhotographic(se0.rgb*scale),SW=yPhotographic(sw0.rgb*scale);
 float ne=screenLuma(NE),nw=screenLuma(NW),se=screenLuma(SE),sw=screenLuma(SW);
 float lmean=(2.*(n+s+e+w)+ne+nw+se+sw)/12.;
 float ratio=clamp(abs(c-lmean)/max(span,1e-6),0.,1.);
 float sub=smoothstep(.30,.94,ratio);
 vec3 neighbourhood=(2.*(A+B+D+E)+NE+NW+SE+SW)/12.;
 float gx=(ne+2.*e+se)-(nw+2.*w+sw),gy=(ne+2.*n+nw)-(se+2.*s+sw);
 float normalAmount=length(vec2(gx,gy));
 vec2 grad=normalize(vec2(gx,gy)+vec2(1e-12));
 vec2 along=vec2(-grad.y,grad.x)*t*.35;
 // Geometry-bound increase; low-contrast surface detail still uses exact early-out.
 float cover=smoothstep(.12,.65,ahi-alo)*smoothstep(.30,.75,ahi);
 float bright=smoothstep(.55,.82,hi)*smoothstep(.16,.38,span)*smoothstep(.30,.68,ratio)*smoothstep(.50,.95,c0.a);
 float strength=mix(yScreenAA,min(1.,1.85*yScreenAA),max(cover,bright));
 // Estimate subpixel shape from existing alpha samples. Diagonal steps and
 // thin silhouettes receive a bounded single-source-texel reconstruction.
 float amean=(2.*(a0.a+b0.a+d0.a+e0.a)+ne0.a+nw0.a+se0.a+sw0.a)/12.;
 float ax=(ne0.a+2.*d0.a+se0.a)-(nw0.a+2.*e0.a+sw0.a),ay=(ne0.a+2.*a0.a+nw0.a)-(se0.a+2.*b0.a+sw0.a);
 float diagonal=2.*abs(ax*ay)/max(1e-6,ax*ax+ay*ay);
 float covSub=smoothstep(.34,.78,abs(c0.a-amean));
 float silhouetteBlend=cover*(.42*covSub+.12*diagonal)*strength;
 vec3 edgeAligned=.5*(mapPixel(q-along,scale)+mapPixel(q+along,scale));
 float edgeBlend=normalAmount>span*.8?.16:0.;
 // Original display-domain filter away from the targeted edges.
 vec3 oldKeep=mix(C,edgeAligned,edgeBlend*yScreenAA);
 vec3 original=mix(oldKeep,neighbourhood,.72*sub*yScreenAA);
 // Coverage integrates *linear radiance*, before camera transfer. Avoid
 // averaging already tone-mapped pixels (which underestimates small bright samples).
 float gate=max(cover,bright);
 if(gate<=.001)return original;
 vec3 nHDR=(2.*(a0.rgb+b0.rgb+d0.rgb+e0.rgb)+ne0.rgb+nw0.rgb+se0.rgb+sw0.rgb)/12.;
 vec3 eHDR=.5*(scenePixel(q-along).rgb+scenePixel(q+along).rgb);
 vec3 keepHDR=mix(c0.rgb,eHDR,edgeBlend*strength);
 float blendWeight=min(.64,max(.72*sub*strength,silhouetteBlend));
 vec3 resolved=yPhotographic(mix(keepHDR,nHDR,blendWeight)*scale);
 return mix(original,resolved,gate);
}
'''
text=old[:start]+new+old[end:];assert old[:start]==text[:start] and text.endswith(old[end:])
O.mkdir();(O/'render.js').write_text(text)
r={'status':'SOURCE_READY_FOR_SHADER_QA','kind':'night','oldFiles':{'render.js':sha(D/'render.js')},'newFiles':{'render.js':sha(O/'render.js')},'requiredUnchangedV2':{f:sha(D/f)for f in ['optical-module.js','night-sky-cube.mjs','lighting-profile.json']},'compatibleIndependentTransferSHA256':['c031684c00d905c7ee296a57c9f17730fb117a5236939af36dccf5a08f1b4d42','f920bc006a5a0787b8bf483de8ea11d1ae73b0f4bc83f9e33a573e7e1b691b7c'],'scope':'Only night live full-screen linear-radiance edge reconstruction helper. All source radiance and actual meter/geometry/render resolution/MSAA/P capture unchanged. Pure celestial footprint bypass; approximate single-source-texel neighborhood, not true added subpixel visibility. Candidate requires visual A/B.','sources':['https://developer.download.nvidia.com/assets/gamedev/files/sdk/11/FXAA_WhitePaper.pdf','https://research.nvidia.com/publication/2011-02_subpixel-reconstruction-antialiasing','https://google.github.io/filament/main/filament.html']}
(O/'overlay-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
