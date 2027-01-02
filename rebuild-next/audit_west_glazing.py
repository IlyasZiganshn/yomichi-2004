#!/usr/bin/env python3
"""Exact actual WARP source single-sheet topology; no arbitrary BLEND tagging."""
import argparse,collections,gzip,hashlib,json,math,struct
from pathlib import Path
import numpy as np
SOURCE='4cb5f4751f746230a79376eeab75b27d7c8cebc7275f5ad6f2212d71ffaea038'
LABEL='neutral clear open window sheet'
def audit(path):
 raw=gzip.decompress(path.read_bytes());assert hashlib.sha256(raw).hexdigest()==SOURCE
 n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:]
 i=next(i for i,m in enumerate(d['materials'])if m['name']==LABEL);m=d['materials'][i];base=m['pbrMetallicRoughness']
 assert m['alphaMode']=='BLEND'and m['doubleSided']and base['metallicFactor']==0 and base['baseColorFactor'][3]==.12 and not base.get('baseColorTexture') and not m.get('normalTexture')
 p=next(p for p in d['meshes'][0]['primitives']if p['material']==i);a=d['accessors'][p['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']]
 assert 'indices'not in p and a['componentType']==5126 and a['count']==44*6
 t=np.frombuffer(b,'<f4',count=a['count']*3,offset=v['byteOffset']).astype(float).reshape(-1,2,3,3)
 centers=[];keys=set();areas=[]
 for pair in t:
  pts=pair.reshape(-1,3);u=np.unique(pts,axis=0);e=collections.Counter(tuple(sorted((tuple(tr[k]),tuple(tr[(k+1)%3]))))for tr in pair for k in range(3))
  assert len(u)==4 and collections.Counter(e.values())=={1:4,2:1}
  n1=np.cross(pair[0,1]-pair[0,0],pair[0,2]-pair[0,0]);n2=np.cross(pair[1,1]-pair[1,0],pair[1,2]-pair[1,0])
  assert min(np.linalg.norm(n1),np.linalg.norm(n2))>.01 and np.dot(n1,n2)>0
  normal=n1/np.linalg.norm(n1);assert abs((u-u[0])@normal).max()<1e-6
  key=tuple(map(tuple,u));assert key not in keys;keys.add(key);areas.append(float((np.linalg.norm(n1)+np.linalg.norm(n2))*.5));centers.append(u.mean(0).tolist())
 # Thin parallel dielectric: normal incidence T=(1-F)^2*a/(1-F²*a²).
 # The original opacity .12 is interpreted only here after proving topology.
 F=((1.5-1)/(1.5+1))**2;lo,hi=0.,1.;target=.88
 for _ in range(80):
  a=(lo+hi)/2;v=(1-F)**2*a/(1-F*F*a*a)
  if v<target:lo=a
  else:hi=a
 tau=-math.log(.5*(lo+hi))
 return {'schema':'yomichi/west-open-window-optics/1','sourceGLBSHA256':SOURCE,'materialName':LABEL,'singleSheets':44,'triangles':88,'areaM2':sum(areas),'centers':centers,'sourceAlpha':.12,'ior':1.5,'normalOpticalDepth':tau,'scope':'44 verified independent planar two-triangle open sheets; effective thin straight transmission plus Fresnel, not volumetric refraction.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('glb',type=Path);p.add_argument('out',type=Path);q=p.parse_args();j=audit(q.glb);q.out.write_text(json.dumps(j,indent=2)+'\n');print({k:v for k,v in j.items()if k!='centers'})
