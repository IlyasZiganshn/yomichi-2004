"""Apply our exact-source mask + asset to a R15/R16 work tree. Does not write base or publish.

Call once after other agents' placements/GLBs are copied. Models are append-only to retain
contact atlas instanceIndex bindings. Must regenerate release manifest after integration.
"""
from pathlib import Path
import sys,json,gzip,hashlib,shutil
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'out'; d=Path(sys.argv[1]).resolve()
assert d.name!='r16-base'
sha=lambda b: hashlib.sha256(b).hexdigest()
r=json.load(open(OUT/'receipt.json'));mask=(OUT/'kosen-static-mask.json').read_bytes();maskhash=sha(mask)
mp=d/'imports/architecture/kosen-legacy-rebuild.glb.gz'
shutil.copyfile(OUT/'kosen-legacy-rebuild.glb.gz',mp)
(d/'kosen-static-mask.json').write_bytes(mask)
shutil.copyfile(OUT/'kosen-static.mjs',d/'kosen-static.mjs')
for mode in ('','evening','night'):
 p=d/mode
 scene=gzip.decompress((p/'scene.bin.gz').read_bytes())
 assert sha(scene)==r['mask']['sceneUncompressedSHA256']
 assert sha((p/'opaque-rects.json').read_bytes())==r['mask']['occluderFieldSHA256']
 f=p/'imports/placements.json'; x=json.load(open(f))
 id='legacy-kosen-r16'; assert not any(m['id']==id for m in x['models'])
 url=('../../imports/' if mode else '')+'architecture/kosen-legacy-rebuild.glb.gz?v=r16'
 x['models'].append({'id':id,'url':url,'sourceSha256':r['glbSHA256'],'adaptedSourceSha256':r['glbSHA256'],'decodedBytes':r['decodedBytes'],'transferBytes':r['transferBytes']})
 x['instances'].append({'label':'Kosen retained rail-court | measured 3 dwelling/workshop reconstruction','model':id,'position':[0,0,0],'scale':[1,1,1],'yaw':0})
 f.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
 f=p/'chunks.js'; s=f.read_text()
 old="export function packets(g,buf,triCount,vao,field)";assert old in s
 s=s.replace(old,"export function packets(g,buf,triCount,vao,field,excluded=null)")
 old="if(dv.getInt8(base+15)===-1)continue";assert old in s
 s=s.replace(old,"if(dv.getInt8(base+15)===-1||excluded?.has(i))continue")
 f.write_text(s)
 f=p/'render.js';s=f.read_text()
 old="import {packets}from './chunks.js';";assert old in s
 s=s.replace(old,"import {packets}from './chunks.js?v=kosen16';\nimport {loadKosenMask} from '"+("../" if mode else "./")+"kosen-static.mjs?v=kosen16';")
 old="const blockerField=await fetch('opaque-rects.json').then(r=>r.json());if(blockerField.source!==W.sourceSha)throw Error('Culling field mismatch');const groups=packets(g,geo,W.tris,va,blockerField);let drawn=0;"
 assert old in s
 rel='../kosen-static-mask.json' if mode else './kosen-static-mask.json'
 s=s.replace(old,"const kosenMask=await loadKosenMask(geo,W,'"+rel+"','"+maskhash+"');const blockerField=kosenMask.field;const groups=packets(g,geo,W.tris,va,blockerField,kosenMask.ids);let drawn=0;")
 f.write_text(s)
 print(mode or 'day','append model + instance; 1024 exact IDs excluded only in packets')
print('all 3 mode scenes and opaque field byte-identical; original contact slots preserved')
