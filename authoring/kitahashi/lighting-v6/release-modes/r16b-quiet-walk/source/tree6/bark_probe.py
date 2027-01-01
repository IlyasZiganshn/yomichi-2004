from pathlib import Path
import sys
sys.path.insert(0,str(Path('architect-10').resolve()))
from tri_cross import *
import numpy as np, json,collections
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull
specs={
'arch-house1':(-2.52,2.52,-6.10,-.47,4.70,5.48,'gablez',.26,-.07,-6.37),
'arch-house2':(-2.48,2.48,-7.23,-.78,5.02,6.35,'hip',.25,None,None),
'arch-house3':(-4.21,4.21,-9.02,-.75,5.05,5.05,'flat',.22,None,None),
'arch-inn':(-3.27,3.27,-4.74,-.63,2.58,3.77,'gablex',.31,-.065,-5.08),
'arch-kyodojo':(-4.06,4.06,-7.96,-.58,4.06,5.79,'gablex',.37,-.065,-8.34),
'arch-apartments':(-5.58,5.58,-9.10,-1.05,4.91,5.65,'hip',.23,None,None),
'arch-kyorest':(-3.83,3.83,-7.33,-.76,4.64,5.91,'gablex',.28,-.075,-7.66),
'arch-heiwa':(-2.45,2.45,-3.75,-.62,2.46,2.77,'gablex',.26,-.07,-4.09),
'arch-kyomanga':(-3,3,-7.15,-.65,6.10,6.10,'flat',.18,None,None),
'arch-flowers':(-2.79,2.79,-6.32,-.76,6.04,6.04,'flat',.20,None,None)}

def planes(id,expanded=0):
 # occupied body enclosed by authored wall planes and actual roof mean surface; no broad AABB under sloped roof.
 a,b,c,d,h,H,ty,ex,front,back=specs[id];a-=expanded;b+=expanded;c-=expanded;d+=expanded
 p=[[-1,0,0,-a],[1,0,0,b],[0,0,-1,-c],[0,0,1,d],[0,-1,0,-.08]] # n dot v <= d
 if ty=='flat':p.append([0,1,0,h+.01]);return np.array(p)
 if ty=='gablex':l=back if back is not None else c-ex;r=front if front is not None else d+ex;mid=(l+r)/2;s=(H-h)/(mid-l);p.extend([[0,1,-s,h-s*l],[0,1,s,h+s*r]])
 if ty=='gablez':l=a-ex;r=b+ex;mid=(l+r)/2;s=(H-h)/(mid-l);p.extend([[-s,1,0,h-s*l],[s,1,0,h+s*r]])
 if ty=='hip':x0,x1=a-ex,b+ex;z0,z1=c-ex,d+ex;xc=(x0+x1)/2;zc=(z0+z1)/2;dx=(x1-x0)*.22;A=(x0,h,z0);B=(x1,h,z0);C=(x1,h,z1);D=(x0,h,z1);E=(xc-dx,H,zc);F=(xc+dx,H,zc)
 if ty=='hip':
  for v in [[A,B,F],[B,C,F],[C,D,E],[D,A,E]]:
   k=np.cross(np.array(v[1])-v[0],np.array(v[2])-v[0]);k/=np.linalg.norm(k)
   if k[1]<0:k=-k
   p.append([*k,k@v[0]])
 return np.array(p,float)

def tree_bark(i,override=None):
 o=instances[i] if override is None else override;d,b=read(o['model']);P=[];M=[];ids=[]
 for l,p in walk(d):
  mat=d['materials'][p['material']];name=mat.get('name','');
  if mat.get('alphaMode','OPAQUE')!='OPAQUE' or ('Bark' not in name and 'Trunk' not in name):continue
  pos=transform(accessor(d,b,p['attributes']['POSITION']),imatrix(o)@l);ix=accessor(d,b,p['indices']).reshape(-1,3) if 'indices' in p else np.arange(len(pos)).reshape(-1,3);P.append(pos[ix]);ids.extend(range(len(ix)))
 return np.concatenate(P),np.array(ids)

def clip_poly(P,pl):
 P=list(P)
 for n in pl:
  Q=[];v=n[:3];d=n[3]
  for a,b in zip(P,P[1:]+P[:1]):
   x=d-a@v;y=d-b@v
   if x>=0:Q.append(a)
   if (x<0)!=(y<0):Q.append(a+(b-a)*x/(x-y))
  if len(Q)<3:return np.empty((0,3))
  P=Q
 return np.array(P)

def area(P):
 if len(P)<3:return 0.
 return np.linalg.norm(np.cross(P[1:-1]-P[0],P[2:]-P[0]),axis=1).sum()*.5

def occupied(b,T,details=False):
 o=instances[b];P=transform(T.reshape(-1,3),np.linalg.inv(imatrix(o))).reshape(-1,3,3);pl=planes(o['model']);ds=(P@pl[:,:3].T-pl[:,3]);cand=np.where((ds.min(1)<=-1e-6).all(1))[0];ret=[]
 for k in cand:
  q=clip_poly(P[k],pl);ar=area(q)
  if ar>1e-8:
   wp=transform(q,imatrix(o));depth=-(q@pl[:,:3].T-pl[:,3]).max(1);ret.append((int(k),float(area(wp)),float(depth.max()),float(wp[:,1].min()),float(wp[:,1].max()),wp.mean(0).tolist()))
 total=sum(r[1] for r in ret);ret.sort(key=lambda a:a[2],reverse=True)
 return {'triangles':len(ret),'surfaceArea':total,'maxDepthBuildingLocal':ret[0][2] if ret else 0,'yRange':[min(x[3] for x in ret),max(x[4] for x in ret)] if ret else None,'witness':ret[:8]} if details else total

if __name__=='__main__':
 R=json.load(open('architect-10/cross/nature.json'));trees={};out=[]
 for r in R:
  bark=sum(x[2] for x in r['materialCounts'] if 'Bark' in x[1] or 'Trunk' in x[1]);
  if not bark:continue
  b,t=r['a'],r['b'];T=trees.setdefault(t,tree_bark(t)[0]);res=occupied(b,T,True);root=transform(np.array(instances[t]['position'])[None],np.linalg.inv(imatrix(instances[b])))[0];print('TREE',t,'BUILD',b,'bark crossings',bark,'root local',np.round(root,3),'occupancy',res,flush=True);out.append({'tree':t,'building':b,'rootLocal':root.tolist(),'barkStrictCrossingPairs':bark,'occupancy':res})
 Path('aki-bark-r17/baseline.json').write_text(json.dumps(out,indent=2))
