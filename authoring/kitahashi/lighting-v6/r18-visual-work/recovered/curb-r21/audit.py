"""Exact source curb top closure audit; not a release. Identify missing side
on source-concrete top boundary, sample lower native ground and adjacent faces."""
import numpy as np,gzip,json,collections,math
from pathlib import Path
r=gzip.decompress(Path('r19-visual/scene.bin.gz').read_bytes());v=np.ndarray((len(r)//28,3),dtype='<f4',buffer=r,strides=(28,4)).reshape(-1,3,3).astype(float);flag=np.ndarray((len(r)//84,),dtype='i1',buffer=r,offset=15,strides=(84,));tile=np.ndarray((len(r)//84,),dtype='u1',buffer=r,offset=27,strides=(84,));ids=np.where((tile==7)&(flag!=-1)&(np.max(abs(v[:,:,1]-.05),axis=1)<1e-5))[0]
E=collections.defaultdict(list)
for i in ids:
 p=np.round(v[i]*100000).astype(int)
 for a,b in [(p[0],p[1]),(p[1],p[2]),(p[2],p[0])]:E[tuple(sorted([tuple(a),tuple(b)]))].append(int(i))
adj=collections.defaultdict(set)
for a in E.values():
 for i in a:adj[i].update(a)
seeds=[178695,179044];comp=[];selected=set()
for src in seeds:
 seen={src};stack=[src]
 while stack:
  j=stack.pop()
  for k in adj[j]-seen:seen.add(k);stack.append(k)
 comp.append(sorted(seen));selected|=seen
sel=np.where(((v.min(1)<=np.array([3,.25,-38]))&(v.max(1)>=np.array([-7,-.5,-43]))).all(1)&(flag!=-1))[0];T=v[sel];N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);nn=np.linalg.norm(N,axis=1);ny=np.abs(N[:,1])/np.maximum(nn,1e-12);A=T[:,0];U=T[:,1]-A;V=T[:,2]-A;den=U[:,0]*V[:,2]-U[:,2]*V[:,0]
def heights(x,z):
 k=np.where((abs(den)>1e-10)&(ny>.70))[0];d=np.array([x,z])-A[k][:,[0,2]];u=(d[:,0]*V[k,2]-d[:,1]*V[k,0])/den[k];w=(U[k,0]*d[:,1]-U[k,2]*d[:,0])/den[k];ok=(u>=-1e-7)&(w>=-1e-7)&(u+w<=1+1e-7);q=A[k[ok],1]+u[ok]*U[k[ok],1]+w[ok]*V[k[ok],1];return sorted([(float(y),int(sel[i]))for i,y in zip(k[ok],q)if -.35<y<.15],reverse=True)
rows=[]
for e,f in E.items():
 if len(f)!=1 or f[0] not in selected:continue
 p,q=np.array(e,dtype=float)/100000;mid=(p+q)/2;direction=q[[0,2]]-p[[0,2]];L=np.linalg.norm(direction);n=np.array([-direction[1],direction[0]])/L
 if np.dot(v[f[0]].mean(0)[[0,2]]-mid[[0,2]],n)>0:n=-n
 intervals=[];N=max(1,math.ceil(L/.12))
 for k in range(N):
  a=p+(q-p)*k/N;b=p+(q-p)*(k+1)/N;center=(a+b)/2
  out=center[[0,2]]+n*.008;h=heights(*out)
  # Another top surface at essentially the same height is a seam, not an exposed skirt.
  if h and h[0][0]>=.048:intervals.append({'status':'adjacent top/overlap, no side','a':a.tolist(),'b':b.tolist(),'source':h[:3]});continue
  bottom=[];sources=[];valid=True
  for point in [a,b]:
   q0=point[[0,2]]+n*.002;hs=[w for w in heights(*q0)if w[0]<.048]
   if not hs:valid=False;break
   bottom.append(hs[0][0]);sources.append(hs[0][1])
  if not valid:intervals.append({'status':'no exact lower ground','a':a.tolist(),'b':b.tolist()});continue
  # Search for an existing near-vertical face intersecting the interval AABB.
  l=np.minimum(a,b)-[.006,.25,.006];hi=np.maximum(a,b)+[.006,.002,.006];vert=np.where((ny<.5)&((T.min(1)<=hi)&(T.max(1)>=l)).all(1))[0]
  if len(vert):intervals.append({'status':'possible existing side needs direct review','a':a.tolist(),'b':b.tolist(),'verticalCandidates':sel[vert].tolist(),'bottom':bottom});continue
  if min(bottom)<-.18 or max(bottom)>.045:intervals.append({'status':'grade outside curb return scope','a':a.tolist(),'b':b.tolist(),'bottom':bottom});continue
  intervals.append({'status':'exposed source edge lower native ground confirmed','a':a.tolist(),'b':b.tolist(),'bottom':bottom,'groundSourceIds':sources,'outwardXZ':n.tolist()})
 rows.append({'sourceTopTriangle':f[0],'edge':[p.tolist(),q.tolist()],'intervals':intervals})
counts=collections.Counter(q['status']for row in rows for q in row['intervals']);out={'sourceGeometrySHA256':__import__('hashlib').sha256(r).hexdigest(),'components':comp,'counts':dict(counts),'rows':rows};Path('curb-r21/edge-audit.json').write_text(json.dumps(out,indent=2));print(counts)
