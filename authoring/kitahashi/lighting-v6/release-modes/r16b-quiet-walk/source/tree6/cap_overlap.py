from components import GLB
import numpy as np,json, pathlib
G=GLB('aki-bark-r17/nature-yamazakura-far-pruned-i6-combined.glb.gz');T=[];m=[]
for i,p in enumerate(G.j['meshes'][0]['primitives']):
 V,I=G.faces(p);T.append(V[I].astype(float));m.extend([i]*len(I))
T=np.concatenate(T);m=np.array(m);N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);N/=np.linalg.norm(N,axis=1)[:,None];D=(N*T[:,0]).sum(1)
def clip(A,B):
 def ar(P):return .5*sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P))) if len(P)>2 else 0
 if ar(B)<0:B=B[::-1]
 P=list(A)
 for i in range(3):
  a,b=B[i],B[(i+1)%3];v=b-a;Q=[]
  for p,q in zip(P,P[1:]+P[:1]):
   f=v[0]*(p[1]-a[1])-v[1]*(p[0]-a[0]);g=v[0]*(q[1]-a[1])-v[1]*(q[0]-a[0]);
   if f>=-1e-11:Q.append(p)
   if (f>=-1e-11)!=(g>=-1e-11):Q.append(p+(q-p)*f/(f-g))
  P=Q
  if len(P)<3:return 0
 return abs(ar(P))
res=[];cand=0
for i in np.flatnonzero(m==2):
 a=T[i];mask=(N@N[i]>.999999)&(np.abs(D-D[i])<2e-5)&((T.max(1)>=a.min(0)-1e-7)&(T.min(1)<=a.max(0)+1e-7)).all(1)&(np.arange(len(T))<i)
 ax=int(np.argmax(abs(N[i])));A=np.delete(a,ax,axis=1)
 for k in np.flatnonzero(mask):
  cand+=1;B=np.delete(T[k],ax,axis=1);ar=clip(A,B)/abs(N[i,ax]);
  if ar>1e-7:res.append((int(i),int(k),float(ar)))
print('cap same-facing coplanar candidates',cand,'positive area',res);assert not res
pathlib.Path('aki-bark-r17/cap-overlap.json').write_text(json.dumps({'sameFacingCoplanarCandidates':cand,'positiveAreaOverlapPairs':res,'toleranceMetres':2e-5,'thresholdM2':1e-7},indent=2))
