"""Ordinary navigation planner from exact world.json. No game state writes.
Actual closest player-radius (.21m) collision tests in main.js, crossing idle.
Grid A*, path segment check .05m. Waypoints are targets for trusted controls only."""
import math,heapq,itertools,re,json,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree
def crossing_static_collision(path):
 """Exact permanent idle crossing blockers from actual runtime crossing.js.
 `blocksMove` swept flank fence tolerance .04+r and cabinet .235/.23+r;
 these rectangles are equivalent for an ingress path, conservative for a
 player already within the boundary (ordinary runtime permits moving away).
 Dynamic train closure remains actual browser clock, never pre-advanced.
 """
 p=Path(path);s=p.read_text();assert 'Math.abs(b.z-cz)<.23+r' in s and 'Math.abs(b.x-cx)<.235+r' in s and 'Math.abs(a.z+t*dz-z)<.04+r' in s,('crossing collision source changed',str(p))
 def arr(key):
  m=re.search(r'\b'+key+r':(\[\[.*?\]\])\s*,',s,re.S);assert m,key;return json.loads(m.group(1))
 rows=[];fences=arr('fences');pivots=arr('gatePivots')
 for z,l,r in fences:rows.append([(l+r)/2,z,r-l,.08,1.,0.,'crossing.js actual permanent flank fence'])
 for x,y,z in pivots:
  for sign in (-1,1):rows.append([abs(x)*sign,z,.47,.46,1.,0.,'crossing.js actual permanent cabinet envelope'])
 return rows,{'crossingSourceSHA256':hashlib.sha256(p.read_bytes()).hexdigest(),'fenceRectangles':fences,'gatePivots':pivots,'staticCollisionRows':rows,'dynamicRailStateLiveOnly':True}
