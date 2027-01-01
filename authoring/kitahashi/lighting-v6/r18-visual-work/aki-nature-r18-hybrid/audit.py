from pathlib import Path
import sys,json,gzip,hashlib
import numpy as np
sys.path[:0]=['architect-10','aki-r16']
from components import GLB
import cross_owner as co
O=Path('aki-nature-r18-hybrid');co.root=Path('r16-b/imports')
p=json.load(open(co.root/'placements.json'));co.models={m['id']:m for m in p['models']};row=p['instances'][6]
g=GLB(O/'yamazakura-i6-hybrid.glb.gz');old=GLB(co.root/co.models[row['model']]['url'].split('?')[0])
mat=co.imatrix(row);pr=g.j['meshes'][0]['primitives'];geom=[]
for i in [0,2]:
 a=pr[i];b=old.j['meshes'][0]['primitives'][i];assert a==b
 for k in a['attributes']:assert np.array_equal(g.read(a['attributes'][k]),old.read(b['attributes'][k]))
 assert np.array_equal(g.read(a['indices']),old.read(b['indices']))
for i in [1,3,4]:
 q=pr[i];P=g.read(q['attributes']['POSITION']);N=g.read(q['attributes']['NORMAL']);UV=g.read(q['attributes']['TEXCOORD_0']);I=g.read(q['indices']).reshape(-1,3).astype(int);assert I.min()>=0 and I.max()<len(P)
 T=co.transform(P[I].reshape(-1,3),mat).reshape(-1,3,3);lo=T.min(1);hi=T.max(1);B=[]
 for k,r in enumerate(p['instances']):
  if not(r['model'].startswith('aki-') or r['model'].startswith('arch-')):continue
  # all buildings, not hard-coded subset. Source transformed bounding box.
  try:_,a,b=co.footprint(r)
  except Exception as e:raise RuntimeError((k,r,str(e)))
  a-=.025;b+=.025
  if np.any(hi.max(0)<a) or np.any(lo.min(0)>b):continue
  hit=(((hi>=a)&(lo<=b)).all(1)).sum();B.append((k,int(hit)))
 assert not any(x[1]for x in B),B
 # quantized duplicate triangles via stable sorted vertex IDs, not component-wise coordinate sorting
 _,inv=np.unique(np.rint(P*1e6).astype('int64'),axis=0,return_inverse=True);key=np.sort(inv[I],axis=1);duplicates=len(I)-len(np.unique(key,axis=0));assert duplicates==0
 A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)*.5;u=UV[I];uvA=np.abs((u[:,1,0]-u[:,0,0])*(u[:,2,1]-u[:,0,1])-(u[:,1,1]-u[:,0,1])*(u[:,2,0]-u[:,0,0]))*.5
 assert A.min()>1e-11 and uvA.min()>1e-9
 route=((((hi[:,0]>=-2.2)&(lo[:,0]<=2.2))&(lo[:,1]<2.5))).sum();assert route==0
 geom.append({'prim':i,'triangles':len(I),'minWorldArea':float(A.min()),'minUVArea':float(uvA.min()),'normalMaxError':float(np.abs(np.linalg.norm(N,axis=1)-1).max()),'duplicateTrianglesWithin1um':duplicates,'bounds':[lo.min(0).tolist(),hi.max(0).tolist()],'allBuildingEnvelopeCrossings':B,'newGeometryInRouteBelow2p5m':int(route)})
print(json.dumps(geom,indent=2));(O/'audit.json').write_text(json.dumps({'rawSHA256':hashlib.sha256(g.raw).hexdigest(),'preservedExactBarkCaps':True,'geometry':geom},indent=2))
