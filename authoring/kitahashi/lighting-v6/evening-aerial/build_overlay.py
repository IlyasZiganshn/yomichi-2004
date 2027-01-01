"""Exact local-air correction overlay for the independently verified R7 evening.
Same sky and direct solar source coefficients, only finite surface-view medium."""
from pathlib import Path
import argparse,hashlib,json,re,sys
p=argparse.ArgumentParser();p.add_argument('stage',type=Path);p.add_argument('sky_source',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
D,O=a.stage,a.out;assert not O.exists()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
prof=json.loads((D/'lighting-profile.json').read_text());assert prof['kind']=='evening' and prof['skyModel']=='clear spherical atmosphere single-scattering Rayleigh+Mie+ozone; actual Earth shadow, no LUT color grade; multiple scatter/clouds omitted'
assert sha(D/'lighting-profile.json')=='42f4b040aab6ffb125fbcafba2f50e54dd32bcad717988eb2f908294c0b0fae0'
s=a.sky_source.read_text();assert 'BR=np.array([.005802,.013558,.0331]); BM_S=np.array([.003996]*3); BM_E=np.array([.00444]*3); BO=np.array([.00065,.001881,.000085]); G=.8' in s and 'HR,HM=8.,1.2' in s
assert sha(D/'sky-angular.bin.gz')==prof['skyAngularSHA256'] and sha(D/'sky-display.bin.gz')==prof['skyDisplaySHA256']
changes={
 'render.js':('e9fdc9426e9b6aa8619ad4fb5923647857e02a27e2229f15a5506371fabc22c0','+dynamicShadowGLSL+importedShadowGLSL+`','+dynamicShadowGLSL+importedShadowGLSL+aerialPerspectiveGLSL+`','float depth=length(p-eye);L=mix(L,sky(normalize(p-eye)),1.-exp(-depth*.00085));','L=yLocalAir(L,p,eye,sunDir,sunRGB,sm,lm);'),
 'imports-render.mjs':('aef1b97ca7c551f9ffddf6430051d7c2e8e2cfeda66f54445527609d25b59384','+dyn+importedShadowGLSL+townGLSL','+dyn+importedShadowGLSL+aerialPerspectiveGLSL+townGLSL','mix(max(vec3(0.),L),ySky(normalize(wp-eye)),1.-exp(-length(wp-eye)*.00085))','yLocalAir(max(vec3(0.),L),wp,eye,sunDir,sunRGB,oldShadow,oldLM)'),
 'crossing-render.js':('0d4d3ad18afce9677fd8427ae212d418a21fc7e6ca7aba731c4a5e4bc165fe44','+dynamicShadowGLSL+cascadeShadowGLSL+`','+dynamicShadowGLSL+cascadeShadowGLSL+aerialPerspectiveGLSL+`','L=mix(L,ySky(normalize(wP-eye)),1.-exp(-length(wP-eye)*.00085));','L=yLocalAir(L,wP,eye,sunDir,sunRGB,sm,lm);')
}
assert sha(D/'cascade-shadow.mjs')=='cb21cf719503571bd8da6886a7b5bc5935ab88b63b730ce2235d3827cbe735b1'
O.mkdir();f=Path(__file__).resolve().with_name('aerial-perspective.mjs');(O/f.name).write_bytes(f.read_bytes())
oldFiles={};newFiles={f.name:sha(O/f.name)}
for k,(want,aa,bb,xx,yy) in changes.items():
 old=D/k;assert sha(old)==want,(k,'changed base; exact rebase required');raw=old.read_text();assert raw.count(aa)==raw.count(xx)==1
 out="import {aerialPerspectiveGLSL} from './aerial-perspective.mjs';\n"+raw.replace(aa,bb,1).replace(xx,yy,1)
 assert out.count('.00085')==0
 (O/k).write_text(out);oldFiles[k]=want;newFiles[k]=sha(O/k)
r={'status':'SOURCE_READY_FOR_ACTUAL_QA','profileSHA256':sha(D/'lighting-profile.json'),'skySourceSHA256':sha(a.sky_source),'profileKind':'evening','solarDirection':prof['solarDirection'],'solarEoverPi':prof['solarEoverPi'],'oldFiles':oldFiles,'newFiles':newFiles,'requiredUnchanged':{k:sha(D/k)for k in ['lighting-profile.json','lighting-profile.mjs','sky-angular.bin.gz','sky-display.bin.gz','optical-module.js','photographic.mjs','cascade-shadow.mjs','town-field.mjs','imports/irradiance.json','imports/district-specular.bin.gz']},'scope':'Only finite camera-to-surface atmospheric transport. Actual sky/sun GL shader, emitted/incident surface light, native fields, tone, resolution, materials and geometry unchanged. Three equal segment strata use existing static solar shadow-depth maps, no new texture sampler. Ground source coefficients as authored, no new scene tint. Volume shadows approximate: depth maps, finite 3 samples, no dynamic moving occluders or second-order air scatter. Actual browser A/B required.','primaryPhysicsReferences':['https://www.pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer','https://ebruneton.github.io/precomputed_atmospheric_scattering/atmosphere/functions.glsl','https://diglib.eg.org/items/0af15b7c-795a-4cca-97d3-4cc9b99126e4']}
(O/'overlay-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
