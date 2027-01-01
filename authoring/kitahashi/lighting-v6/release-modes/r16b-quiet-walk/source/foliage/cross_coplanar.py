from tri_cross import *
def clip(p,q):
 def cr(a,b):return a[0]*b[1]-a[1]*b[0]
 if sum(cr(q[k],q[(k+1)%3])for k in range(3))<0:q=q[::-1]
 l=list(p)
 for a,b in zip(q,np.roll(q,-1,axis=0)):
  v=b-a;out=[]
  if not l:return 0
  x=l[-1];sx=cr(v,x-a)
  for y in l:
   sy=cr(v,y-a)
   if (sx>=-1e-10)!=(sy>=-1e-10):out.append(x+(y-x)*sx/(sx-sy))
   if sy>=-1e-10:out.append(y)
   x,sx=y,sy
  l=out
 if len(l)<3:return 0
 l=np.array(l);return abs(np.sum(l[:,0]*np.roll(l[:,1],-1)-l[:,1]*np.roll(l[:,0],-1)))/2
def coplanar(row):
 lo,hi=np.array(row['lo']),np.array(row['hi']);A,am=triangles(row['a'],lo,hi);B,bm=triangles(row['b'],lo,hi)
 if not len(B) or not len(A):return {**row,'coplanar':0,'maxarea':0}
 mn=B.min(1);mx=B.max(1);N=np.cross(B[:,1]-B[:,0],B[:,2]-B[:,0]);N/=np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-12)
 pairs=[]
 for j,a in enumerate(A):
  ll=a.min(0);hh=a.max(0);n=np.cross(a[1]-a[0],a[2]-a[0]);n/=max(np.linalg.norm(n),1e-12)
  k=np.where(((mn<=hh+2e-5)&(mx>=ll-2e-5)).all(1)&(abs(N@n)>.99999999))[0]
  if not len(k):continue
  k=k[np.max(abs((B[k]-a[0])@n),axis=1)<2e-5]
  ax=np.argmax(abs(n));keep=[x for x in range(3)if x!=ax]
  for b in k:
   ar=clip(a[:,keep],B[b][:,keep])/abs(n[ax])
   if ar>1e-6:pairs.append((float(ar),str(am[j]),str(bm[b]),float(N[b]@n),a.mean(0).tolist()))
 pairs.sort(reverse=True)
 return {**row,'coplanar':len(pairs),'sameFacing':sum(p[3]>0 for p in pairs),'maxarea':pairs[0][0]if pairs else 0,'largestCoplanar':pairs[:20]}
if __name__=='__main__':
 rows=json.loads(Path('architect-10/cross/obb.json').read_text());out=[]
 for row in rows:
  if row['idB'].startswith(('nature-','garden-','district-road')):continue
  r=coplanar(row);out.append(r);print(r['a'],r['b'],r['idA'],r['idB'],r['coplanar'],r.get('largestCoplanar',[])[:2],flush=True)
 Path('architect-10/cross/coplanar.json').write_text(json.dumps(out,indent=2))
