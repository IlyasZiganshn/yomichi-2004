from pathlib import Path
import json,gzip,struct,numpy as np, math, sys
from scipy.spatial.transform import Rotation
from functools import lru_cache
root=Path('r16-final/imports')
p=json.loads((root/'placements.json').read_text());models={x['id']:x for x in p['models']};instances=p['instances']
IDs={'arch-house1','arch-house2','arch-house3','arch-apartments','arch-inn','arch-kyodojo','arch-kyomanga','arch-kyorest','arch-flowers','arch-heiwa','ky-shop'}
def matrix(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4).T
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m
def imatrix(n):
 s=n.get('scale',1);s=np.repeat(s,3) if isinstance(s,(int,float)) else np.array(s);r=Rotation.from_quat(n['quaternion']).as_matrix() if 'quaternion' in n else Rotation.from_euler('y',n.get('yaw',0)).as_matrix();m=np.eye(4);m[:3,:3]=r@np.diag(s);m[:3,3]=n['position'];return m
def transform(a,m):return a@m[:3,:3].T+m[:3,3]
def corners(mi,ma):return np.array([[a,b,c]for a in (mi[0],ma[0])for b in (mi[1],ma[1])for c in (mi[2],ma[2])])
def read(mid):
 b=gzip.decompress((root/models[mid]['url'].split('?')[0]).read_bytes());n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n]);return d,b[28+n:]
def walk(d):
 def rec(idx,s):
  x=d['nodes'][idx];m=s@matrix(x)
  if 'mesh' in x:
   yield from ((m,q)for q in d['meshes'][x['mesh']]['primitives'])
  for c in x.get('children',[]):yield from rec(c,m)
 for n in d['scenes'][d.get('scene',0)]['nodes']:yield from rec(n,np.eye(4))
@lru_cache(None)
def bounds(mid):
 d,b=read(mid);c=[]
 for m,p in walk(d):
  a=d['accessors'][p['attributes']['POSITION']]
  c.append(transform(corners(a['min'],a['max']),m))
 c=np.concatenate(c);return c.min(0),c.max(0)
def convex(poly):
 pts=np.unique(poly[:,[0,2]],axis=0)
 from scipy.spatial import ConvexHull
 return pts[ConvexHull(pts).vertices]
def footprint(i):
 m=imatrix(i);a,b=bounds(i['model']);c=transform(corners(a,b),m);return convex(c),c.min(0),c.max(0)
def intersect(a,b):
 def cross(a,b):return a[0]*b[1]-a[1]*b[0]
 l=list(a)
 for i in range(len(b)):
  p=b[i];v=b[(i+1)%len(b)]-p
  if not l:return 0
  r=[];x=l[-1];dx=cross(v,x-p)
  for y in l:
   dy=cross(v,y-p)
   if (dx>=0)!=(dy>=0):r.append(x+(y-x)*dx/(dx-dy))
   if dy>=0:r.append(y)
   x,dx=y,dy
  l=r
 if not l:return 0
 r=np.array(l);return abs(np.sum(r[:,0]*np.roll(r[:,1],-1)-r[:,1]*np.roll(r[:,0],-1)))/2
def lbl(i):return i.get('label',i.get('landmark',''))
if __name__=='__main__':
 B=[]
 for i in instances:
  try:B.append(footprint(i))
  except Exception as e: print('bound failure',i['model'],repr(e),file=sys.stderr);B.append(None)
 out=[]
 for j,i in enumerate(instances):
  if i['model'] not in IDs or B[j] is None:continue
  a,lo,hi=B[j]
  for k,o in enumerate(instances):
   if k==j or B[k] is None or (o['model'] in IDs and k<j):continue
   b,ll,hh=B[k];over=np.minimum(hi,hh)-np.maximum(lo,ll)
   if np.any(over<=.004):continue
   area=intersect(a,b)
   if area<.004:continue
   out.append({'a':j,'b':k,'idA':i['model'],'idB':o['model'],'labelA':lbl(i),'labelB':lbl(o),'area':float(area),'height':float(over[1]),'lo':np.maximum(lo,ll).tolist(),'hi':np.minimum(hi,hh).tolist()})
 out.sort(key=lambda x:x['area'],reverse=True)
 Path('architect-10/cross/obb.json').write_text(json.dumps(out,indent=2))
 for x in out:print(f"{x['a']:3} {x['b']:3} {x['area']:7.3f} x {x['height']:.2f} {x['idA']} {x['idB']} | {x['labelA']} / {x['labelB']}")
