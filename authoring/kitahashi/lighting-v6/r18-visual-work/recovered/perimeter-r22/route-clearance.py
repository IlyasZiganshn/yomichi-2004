"""Minimum exact planimetric distance from modeled parcel line segments/posts
to actual JUNCTION8 road triangles. Not yet runtime collision."""
import numpy as np,json,struct,collections
from pathlib import Path
def glb(path):
 raw=Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=raw[28+n:]
 def acc(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(buf,dtype='<f4'if a['componentType']==5126 else '<u4',count=a['count']*({'VEC3':3,'SCALAR':1}[a['type']]),offset=v['byteOffset']).reshape(-1,3)
 return np.concatenate([acc(q['attributes']['POSITION'])[acc(q['indices'])]for q in g['meshes'][0]['primitives']]).astype(float)
T=glb('south-r20/junction8-street-links.glb')[:,:,[0,2]];lo=T.min(1);hi=T.max(1)
r=json.load(open('perimeter-r22/receipt.json'));C=[(np.array(q['a']),np.array(q['b']),.093,q['segmentIndex'],'panel bay')for q in r['proposedColliders']];C.extend((np.array(q),np.array(q),.093,None,'actual post')for q in r['postPositions'])
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def pseg(p,a,b):
 d=b-a;den=np.sum(d*d,axis=-1);t=np.clip(np.sum((p-a)*d,axis=-1)/np.maximum(1e-15,den),0,1);return np.linalg.norm(p-a-t[...,None]*d,axis=-1)
def inside(p,t):
 U=np.roll(t,-1,axis=1)-t;q=p-t;c=cross(U,q);return (c>=-1e-9).all(1)|(c<=1e-9).all(1)
def distance(a,b,t):
 d0=pseg(t,a,b).min(1);d1=np.min(np.stack([pseg(a,t[:,k],t[:,(k+1)%3])for k in range(3)]),axis=0);d2=np.min(np.stack([pseg(b,t[:,k],t[:,(k+1)%3])for k in range(3)]),axis=0)
 U=b-a;V=np.roll(t,-1,axis=1)-t;D=cross(np.broadcast_to(U,V.shape),V);Q=t-a;tt=cross(Q,V)/np.where(abs(D)>1e-10,D,1);ss=cross(Q,np.broadcast_to(U,V.shape))/np.where(abs(D)>1e-10,D,1);intersects=((abs(D)>1e-10)&(tt>=0)&(tt<=1)&(ss>=0)&(ss<=1)).any(1);touch=intersects|inside(a,t)|inside(b,t)
 dist=np.minimum(np.minimum(d0,d1),d2);dist[touch]=0;return dist
out=[]
for a,b,rad,seg,kind in C:
 l=np.minimum(a,b);h=np.maximum(a,b);# if no candidate within 1m, guaranteed >1m prior to thickness.
 k=np.where(((lo<=h+1)&(hi>=l-1)).all(1))[0]
 if not len(k):out.append({'a':a.tolist(),'b':b.tolist(),'segment':seg,'kind':kind,'distanceLowerBoundM':1-rad});continue
 d=distance(a,b,T[k]);m=float(d.min()-rad)
 out.append({'a':a.tolist(),'b':b.tolist(),'segment':seg,'kind':kind,'distanceLowerBoundM':m,'roadTriangle':int(k[d.argmin()])})
bad=[q for q in out if q['distanceLowerBoundM']<.21];print('panels/posts',len(out),'min actual road edge distance',min(q['distanceLowerBoundM']for q in out),'failures',bad)
Path('perimeter-r22/route-clearance.json').write_text(json.dumps({'thresholdM':.21,'wholeMeshRoadClearance':out,'failures':bad,'scope':'capsule-like footprint thickness conservative .093m; exact segment/triangle projection against actual new road geometry, not old road plan. All occupied source old active lane planning clearance separately documented.'},indent=2))
assert not bad
