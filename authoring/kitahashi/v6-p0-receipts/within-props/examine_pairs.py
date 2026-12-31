from pathlib import Path
from mesh_doc import *
import numpy as np,json
R=Path('../v6-authored/imports')
placements=json.load(open(R/'placements.json'));mods={m['id']:m['url'] for m in placements['models']}
PAIRS=[('kitahashi-gate',1,2,14),('ky-capsule',7,11,30),('ky-capsule',5,11,35),('ky-vending',4,8,38),('ky-vending',4,5,45),('ky-capsule',6,11,48)]
def poly_area(p):
 if len(p)<3:return 0.
 return abs(float(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1))))*.5
def signed(p):
 return float(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1)))
def clip(p,dist):
 if not len(p):return p
 d=dist(p);out=[]
 for i in range(len(p)):
  j=(i+1)%len(p);a,b=p[i],p[j];u,v=d[i],d[j];s=u>=-1e-12;t=v>=-1e-12
  if s:out.append(a)
  if s!=t:out.append(a+(b-a)*(u/(u-v)))
 if not out:return np.empty((0,2))
 return np.array(out)
def intersect(a,b):
 p=a.copy();sign=1 if signed(b)>0 else -1
 for c,d in zip(b,np.roll(b,-1,axis=0)):
  e=d-c;p=clip(p,lambda x:sign*(e[0]*(x[:,1]-c[1])-e[1]*(x[:,0]-c[0])))
  if len(p)<3:return np.empty((0,2))
 return p
def plane_cut(poly,nA,dA,nB,dB,ax,uv,eps):
 def sep(q):
  hA=(dA-q@nA[list(uv)])/nA[ax];hB=(dB-q@nB[list(uv)])/nB[ax]
  return (hA-hB)*abs(nA[ax])
 p=clip(poly,lambda x:eps-sep(x));p=clip(p,lambda x:eps+sep(x))
 return p
def data(mid):
 j,b=read(R/mods[mid]);q=next(x for x in placements['instances'] if x['model']==mid);X=inst(q)
 pps=list(prims(j,b));d={};base=0
 for n,me,pi,p,P,I,T,M in pps:
  W=(T@X[:3,:3].T+X[:3,3]).astype('f4');d[p['material']]={'T':W,'localT':T,'base':base,'prim':pi,'indices':I,'matrix':M,'placement':X};base+=len(T)
 return j,b,d
def pair_scan(A,B,near=.002,exact=.00015):
 na,aa=cross(A);nb,ab=cross(B);ma=A.min(1);Ma=A.max(1);mb=B.min(1);Mb=B.max(1);da=(na*A[:,0]).sum(1);db=(nb*B[:,0]).sum(1);out=[]
 for i in range(len(A)):
  mask=(aa[i]>1e-10)&(ab>1e-10)&(Ma[i]>=mb-near).all(1)&(Mb>=ma[i]-near).all(1)&(abs(nb@na[i])>=.99995)
  for j in np.flatnonzero(mask):
   n=na[i].astype('f8');o=nb[j].astype('f8');ax=int(np.argmax(abs(n)));uv=((ax+1)%3,(ax+2)%3)
   if abs(o[ax])<.5:continue
   a=A[i][:,uv].astype('f8');b=B[j][:,uv].astype('f8');p=intersect(a,b)
   if len(p)<3:continue
   # QA calculates normal/d in float32 then uses double plane math.
   n0=plane_cut(p,n,float(da[i]),o,float(db[j]),ax,uv,near);e0=plane_cut(p,n,float(da[i]),o,float(db[j]),ax,uv,exact);nearA=poly_area(n0)/abs(n[ax]);exactA=poly_area(e0)/abs(n[ax]);lim=max(1e-8,.005*min(aa[i],ab[j]))
   if nearA<1e-11:continue
   out.append({'i':i,'j':int(j),'same':float(n@o)>0,'exact':bool(exactA>=lim),'nearArea':nearA,'exactArea':exactA,'ax':ax,'uv':uv,'nearPoly':n0.tolist(),'exactPoly':e0.tolist(),'nA':n.tolist(),'nB':o.tolist(),'dA':float(da[i]),'dB':float(db[j])})
 return out
if __name__=='__main__':
 result={}
 for mid,ma,mb,gi in PAIRS:
  j,b,d=data(mid);A=d[ma]['T'];B=d[mb]['T'];rows=pair_scan(A,B);exact=[q for q in rows if q['exact']]
  print('\n',gi,mid,'mats',ma,mb,'exact',len(exact),'near',len(rows),'same',sum(q['same'] for q in exact),'opp',sum(not q['same'] for q in exact),'area',sum(q['nearArea'] for q in exact))
  for sig in [True,False]:
   x=[q for q in exact if q['same']==sig]
   if not x:continue
   ai=sorted(set(q['i'] for q in x));bi=sorted(set(q['j'] for q in x));tA=A[ai];tB=B[bi]
   print('same',sig,'facesA',[(i+d[ma]['base']) for i in ai],'facesB',[(i+d[mb]['base']) for i in bi])
   print('bboxA',tA.min(axis=(0,1)),tA.max(axis=(0,1)),'bboxB',tB.min(axis=(0,1)),tB.max(axis=(0,1)),'normalA',np.round(cross(tA)[0].mean(0),4),'normalB',np.round(cross(tB)[0].mean(0),4))
  result[str(gi)]={'model':mid,'matA':ma,'matB':mb,'rows':rows}
 Path('pairs.json').write_text(json.dumps(result,indent=1)+'\n')
