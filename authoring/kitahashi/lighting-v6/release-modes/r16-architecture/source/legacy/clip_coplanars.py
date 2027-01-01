"""Physical coplanar Boolean subtraction: retained native triangles have priority.
All positions reconstructed on the affected source plane and UV via original triangle
barycentric affine coordinates. This is NOT depth bias or visual hiding.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'deps'))
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import constrained_delaunay_triangles, set_precision
import numpy as np,collections,math
def clip_mesh(verts,normals,uvs,tangents,P,F,masks):
 order=sorted(verts);p=np.concatenate([np.asarray(verts[m],np.float32).reshape(-1,3,3) for m in order]);n=len(p)
 mids=np.concatenate([np.full(len(verts[m])//3,m) for m in order]);ng=np.concatenate([np.asarray(normals[m]).reshape(-1,3,3) for m in order]);ug=np.concatenate([np.asarray(uvs[m]).reshape(-1,3,2) for m in order]);tg=np.concatenate([np.asarray(tangents[m]).reshape(-1,3,4) for m in order])
 lo=P.min(1);hi=P.max(1);idx=np.where((F>=0)&(hi[:,0]>=-10.91)&(lo[:,0]<=10.04)&(hi[:,1]>=.06)&(lo[:,1]<=6.5)&(hi[:,2]>=-48.95)&(lo[:,2]<=-31.42))[0];idx=np.array([x for x in idx if x not in masks],int)
 A=np.concatenate([p,P[idx]]).astype(float);cross=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);L=np.linalg.norm(cross,axis=1);norm=cross/np.maximum(L[:,None],1e-10);major=np.argmax(abs(norm),axis=1);norm*=np.sign(norm[np.arange(len(A)),major])[:,None];dist=np.sum(norm*A[:,0],axis=1);aabbL=A.min(1);aabbH=A.max(1)
 groups=collections.defaultdict(list)
 for j in range(len(A)):
  if L[j]>1e-9:groups[tuple(np.around(norm[j],4))+(float(np.around(dist[j],3)),)].append(j)
 cand=collections.defaultdict(list)
 for _,g in groups.items():
  if len(g)<2 or not any(i<n for i in g):continue
  ax=major[g[0]];ij=[i for i in range(3) if i!=ax];g=np.array(g);lo2=aabbL[g][:,ij];hi2=aabbH[g][:,ij];perm=np.argsort(lo2[:,0]);g=g[perm];lo2=lo2[perm];hi2=hi2[perm]
  for k,i in enumerate(g):
   end=np.searchsorted(lo2[:,0],hi2[k,0]-1e-7)
   if end<=k+1:continue
   js=np.where((hi2[k,1]>lo2[k+1:end,1]+1e-7)&(hi2[k+1:end,1]>lo2[k,1]+1e-7))[0]+k+1
   for j in g[js]:
    if i>=n and j>=n:continue
    if max(abs((A[j]-A[i,0])@norm[i]))>5e-5 or max(abs((A[i]-A[j,0])@norm[j]))>5e-5:continue
    if i<n and j<n:cand[max(i,j)].append(min(i,j))
    elif i<n:cand[i].append(j)
    else:cand[j].append(i)
 stats={'before':n,'clipped':0,'nativeOverlapArea':0.0,'newContactOverlapArea':0.0,'sliversSkipped':0,'fullyRemoved':0}
 V=collections.defaultdict(list);N=collections.defaultdict(list);U=collections.defaultdict(list);T=collections.defaultdict(list)
 for i in range(n):
  m=int(mids[i]);ax=int(major[i]);ij=[j for j in range(3) if j!=ax]
  poly=Polygon(A[i][:,ij]);subtract=[];types=[]
  for j in cand[i]:
   other=Polygon(A[j][:,ij])
   if not other.is_valid:continue
   a=poly.intersection(other).area
   if a>1e-8:
    subtract.append(other);types.append(j>=n)
    stats['nativeOverlapArea' if j>=n else 'newContactOverlapArea']+=a/max(.3,abs(norm[i,ax]))
  if not subtract:
   V[m].extend(p[i]);N[m].extend(ng[i]);U[m].extend(ug[i]);T[m].extend(tg[i]);continue
  stats['clipped']+=1
  result=poly.difference(unary_union(subtract))
  if result.is_empty or result.area<1e-9:stats['fullyRemoved']+=1;continue
  for shp in result.geoms if hasattr(result,'geoms') else [result]:
   if shp.geom_type!='Polygon' or shp.area<1e-9:continue
   for tp in constrained_delaunay_triangles(shp).geoms:
    xx=np.array(tp.exterior.coords)[:3]
    a=A[i][0,ij];b=A[i][1,ij]-a;c=A[i][2,ij]-a
    w=np.linalg.solve(np.column_stack([b,c]),(xx-a).T).T
    pp=(A[i][0]+w[:,0,None]*(A[i][1]-A[i][0])+w[:,1,None]*(A[i][2]-A[i][0])).astype(np.float32)
    uu=(ug[i,0]+w[:,0,None]*(ug[i,1]-ug[i,0])+w[:,1,None]*(ug[i,2]-ug[i,0])).astype(np.float32)
    cr=np.cross(pp[1]-pp[0],pp[2]-pp[0]);uvarea=abs(np.linalg.det(np.array([uu[1]-uu[0],uu[2]-uu[0]],float)))
    if np.linalg.norm(cr)<1e-8 or uvarea<1e-10:stats['sliversSkipped']+=1;continue
    if np.dot(cr,ng[i,0])<0:pp=pp[[0,2,1]];uu=uu[[0,2,1]]
    V[m].extend(pp);N[m].extend(ng[i]);U[m].extend(uu);T[m].extend(tg[i])
 stats['after']=sum(len(v)//3 for v in V.values());return V,N,U,T,stats
