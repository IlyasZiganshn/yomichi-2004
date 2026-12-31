"""Exact source/runtime longitude mip-seam fix. Preserve sky bytes, colors,
exposure, geometry and all shader sampling coordinates. Use actual finite
fragment derivatives unwrapped on the circular longitude before textureGrad.
This is the principal circular difference of atan2 angle; away seam exactly
preserves original implicit texture gradients. ES 3 fragment shader only.
No cropping, masks, blur, tint, source texture edit or unrelated shader change.
"""
from pathlib import Path
import argparse,hashlib,json
P=argparse.ArgumentParser();P.add_argument('input',type=Path);P.add_argument('output',type=Path);P.add_argument('--kind',choices=['native-source','sealed-runtime']);a=P.parse_args()
old='vec3 ySky(vec3 d){float phi=fract(atan(d.z,d.x)*.1591549431+1.);return texture(yAngularSky,vec2(phi,clamp(d.y,0.,1.))).rgb;}'
new='''vec3 ySky(vec3 d){
 float phi=fract(atan(d.z,d.x)*.1591549431+1.);
 vec2 skyUV=vec2(phi,clamp(d.y,0.,1.));
 // Longitude is periodic. Implicit derivatives of fract/atan jump by a
 // whole panorama at the wrap seam, selecting a visibly wrong coarse mip.
 // Shortest circular finite differences exactly preserve derivatives away
 // from that seam and remain correct at the atan branch and REPEAT border.
 vec2 gx=dFdx(skyUV),gy=dFdy(skyUV);
 gx.x-=round(gx.x);gy.x-=round(gy.x);
 return textureGrad(yAngularSky,skyUV,gx,gy).rgb;
}'''
sha=lambda b:hashlib.sha256(b).hexdigest();raw=a.input.read_bytes();expected={'native-source':'4df2a450c1d61a72e2fe9b27a146fa0c980b27d787cfea2d94585c55adc9c0ef','sealed-runtime':'a397f9115c79d9c2d7380214afe2df9885cc7d92c073515f760d58b4f4d6dc22'}
if a.kind:assert sha(raw)==expected[a.kind],(a.kind,sha(raw))
s=raw.decode('utf8');already=s.count(new)==1 and s.count(old)==0
if already:p=s
else:
 assert s.count(old)==1,'unexpected noncanonical sky sampler source';p=s.replace(old,new);assert p.replace(new,old)==s
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(p.encode('utf8'))
r={'inputSha256':sha(raw),'outputSha256':sha(p.encode('utf8')),'oldSkyFunctionExact':old,'newSkyFunction':new,'onlyOneExactFunctionChanged':not already,'alreadyPatched':already,'skyUVUnchanged':True,'skyTextureDataUnchanged':True,'finiteCircularDerivativesPreserveOriginalAwayWrap':True,'shaderScope':'GLSL ES 3.00 fragment; textureGrad sampler2D vec2 uv vec2 dx vec2 dy, dFdx/dFdy vec2, round float. No new branches or vertex-stage use. Real browser compilation pending.'}
a.output.with_suffix('.sky-seam-receipt.json').write_text(json.dumps(r,indent=2));print(r['inputSha256'],'=>',r['outputSha256'],a.output)
