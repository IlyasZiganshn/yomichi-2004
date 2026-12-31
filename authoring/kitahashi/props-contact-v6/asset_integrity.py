from pathlib import Path
import json,numpy as np,hashlib
from mesh_doc import read,acc,prims,cross
P=Path(__file__).resolve().parent;r=json.load(open(P/'contact-proof.json'));R=Path(r['baseRoot'])/'imports'
def metrics(path):
 j,b=read(path);n=faces=deg=uvzero=normalbad=0
 for _,me,pi,q,P,I,T,M in prims(j,b):
  n+=1;faces+=len(T);N,A=cross(T);deg+=int(np.sum(A<=1e-10));k=q['attributes'].get('TEXCOORD_0')
  if k is not None:
   x=acc(j,b,k);dt=x.dtype;x=x.astype('f8')
   if j['accessors'][k].get('normalized') and np.issubdtype(dt,np.integer):x=np.clip(x/np.iinfo(dt).max,-1,1)
   uv=x[I];v=uv[:,1]-uv[:,0];w=uv[:,2]-uv[:,0];a=np.abs(v[:,0]*w[:,1]-v[:,1]*w[:,0])*.5;uvzero+=int(np.sum((a<=1e-12)&(A>1e-10)))
  k=q['attributes'].get('NORMAL')
  if k is not None:
   x=acc(j,b,k);dt=x.dtype;x=x.astype('f8')
   if j['accessors'][k].get('normalized') and np.issubdtype(dt,np.integer):x=np.clip(x/np.iinfo(dt).max,-1,1)
   lenN=np.linalg.norm(x[I.reshape(-1)],axis=1);normalbad+=int(np.sum(abs(lenN-1)>.001))
 return j,b,{'primitives':n,'triangles':faces,'degenerate':deg,'zeroUV':uvzero,'normalCornersOutOfTolerance':normalbad}
res=[]
for a in r['assets']:
 src=R/a['sourceRel'];dst=P/'export'/a['outputRel'];jo,bo,o=metrics(src);jn,bn,n=metrics(dst)
 assert jo.get('materials')==jn.get('materials') and jo.get('images')==jn.get('images') and jo.get('textures')==jn.get('textures') and jo.get('samplers')==jn.get('samplers')
 assert bn[:len(bo)]==bo and o['primitives']==n['primitives'] and n['degenerate']<=o['degenerate'] and n['zeroUV']<=o['zeroUV'] and n['normalCornersOutOfTolerance']<=o['normalCornersOutOfTolerance'],(a['model'],o,n)
 res.append({'model':a['model'],'before':o,'after':n,'exactOriginalMaterialTextureAndBinaryPrefix':True});print(a['model'],o,n)
(P/'verification/asset-integrity.json').write_text(json.dumps({'status':'PASS','assets':res},indent=2)+'\n')
