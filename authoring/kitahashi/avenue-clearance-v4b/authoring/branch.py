"""Topology-only source branch and full leaf-card assignment, no mesh simplification."""
from pathlib import Path
import numpy as np,json,struct,sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components,dijkstra
from glb_reader import av,readglb
D=Path(__file__).resolve().parents[1]
def branch():
 j,b=readglb(D/'source/yamazakura-source.glb'); data=[]
 for pr in j['meshes'][0]['primitives']:
  v=av(j,b,pr['attributes']['POSITION']);f=av(j,b,pr['indices']).reshape(-1,3);uv=av(j,b,pr['attributes']['TEXCOORD_0']);U,idx,inv=np.unique(np.round(v*2000).astype('i4'),axis=0,return_index=True,return_inverse=True);V=v[idx];F=inv[f];E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1);E,ct=np.unique(E,axis=0,return_counts=True);G=coo_matrix((np.ones(len(E)),E.T),shape=(len(V),len(V))).tocsr();n,L=connected_components(G,directed=False);T=L[F[:,0]];data.append([v,f,uv,V,F,E,ct,G,n,L,T]);
 v,f,uv,V,F,E,ct,G,n,L,T=data[0];centers=[];rads=[];roots=[];parent=[];ff=[]
 for i in range(n):
  ed=E[(ct==1)&(L[E[:,0]]==i)];ring=np.unique(ed);assert len(ring)>=3;dist=dijkstra(G,directed=False,indices=ring,min_only=True,unweighted=True);C=[];R=[]
  for depth in range(int(dist[np.isfinite(dist)].max())+1):
   vl=V[dist==depth];c=vl.mean(0);C.append(c);R.append(np.median(np.linalg.norm(vl-c,axis=1)))
  centers.append(C);rads.append(R);roots.append(C[0]);
 roots=np.asarray(roots);starts=np.concatenate([q[:-1] for q in centers]);ends=np.concatenate([q[1:]for q in centers]);rad=np.concatenate([q[:-1]for q in rads]);rnext=np.concatenate([q[1:]for q in rads]);ids=np.repeat(np.arange(n),[len(q)-1 for q in centers]);seg=ends-starts;ll=(seg*seg).sum(1);rootR=np.array([q[0]for q in rads]);main=np.argmax(rootR)
 def metric(pt):
  frac=np.clip(((pt-starts)*seg).sum(-1)/np.maximum(1e-17,ll),0,1);d=np.linalg.norm((pt-starts)-frac[:,None]*seg,axis=1);R=rad+frac*(rnext-rad);return d,R
 for i,p in enumerate(roots):
  if i==main:parent.append(-1);continue
  dist,R=metric(p);cost=dist/np.maximum(.02,R);cost[(rootR[ids]<=rootR[i])|(ids==i)]=1e7;h=cost.argmin();parent.append(int(ids[h]));ff.append(float(cost[h]))
 v,f,uv,V,F,E,ct,G,nleaf,L,LT=data[1];assert set(np.bincount(LT))=={1,2};anchor=[];ld=[]
 for i in range(nleaf):
  ii=np.unique(f[LT==i]);xx=v[ii];uvs=uv[ii];assert len(ii)in(3,4,5,6)
  # Four atlas quadrants. Transparent paper twig base is at central x/bottom y for each quadrant.
  vr=uvs[:,1];edge=xx[vr>=(vr.min()+vr.max())*.5].mean(0);dist,R=metric(edge);ix=(dist-R).argmin();anchor.append(int(ids[ix]));ld.append(float(dist[ix]-R[ix]))
 return T.astype('i4'),LT.astype('i4'),np.array(parent),np.array(anchor),int(main),{'boughs':len(roots),'leaves':nleaf,'main':int(main),'baseRadius':float(rootR[main]),'junctionNormalizedDistQ50,90,99,max':np.quantile(ff,[.5,.9,.99,1]).tolist(),'sourceLeafQuadAnchorGapQ50,90,99,max':np.quantile(ld,[.5,.9,.99,1]).tolist()}
if __name__=='__main__':
 T,LT,par,anchor,main,diag=branch(); np.savez_compressed(D/'source/topology.npz',bark=T,leaves=LT,parent=par,anchor=anchor,main=main);print(diag);(D/'QA/branch-junctions.json').write_text(json.dumps(diag,indent=2))
