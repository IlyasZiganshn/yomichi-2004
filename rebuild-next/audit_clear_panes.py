#!/usr/bin/env python3
"""Audit exact alpha-5 source pane faces and their local draw ordering.
Classification is from the physical capture receipt, not a guess from alpha.
Every component must be a consistently wound closed box with 12 triangles."""
import argparse,collections,gzip,hashlib,json,struct
from pathlib import Path
import numpy as np
H=lambda b:hashlib.sha256(b).hexdigest()
CLASSES={'aki-hinata':'MAT_CLS_Glass','aki-arakawa':'MAT_HSA_Glass','aki-kikuya':'MAT_DN_Glass','aki-hoshino':'MAT_KK_Glass','aki-komatsu':'MAT_PF_Glass','arch-takeout':'lambert3'}
def audit(site,capture):
 p=json.loads((site/'imports/placements.json').read_bytes());cap=json.loads(capture.read_bytes())
 assert cap['inputDigest']=='785487d722428663cb60051b2de19ad08fd2421bf003866cec41b01bf7b7bf30'
 assert dict(cap['closedClearSourceInterfaces'])==CLASSES
 out={}
 for id,label in CLASSES.items():
  m=next(q for q in p['models']if q['id']==id);f=site/'imports'/m['url'].split('?')[0];raw=gzip.decompress(f.read_bytes())
  assert H(raw)==m['sourceSha256'];n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);buf=raw[28+n:]
  ri=[(i,j,v)for i,mesh in enumerate(d['meshes'])for j,v in enumerate(mesh['primitives'])if d['materials'][v['material']]['name']==label];assert len(ri)==1
  mesh,prim,v=ri[0];mat=d['materials'][v['material']];base=mat['pbrMetallicRoughness'];assert mat['alphaMode']=='BLEND'and mat['doubleSided']and base['metallicFactor']==0 and not base.get('baseColorTexture') and not mat.get('normalTexture')
  def read(idx,dim):
   a=d['accessors'][idx];bv=d['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]);offset=bv.get('byteOffset',0)+a.get('byteOffset',0);stride=bv.get('byteStride',dim*dt.itemsize)
   return np.ndarray((a['count'],dim),dtype=dt,buffer=buf,offset=offset,strides=(stride,dt.itemsize)).copy()
  pos=read(v['attributes']['POSITION'],3);idx=read(v['indices'],1).reshape(-1,3);tris=pos[idx].astype(float);assert len(tris)%12==0
  verts,inv=np.unique(np.round(tris.reshape(-1,3),6),axis=0,return_inverse=True);vid=inv.reshape(-1,3)
  byvert=collections.defaultdict(list)
  for t,a in enumerate(vid):
   for k in a:byvert[k].append(t)
  unseen=set(range(len(tris)));groups=[]
  while unseen:
   todo=[min(unseen)];g=set()
   while todo:
    t=todo.pop()
    if t in g:continue
    g.add(t);todo.extend(k for a in vid[t]for k in byvert[a]if k not in g)
   unseen-=g;g=sorted(g);edges=collections.Counter();oriented=collections.Counter()
   for t in g:
    for a,b in zip(vid[t],np.roll(vid[t],-1)):edges[tuple(sorted((a,b)))]+=1;oriented[(a,b)]+=1
   vs=set(vid[g].ravel());vol=float(np.einsum('ij,ij->i',tris[g,0],np.cross(tris[g,1],tris[g,2])).sum()/6)
   assert len(g)==12 and len(vs)==8 and len(edges)==18 and all(k==2 for k in edges.values()) and all(oriented[(a,b)]==oriented[(b,a)]==1 for a,b in edges) and abs(vol)>1e-9,(id,len(g),len(vs),len(edges),vol)
   groups.append({'tris':g,'signedVolume':vol})
  areas=np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)
  assert min(areas)>1e-10
  out[id]={'label':label,'sha256':m['sourceSha256'],'meshIndex':mesh,'primitiveIndex':prim,'indexCount':int(idx.size),'triangleCenters':tris.mean(axis=1).tolist(),'paneCount':len(groups),'components':groups,'mode':5,'ior':1.5,'absorption':.002}
 return {'schema':'yomichi/closed-pane-draw-audit/1','inputDigest':cap['inputDigest'],'captureInputSHA256':H(capture.read_bytes()),'models':out}
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('site',type=Path);q.add_argument('capture',type=Path);q.add_argument('out',type=Path);a=q.parse_args()
 d=audit(a.site,a.capture);a.out.write_text(json.dumps(d,separators=(',',':'))+'\n')
 print({k:(v['paneCount'],v['indexCount']//3)for k,v in d['models'].items()})
