"""Validate that a GPU texture cook came from exactly the reflectance source and
meshes used for a native bake. GPU ETC2 and smaller embedded fallback pictures
are *not* pixel-identical and this deliberately does not assert that they are.
"""
from pathlib import Path
import json,struct,sys,hashlib,copy
from geometry_lock import optical_lock,data,sha,enc

def parts(b):
 n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]

def check(before,after,lock):
 before,after=Path(before),Path(after);source=optical_lock(before);assert source['canonicalGeometry']==lock['canonicalGeometry'],'wrong authored district receipt';current=optical_lock(after);A=source['components'];B=current['components'];assert all(A[k]==B[k] for k in A if k!='staticGLBs'),'poses, older area, sky or calibration changed';p0=json.loads((before/'imports/placements.json').read_text());p1=json.loads((after/'imports/placements.json').read_text());asset={q['id']:q for q in p0['models']};assert set(asset)==set(q['id']for q in p1['models']);res={'models':0,'exactOriginalViews':0,'sourceImageProvenance':0,'gpuRefs':0,'gpuPages':0};prs=None
 if p1.get('textureStorage'):
  zpath=after/'imports'/p1['textureStorage'];prs=json.loads(zpath.read_text());
  for pp in prs['pages']:
   blob=(zpath.parent/pp['url']).read_bytes();assert len(blob)==pp['transferBytes']and sha(blob)==pp['sha256'];res['gpuPages']+=1
 for item in p1['models']:
  name=item['id'];a=data(before/'imports'/asset[name]['url']);b=data(after/'imports'/item['url']);assert sha(a)==A['staticGLBs'][name] and sha(b)==B['staticGLBs'][name];res['models']+=1
  if a==b:continue
  assert item['adaptedSourceSha256']==sha(a);assert item.get('sourceSha256',sha(b))==sha(b);g,x=parts(a);h,y=parts(b);ia={v['bufferView']for v in g.get('images',[])};assert len(g['bufferViews'])==len(h['bufferViews']);h['buffers']=g['buffers']
  for k,(s,t) in enumerate(zip(g['bufferViews'],h['bufferViews'])):
   aa=s.get('byteOffset',0);bb=t.get('byteOffset',0);assert {z:v for z,v in s.items() if z not in ['byteOffset','byteLength']}=={z:v for z,v in t.items() if z not in ['byteOffset','byteLength']}
   if k not in ia:assert x[aa:aa+s['byteLength']]==y[bb:bb+t['byteLength']];res['exactOriginalViews']+=1
  h['bufferViews']=g['bufferViews'];
  for i,(u,v) in enumerate(zip(g.get('images',[]),h.get('images',[]))):
   w=g['bufferViews'][u['bufferView']];s=w.get('byteOffset',0);imsha=sha(x[s:s+w['byteLength']]);ref=v.get('extras',{}).pop('yomichiRaster',None);assert ref and ref['id']==imsha;res['sourceImageProvenance']+=1
   if not v['extras']and 'extras'not in u:v.pop('extras')
   for tx,rolemap in ref['refs'].items():
    for role,record in rolemap.items():
     if prs:
      r=prs['records'][record];assert r['role']==role;rev=3 if role=='a'else 2;xkey=json.dumps([imsha,role,r['sampler'],rev],separators=(',',':'),ensure_ascii=False).encode();assert sha(xkey)==record;assert len(r['levels'])>0 and r['levels'][-1][:2]==[1,1];res['gpuRefs']+=1
  assert g==h,f'Mesh/layout/material/accessor/glTF changes beyond optical texture transport: {name}'
 res.update(sourceGeometry=source['canonicalGeometry'],shippingPackedInputs=current['canonicalGeometry'],q='Shader texture compression/fallback approximation; identical source maps, topology, parameters, samplers, vertex fields, transforms, old geometry and sky.');return res
if __name__=='__main__':
 src,dest,receipt,out=sys.argv[1:5];result=check(src,dest,json.loads(Path(receipt).read_text()));Path(out).write_text(json.dumps(result,indent=1));print(result)
