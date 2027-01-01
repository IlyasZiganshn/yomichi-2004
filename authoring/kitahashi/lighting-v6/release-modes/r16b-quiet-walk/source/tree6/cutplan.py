from rings import *
from bark_probe import *
from cross_audit import cross_surface
T,_=tree_bark(6);T+=np.array([.30,0,0]);near=[522,523,525];rs={b:cross_surface(T,b) for b in near};crossbad=set(x[0] for v in rs.values() for x in v);inside=set()
for b in near:
 Q=transform(T.reshape(-1,3),np.linalg.inv(imatrix(instances[b]))).reshape(-1,3,3);pl=planes(instances[b]['model']);ds=Q@pl[:,:3].T-pl[:,3];cand=np.flatnonzero((ds.min(1)<=-1e-6).all(1));
 for k in cand:
  if area(clip_poly(Q[k],pl))>1e-8:inside.add(int(k))
bad=crossbad|inside
D=[]
for i,(n,lo,hi,ids) in enumerate(groups):
 U,F,L,R,C=ringtop(ids);M=L[F].max(1);badloc=[j for j,k in enumerate(ids) if k in bad];cut=min(M[badloc])-1 if badloc else len(R)-1;D.append(dict(i=i,U=U,F=F,L=L,R=R,C=np.array(C),ids=ids,M=M,badloc=badloc,cut=int(cut)))
 print(i,'bad',len(badloc),'cut',cut,'total',len(R)-1,'base',np.round(C[0],3),'cut centre',np.round(C[max(0,cut)],3))
# Infer branch attachment through exact source ring centers and radii; source radial geometry's open base rings explicitly reveal collar.
for c in D:
 if c['i']==0:c['parent']=None;continue
 p=c['C'][0];cand=[]
 for b in D:
  if b is c:continue
  V=b['C'];v=V[1:]-V[:-1];L=np.sum(v*v,axis=1);t=np.clip(np.sum((p-V[:-1])*v,axis=1)/L,0,1);q=V[:-1]+v*t[:,None];dist=np.linalg.norm(q-p,axis=1);k=dist.argmin();
  # branch parents must be large or at least start below this base; avoid mutual sibling parent cycles.
  if b['C'][0,1]>p[1]+.06:continue
  if k==0 and b['i']!=0 and not (b['C'][0,1]<p[1]-.12):continue
  cand.append((float(dist[k]),b['i'],int(k),float(t[k]),q[k].tolist()))
 cand.sort();c['parent']=list(cand[0]) if cand else None
 print('PARENT',c['i'],c['parent'],'near',cand[1:3])
# remove branch if its base attaches to pruned tail of parent. Track orphan reasons.
for step in range(25):
 changed=False
 for c in D:
  if c['parent'] is None:continue
  dist,pi,k,t,_=c['parent'];p=D[pi];
  if p['cut']<len(p['R'])-1 and k+t>p['cut']+1e-5 and c['cut']>=0:
   print('orphan remove',c['i'],'parent',pi,'attach',k+t,'parent cut',p['cut']);c['cut']=-1;changed=True
 if not changed:break
print('kept',sum(int((x['M']<=x['cut']).sum()) for x in D),'of',sum(len(x['ids']) for x in D))
Path('aki-bark-r17/plan.json').write_text(json.dumps([{'component':x['i'],'faces':len(x['ids']),'rings':len(x['R']),'badFaces':len(x['badloc']),'cutLevel':x['cut'],'attachment':x['parent'],'keptFaces':int((x['M']<=x['cut']).sum())}for x in D],indent=2))
