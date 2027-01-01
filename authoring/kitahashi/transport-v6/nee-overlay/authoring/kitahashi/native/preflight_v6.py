"""Actual authored preflight: exact model/instance triangles and estimated
native material memory from source texture dimensions, before full packing."""
from pathlib import Path
import argparse,json,gzip,struct,io,hashlib,collections,shutil
import numpy as np
from PIL import Image
from pack_mixed import oldD
from geometry_lock import optical_lock,data
from lighting_profile import source_receipt
def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();D=a.authored.resolve()
 doc=json.loads((D/'imports/placements.json').read_text());assert 'surfaceGI'not in doc and 'contactAtlas'not in doc and not (D/'imports/surface-gi.bin.gz').exists() and not(D/'imports/contact-atlas.bin.gz').exists(),'Stale shading field in authoring'
 assert all('adaptedSourceSha256'not in m for m in doc['models']),'raw authored source required'
 lock=optical_lock(D);assert 'measuredRoad'in lock['components'] and source_receipt(D),'explicit measured road + correct sky profile mandatory'
 raw=gzip.decompress((D/'scene.bin.gz').read_bytes());A=np.frombuffer(raw,dtype=oldD).reshape(-1,3);v=A['flag'][:,0]!=-1;legacy=int(v.sum());pairs=np.unique(np.c_[A['flag'][v,0],A['tile'][v,0]],axis=0);tiles=set(A['tile'][v,0].tolist())
 mats=len(pairs);maps=0;texBytes=0;del A,raw,v
 def add(im):
  nonlocal maps,texBytes
  W,H=im.size;ratio=min(1,256/max(W,H));W=max(1,round(W*ratio));H=max(1,round(H*ratio));maps+=1;texBytes+=8+4*W*H
 for t in tiles:
  for c in ['c','n']:add(Image.open(D/'maps'/f'{t}-{c}.webp'))
 counts=collections.Counter(q['model']for q in doc['instances']);expanded=0;by={}
 for m in doc['models']:
  b=data(D/'imports'/m['url']);n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);B=memoryview(b)[28+n:];mats+=len(j.get('materials',[]))+1;images=set()
  for mat in j.get('materials',[]):
   base=mat.get('pbrMetallicRoughness',{})
   for info in [base.get('baseColorTexture'),base.get('metallicRoughnessTexture'),mat.get('normalTexture'),mat.get('emissiveTexture')]:
    if not info:continue
    assert info.get('extensions',{}).get('KHR_texture_transform',{}).get('texCoord',info.get('texCoord',0)) in (0,1)
    t=j['textures'][info['index']];images.add(t.get('extensions',{}).get('EXT_texture_webp',{}).get('source',t.get('source')))
  for i in images:
   v=j['bufferViews'][j['images'][i]['bufferView']];off=v.get('byteOffset',0);add(Image.open(io.BytesIO(B[off:off+v['byteLength']])))
  def node(i):
   q=j['nodes'][i];n=sum(node(c)for c in q.get('children',[]))
   if 'mesh'in q:
    for x in j['meshes'][q['mesh']]['primitives']:
     k=j['accessors'][x.get('indices',x['attributes']['POSITION'])]['count'];mode=x.get('mode',4);assert mode in (4,5,6);n+=k//3 if mode==4 else k-2
   return n
  n=sum(node(i)for i in j['scenes'][j.get('scene',0)]['nodes'])*counts[m['id']];expanded+=n;by[m['id']]=n
 n=legacy+expanded;materialBytes=16+mats*248+texBytes;road=16+5*1024*1024*4;estimate=n*(100+4+40+76+1+4)+materialBytes+road+160*1024*1024
 assert 0<n<=3500000 and mats<=20000 and maps<=4000 and estimate<=1536*1024*1024
 scratch=n*(48+76)+materialBytes+road+256*1024*1024
 avail=shutil.disk_usage(D).free;assert avail>=scratch*1.5,'Insufficient free disk for one native run'
 r={'canonicalGeometry':lock['canonicalGeometry'],'legacyFaces':legacy,'expandedImportedTriangles':expanded,'mixedFaces':n,'limit':3500000,'models':len(doc['models']),'instances':len(doc['instances']),'materials':mats,'textureMaps':maps,'materialWireBytes':materialBytes,'nativeUpperBoundMiB':estimate/1024**2,'scratchEstimateMiB':scratch/1024**2,'freeDiskMiB':avail/1024**2,'sourceProfile':lock['components']['lightingProfile'],'byModel':by}
 print(json.dumps(r,indent=1));a.out and a.out.write_text(json.dumps(r,indent=1))
if __name__=='__main__':main()
