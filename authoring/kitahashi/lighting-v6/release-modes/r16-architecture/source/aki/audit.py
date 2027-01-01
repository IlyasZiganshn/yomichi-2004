import numpy as np,pathlib,collections,json,sys
from components import GLB,root
OUT=pathlib.Path(__file__).parent/'out'

def clip(A,B):
 def area(P):
  return .5*sum(P[i][0]*P[(i+1)%len(P)][1]-P[i][1]*P[(i+1)%len(P)][0] for i in range(len(P))) if len(P)>2 else 0
 if area(B)<0:B=B[::-1]
 P=list(A)
 for i in range(3):
  a,b=B[i],B[(i+1)%3];v=b-a
  def cross(x):return v[0]*(x[1]-a[1])-v[1]*(x[0]-a[0])
  new=[]
  for p,q in zip(P,P[1:]+P[:1]):
   cp,cq=cross(p),cross(q);pin=cp>=-1e-10;qin=cq>=-1e-10
   if pin:new.append(p)
   if pin!=qin:new.append(p+(q-p)*(cp/(cp-cq)))
  P=new
  if len(P)<3:return 0
 return abs(area(P))

def audit(path):
 g=GLB(path);rec=json.load(open(path.with_suffix('').with_suffix('.json')));newprims=rec['newPrimitives'];prims=g.j['meshes'][0]['primitives'];T=[];ids=[];uvdeg=[];deg=[];norm=[]
 for k,p in enumerate(prims):
  P,I=g.faces(p);tri=P[I];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ar=np.linalg.norm(n,axis=1)*.5;T.append(tri);ids.extend([k]*len(tri))
  if k>=len(prims)-newprims:
   uv=g.read(p['attributes']['TEXCOORD_0'])[I];u=uv[:,1]-uv[:,0];v=uv[:,2]-uv[:,0];det=abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]);uvdeg.extend((k,i) for i in np.where(det<=1e-10)[0]);deg.extend((k,i) for i in np.where(ar<=1e-10)[0]);N=g.read(p['attributes']['NORMAL']);norm.extend((k,i) for i in np.where(abs(np.linalg.norm(N,axis=1)-1)>.001)[0])
 T=np.concatenate(T).astype(np.float64);ids=np.array(ids);N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);L=np.linalg.norm(N,axis=1);N/=np.maximum(L[:,None],1e-12);D=np.sum(N*T[:,0],axis=1);P=np.concatenate([N,D[:,None]],axis=1);Q=np.round(P*10000).astype(int);groups=collections.defaultdict(list)
 for i,q in enumerate(Q):groups[tuple(q)].append(i)
 problems=[];cand=0;new=ids>=len(prims)-newprims
 for i in np.where(new)[0]:
  q=Q[i];group=np.array([k for dd in [-1,0,1] for k in groups.get(tuple([*q[:3],q[3]+dd]),[]) if (not new[k] or k<i) and k!=i],int)
  if not len(group):continue
  ax=int(np.argmax(abs(N[i])));U=np.delete(T[i],ax,axis=1);V=np.delete(T[group],ax,axis=2);lo=U.min(0);hi=U.max(0);valid=((V.max(1)>lo+1e-6)&(V.min(1)<hi-1e-6)).all(1)&(abs(D[group]-D[i])<2e-5)&((N[group]@N[i])>.999999)
  for j,v in zip(group[valid],V[valid]):
   cand+=1;ar=clip(U,v)/abs(N[i,ax]);
   if ar>1e-7:problems.append((float(ar),int(ids[i]),int(ids[j]),int(i),int(j),np.round(T[i].mean(0),5).tolist(),np.round(T[j].mean(0),5).tolist()))
 problems.sort(reverse=True);res={'model':rec['model'],'newGeometryDegenerate':len(deg),'newUVDegenerate':len(uvdeg),'newNormalNonunit':len(norm),'positiveAreaSameFacingPairs':len(problems),'greater1mmSquared':sum(p[0]>1e-6 for p in problems),'maxOverlapM2':problems[0][0] if problems else 0,'candidatePairs':cand,'examples':problems[:30]};print(json.dumps(res),flush=True);return res
all=[]
for p in OUT.glob('*.glb.gz'):
 if len(sys.argv)>1 and not any(a in p.name for a in sys.argv[1:]):continue
 all.append(audit(p))
(OUT/'audit.json').write_text(json.dumps(all,indent=2))