class Navigator:
 def __init__(self,w,margin=.26,step=.15,crossing_path=None):
  self.crossingReceipt=None;self.w=w
  if crossing_path:
   blockers,self.crossingReceipt=crossing_static_collision(crossing_path);self.w={**w,'solids':w['solids']+blockers}
  self._rects=np.array([[a,b,W/2,D/2]for a,b,W,D,H,Y,*_ in self.w['solids']if Y<1.6 and H>.24],dtype=float)
  self.margin=float(margin);self.step=float(step);b=w['district']['bounds'];self.x=np.arange(math.floor(b[0]-1),math.ceil(b[2]+1)+step,step);self.z=np.arange(math.floor(b[1]-1),math.ceil(b[3]+1)+step,step);X,Z=np.meshgrid(self.x,self.z,indexing='ij');ok=self.free(X,Z);self.labels,n=label(ok);self.ok=ok;self.coords=np.column_stack(np.nonzero(ok));pos=np.c_[self.x[self.coords[:,0]],self.z[self.coords[:,1]]];self.tree=cKDTree(pos);self.pos=pos
 def walk_area(self,X,Z):
  X,Z=np.asarray(X),np.asarray(Z);ok=(X>=-16)&(X<=16)&(Z>=-44)&(Z<=25.75)
  for (A,B),(C,D) in zip(self.w['walkLoop'],self.w['walkLoop'][1:]):
   dx=C-A;dz=D-B;t=np.clip(((X-A)*dx+(Z-B)*dz)/(dx*dx+dz*dz),0,1);ok|=(X-A-t*dx)**2+(Z-B-t*dz)**2<3.65**2
  for A,B,r in self.w['extraWalk']:ok|=(X-A)**2+(Z-B)**2<r*r
  return ok
 def free(self,X,Z,margin=None):
  m=self.margin if margin is None else margin;X,Z=np.asarray(X),np.asarray(Z);ok=self.walk_area(X,Z)
  for A,B,hw,hd in self._rects:ok&=~((abs(X-A)<hw+m)&(abs(Z-B)<hd+m))
  return ok
 def line(self,a,b,actual=False):
  # Exact swept segment versus each expanded open collision AABB. Earlier
  # 4cm point sampling could skip a tiny physical corner; the live collision
  # correctly stopped the player. No physics change: conservative AABB
  # analytic clipping plus fine allowed-area union samples.
  a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float);dv=b-a;m=.21 if actual else self.margin
  R=self._rects;lo=R[:,:2]-R[:,2:]-m;hi=R[:,:2]+R[:,2:]+m
  tlo=np.zeros(len(R));thi=np.ones(len(R));active=np.ones(len(R),dtype=bool)
  for k in range(2):
   if abs(dv[k])<1e-13:active&=(a[k]>lo[:,k]+1e-10)&(a[k]<hi[:,k]-1e-10)
   else:
    l=(lo[:,k]-a[k])/dv[k];h=(hi[:,k]-a[k])/dv[k];tlo=np.maximum(tlo,np.minimum(l,h));thi=np.minimum(thi,np.maximum(l,h))
  if np.any(active&(tlo<thi-1e-10)):return False
  d=float(np.linalg.norm(dv));N=max(2,math.ceil(d/.01)+1);X=np.linspace(a[0],b[0],N);Z=np.linspace(a[1],b[1],N);return bool(self.walk_area(X,Z).all())
 def snap(self,p,limit=.6,component=None):
  dist,idx=self.tree.query(p,k=min(64,len(self.pos)));ds=np.atleast_1d(dist);ii=np.atleast_1d(idx)
  for d,i in zip(ds,ii):
   if d>limit:break
   c=tuple(self.coords[i]);v=self.pos[i].tolist()
   if (component is None or self.labels[c]==component) and self.line(p,v,actual=True):return c,v,d
  raise RuntimeError('point blocked or unreachable '+str(p))
 def closest_reachable(self,p,start,max_dist=1.25):
  s,_,_=self.snap(start);cc=self.labels[s]
  ds,ii=self.tree.query(p,k=min(256,len(self.pos)))
  for d,i in zip(np.atleast_1d(ds),np.atleast_1d(ii)):
   if d>max_dist:break
   c=tuple(self.coords[i])
   if self.labels[c]==cc:return self.pos[i].tolist(),float(d)
  raise RuntimeError('no reachable eye near '+str(p))
 def route(self,start,end):
  if self.line(start,end):return [list(end)]
  S,s,_=self.snap(start);E,e,_=self.snap(end,component=self.labels[S]);assert self.labels[S]==self.labels[E]
  H=lambda q:math.hypot(q[0]-E[0],q[1]-E[1])
  nx,nz=self.ok.shape;cost={S:0.};back={};queue=[(H(S),0.,S)]
  while queue:
   _,g,u=heapq.heappop(queue)
   if g>cost[u]+1e-8:continue
   if u==E:break
   x,z=u
   for dx,dz in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
    X,Z=x+dx,z+dz
    if X<0 or X>=nx or Z<0 or Z>=nz or not self.ok[X,Z]:continue
    if dx and dz and (not self.ok[X,z] or not self.ok[x,Z]):continue
    v=(X,Z);G=g+(1.41421356237 if dx and dz else 1.)
    if G<cost.get(v,1e9):cost[v]=G;back[v]=u;heapq.heappush(queue,(G+H(v),G,v))
  else:raise RuntimeError('disconnected path '+str((start,end)))
  seq=[E]
  while seq[-1]!=S:seq.append(back[seq[-1]])
  path=[start]+[[float(self.x[x]),float(self.z[z])]for x,z in reversed(seq)]+[end];out=[];i=0
  # Greedy exact line-of-sight simplification. Limit leg length to avoid
  # compounding yaw drift through doors; if direct path not clear retain grid turns.
  while i+1<len(path):
   here=path[i];j=i+1
   for k in range(i+2,len(path)):
    if math.dist(here,path[k])>24 or not self.line(here,path[k],actual=(i==0 or k==len(path)-1)):break
    j=k
   out.append(path[j]);i=j
  assert all(self.line(a,b,actual=True)for a,b in zip([start]+out[:-1],out)),(start,end,out)
  return out
