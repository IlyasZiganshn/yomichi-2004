from mesh_doc import *
from scipy.spatial import ConvexHull
R=Path('../v6-r2-geometry/imports');pl=json.load(open(R/'placements.json'));mods={x['id']:x['url'] for x in pl['models']}
def hull(x):
 x=np.unique(np.round(x,9),axis=0);return x[ConvexHull(x).vertices]
def footprint(mid,instance,low=None,material=None):
 j,b=read(R/mods[mid]);tt=[]
 for n,me,pi,q,P,I,T,M in prims(j,b):
  if material is not None and q.get('material')!=material:continue
  if low is not None:T=T[abs(T[:,:,1]-low).max(1)<.00001]
  tt.append(T.reshape(-1,3))
 T=np.concatenate(tt);M=inst(instance);T=T@M[:3,:3].T+M[:3,3];return hull(T[:,[0,2]])
def sat(a,b):
 for p in (a,b):
  e=np.roll(p,-1,axis=0)-p;n=np.c_[-e[:,1],e[:,0]];n/=np.linalg.norm(n,axis=1)[:,None]
  A=a@n.T;B=b@n.T
  if np.any(A.max(0)<B.min(0)-1e-9) or np.any(B.max(0)<A.min(0)-1e-9):return False
 return True
def poly_dist(a,b):
 if sat(a,b):return 0.
 def side(x,y):
  s=y;e=np.roll(y,-1,axis=0)-s;d=x[:,None,:]-s[None,:,:];t=np.clip(np.sum(d*e[None,:,:],axis=2)/np.sum(e*e,axis=1),0,1)
  return np.min(np.linalg.norm(d-t[:,:,None]*e[None,:,:],axis=2))
 return min(side(a,b),side(b,a))
def point_in_tris(p,T):
 a=T[:,0];B=T[:,1]-a;C=T[:,2]-a;d=B[:,0]*C[:,1]-B[:,1]*C[:,0]
 V=p[:,None,:]-a[None,:,:];u=(V[:,:,0]*C[:,1]-V[:,:,1]*C[:,0])/d;v=(B[:,0]*V[:,:,1]-B[:,1]*V[:,:,0])/d
 return np.any((u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6),axis=1)
if __name__=='__main__':
 pole=pl['instances'][520];plan=pl['instances'][266];base=footprint('nature-planter',plan,low=0,material=1);visual=footprint('nature-planter',plan);solid=footprint('nature-planter',plan,material=1);collar=footprint('municipal-pole',pole,low=0,material=0);j,b=read(R/mods['district-road']);road=np.concatenate([T for n,me,pi,q,P,I,T,M in prims(j,b) if q.get('material')==3]);sel=(abs(road[:,:,1]-.085).max(1)<.00001)&(road[:,:,0].max(1)>36)&(road[:,:,0].min(1)<39)&(road[:,:,2].max(1)>26.2)&(road[:,:,2].min(1)<27);road=road[sel][:,:,[0,2]]
 print('before contact',poly_dist(visual,collar),'collar box',collar.min(0),collar.max(0),'planter support',base.min(0),base.max(0),'solid',solid.min(0),solid.max(0))
 candidates=[]
 # Earliest feasible grid candidate in exact original orientation/scale.
 for dx in np.arange(-.9,.01,.005):
  for dz in np.arange(-.24,.11,.005):
   D=np.array([dx,dz]);v=visual+D;bb=base+D;ss=solid+D
   # keep all actual base points on the same flat sidewalk concrete; foliage
   # is clear of the curb and measured collar, not just the small bottom.
   if v[:,1].min()<26.323+.01 or v[:,1].max()>26.77-.01:continue
   gap=poly_dist(v,collar)
   if gap<.025:continue
   pts=np.vstack([bb,(bb+np.roll(bb,-1,axis=0))*.5,bb.mean(0)[None,:]])
   if not point_in_tris(pts,road).all():continue
   candidates.append((np.linalg.norm(D),dx,dz,gap,ss.min(0),ss.max(0),v.min(0),v.max(0)))
 best=min(candidates,key=lambda x:x[0]);print('best',best,'candidate count',len(candidates))
 print('position',np.array(plan['position'])+[best[1],0,best[2]])
 print('solid bbox',best[4],best[5])
