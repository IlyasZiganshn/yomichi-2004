#!/usr/bin/env python3
"""Append exact mixed solar disk fields to the old RG8 receiver atlas."""
from pathlib import Path
import gzip,struct,sys,shutil,json
from hashlib import sha256
import numpy as np
root=Path(__file__).resolve().parent
d=Path(sys.argv[1]).resolve()
if d.name in {'candidate-v2-play','v2stage','fixture'}:raise SystemExit('Frozen build: no mixed solar field')
def change(s,a,b):
 if s.count(a)!=1:raise ValueError('unexpected engine source anchor '+a[:100])
 return s.replace(a,b)
source=Path(sys.argv[2]).resolve()
receipt=json.loads((source.parent/'mixed-ground-report.json').read_text())
assert receipt['productionABI'] and receipt['width']==640 and receipt['height']==1536 and receipt['layers']==2
assert receipt['nativeStaticAndGltfStaticIncluded'] and not receipt['dynamicModelsIncluded'] and receipt['solarSamples']>=32
expected=[(0,'(z-4)/32','(x-8)/60',[8,4,68,36]),(1,'(x+23)/38','(z+74)/39',[-23,-74,15,-35])]
assert [(r['layer'],r['u'],r['v'],r['boundsXZ']) for r in receipt['regions']]==expected,'mixed solar coordinate ABI mismatch'
irr=json.loads((d/'imports'/'irradiance.json').read_text())
assert irr['inputDigest']==receipt['geometryDigest'],'mixed solar receiver and district HDR capture came from different geometry'
packed=source.read_bytes();assert sha256(packed).hexdigest()==receipt['sha256'],'mixed ground gzip SHA mismatch'
raw=gzip.decompress(packed);assert sha256(raw).hexdigest()==receipt['rawHash']

magic,w,h,l=struct.unpack_from('<4I',raw)
assert (magic,w,h,l)==(0x314d5359,640,1536,2)
assert len(raw)==16+w*h*l*2
a=np.frombuffer(raw,dtype='u1',offset=16).reshape(2,h,w,2)
for k,p in enumerate(a):
 valid=p[:,:,1]>0
 if valid.mean()<.10:raise ValueError('mixed solar region is empty '+str(k))
 levels=np.unique(p[:,:,0][valid])
 if len(levels)<8 or levels[0]>120 or levels[-1]<248:raise ValueError('mixed solar field lacks a physical lit/shade/penumbra range '+str(k))
 print('region',k,'valid fraction',round(valid.mean(),5),'sun range',int(p[:,:,0][valid].min()),int(p[:,:,0][valid].max()),'partial',int(((p[:,:,0]>0)&(p[:,:,0]<255)&valid).sum()))
oldPath=d/'imports'/'ground-receivers.bin.gz';old=gzip.decompress(oldPath.read_bytes())
assert struct.unpack_from('<3I',old)==(0x354e5553,640,1536) and len(old)==12+w*h*4*2
combined=struct.pack('<3I',0x364e5553,w,h)+old[12:]+raw[16:]
assert combined[12:len(old)]==old[12:]
print('old layers SHA:',sha256(old[12:]).hexdigest(),'new mixed SHA:',sha256(raw).hexdigest(),'combined decoded bytes:',len(combined))
renderer=d/'render.js';s=renderer.read_text()
s="import {mixedSunGLSL} from './mixed-sun.mjs';\n"+s
s=change(s,'const float PI=3.14159265;',"${mixedSunGLSL('yGroundSun')}\nconst float PI=3.14159265;")
s=change(s,'float visibility(vec3 P,vec3 N){','''float visibility(vec3 P,vec3 N){
 vec2 measured=yMixedSun(P,n);if(kind==2||kind==1)measured=vec2(1.,0.);
 if(measured.y>.999)return measured.x*crossingVisibility(P,N);''')
s=change(s,'textureSize(yGroundSun,0).z==4&&','textureSize(yGroundSun,0).z>=4&&')
s=change(s,'return field.r*crossingVisibility(P,N)*importedVisibility(P,N);','return mix(field.r*importedVisibility(P,N),measured.x,measured.y)*crossingVisibility(P,N);')
s=change(s,'return sum/9.*crossingVisibility(P,N)*importedVisibility(P,N);','return mix(sum/9.*importedVisibility(P,N),measured.x,measured.y)*crossingVisibility(P,N);')
s=change(s,'glayers=(gm===0x344e5553||gm===0x354e5553)?4:gm===0x324e5553?2:1;','glayers=gm===0x364e5553?6:(gm===0x344e5553||gm===0x354e5553)?4:gm===0x324e5553?2:1;')
s=change(s,'gm!==0x344e5553&&gm!==0x354e5553)', 'gm!==0x344e5553&&gm!==0x354e5553&&gm!==0x364e5553)')
s=change(s,'gm===0x354e5553?-21:-18','gm===0x354e5553||gm===0x364e5553?-21:-18')
# The same GL texture object is supplied to the imported pass, which frees
# its old rough slot at compile time whenever the physical mixed probes exist.
s=change(s,'createImportsRenderer(g,{program,','createImportsRenderer(g,{program,measuredSun:gsTex,')
imports=d/'imports-render.mjs';t=imports.read_text()
t="import {mixedSunGLSL} from './mixed-sun.mjs';\n"+t
t=change(t,'export async function createImportsRenderer(g,{program,','export async function createImportsRenderer(g,{program,measuredSun,')
t=change(t,"+importedShadowGLSL+townGLSL+`","+importedShadowGLSL+townGLSL+mixedSunGLSL('mixedSunAtlas',true)+`")
t=change(t,'float sh=oldVisible(wp,Ng)*importedVisibility(wp,Ng)*crossingVisibility(wp,Ng);','''vec2 disk=(alphaBlend!=0||isFoliage!=0)?vec2(1.,0.):yMixedSun(wp,Ng);
 float sunFraction=disk.y>.999?disk.x:mix(oldVisible(wp,Ng)*importedVisibility(wp,Ng),disk.x,disk.y);
 float sh=sunFraction*crossingVisibility(wp,Ng);''')
fragmentAnchor="const fragment=exactBaseline||flags.has('noSpecialize')?fullFragment:activeFragment;"
if fragmentAnchor not in t:fragmentAnchor="const fragment=disableVis?fullFragment:activeFragment;"
t=change(t,fragmentAnchor,"if(!active)throw Error('Mixed solar map requires matched district radiance');const fragment=activeFragment;")
t=change(t,"dielectric.bind(pr);moving.bindShadow(pr);town.bind(U);bindShadow(pr);","dielectric.bind(pr);moving.bindShadow(pr);town.bind(U);bindShadow(pr);bind(11,g.TEXTURE_2D_ARRAY,measuredSun);g.uniform1i(U('mixedSunAtlas'),11);")
if '--check-only' in sys.argv: print('check-only: source/data compatibility passed');sys.exit(0)
shutil.copy2(root/'mixed-sun.mjs',d/'mixed-sun.mjs');shutil.copy2(source.parent/'mixed-ground-report.json',d/'imports'/'mixed-ground-report.json');renderer.write_text(s);imports.write_text(t)
oldPath.write_bytes(gzip.compress(combined,compresslevel=6,mtime=0))
print('Combined SUN6: four byte-identical old layers plus two new physical measured layers, one GPU array/sampler.')
