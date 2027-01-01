"""Neighboring triangles on a continuous coplanar sheet have one shared receiver
at a common metric position and hemisphere. Pool their independently computed
ray integrals there. Never blend across a corner, any disconnected edge or an
ordinary interior point. This is the same continuity condition used on a
shared UV chart. Retains each triangle's separately sampled field elsewhere.
"""
from collections import defaultdict
import numpy as np

def reconcile(T,ids,S,ii,jj,NF):
 tri=T[ids];ng=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ng/=np.maximum(np.linalg.norm(ng,axis=1,keepdims=True),1e-12);edge=defaultdict(list);lookup={(int(b),int(a)):i for i,(a,b) in enumerate(zip(ii,jj))};uv=[np.array([0,0]),np.array([S-1,0]),np.array([0,S-1])];parent={};
 def root(k):
  if k not in parent:parent[k]=k
  while parent[k]!=k:parent[k]=parent[parent[k]];k=parent[k]
  return k
 for i,t in enumerate(tri):
  for x,y in [(0,1),(1,2),(2,0)]:
   a,b=tuple(t[x]),tuple(t[y]);
   if a>b:a,b=b,a;x,y=y,x
   edge[a,b].append((i,x,y))
 links=0;P=len(ii)
 for (a,b),conn in edge.items():
  if len(conn)!=2:continue
  (i,x,y),(j,u,v)=conn
  if np.dot(ng[i],ng[j])<.9999:continue
  for f in range(S):
   uv1=tuple(((S-1-f)*uv[x]+f*uv[y])//(S-1));uv2=tuple(((S-1-f)*uv[u]+f*uv[v])//(S-1));k=root(i*P+lookup[uv1]);m=root(j*P+lookup[uv2]);parent[m]=k
  links+=1
 groups=defaultdict(list)
 for k in parent:groups[root(k)].append(k)
 raw=NF.reshape(-1,4)
 for group in groups.values():
  values=raw[group].mean(0);raw[group]=values
 return {'matchedSharedEdges':links,'singleMetricEdgeLocations':len(groups),'rayEstimatesPooled':len(parent)}
