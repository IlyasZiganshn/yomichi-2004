import gzip,json,collections,math,itertools,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'out';BASE=ROOT/'r16-base'
r=json.load(open(OUT/'receipt.json'));mask=set(r['mask']['ids'])
raw=gzip.decompress((BASE/'scene.bin.gz').read_bytes()); P=np.ndarray((len(raw)//28,3),np.float32,buffer=raw,strides=(28,4)).reshape(-1,3,3);F=np.ndarray((len(raw)//28,),np.int8,buffer=raw,offset=15,strides=(28,)).reshape(-1,3)[:,0]
lo=P.min(1);hi=P.max(1);ix=np.where((F>=0)&(hi[:,0]>=-10.91)&(lo[:,0]<=10.04)&(hi[:,1]>=.06)&(lo[:,1]<=6.5)&(hi[:,2]>=-48.95)&(lo[:,2]<=-31.42))[0]
ix=np.array([k for k in ix if k not in mask],int)
new=np.load(OUT/'triangles.npz');N=new['tri'];A=np.concatenate([N,P[ix]],axis=0).astype(float)
n=len(N);m=new['mat'];mats=[]
# exact canonicalized coplanar planes; robust tolerance for float32 positions at ~50m.
cross=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);length=np.linalg.norm(cross,axis=1);norm=cross/length[:,None];major=abs(norm).argmax(axis=1);sign=np.sign(norm[np.arange(len(A)),major]);norm*=sign[:,None];dist=np.sum(norm*A[:,0],axis=1)
# Sweep a spatial grid for new tri only against similar direction and same d. Quantization
# buckets are neighbor-searched with a 1e-4 world plane tolerance; normal diff 2e-4.
groups=collections.defaultdict(list);keynorm=np.around(norm,4);keyd=np.around(dist,3)
for i in range(len(A)):groups[tuple(keynorm[i])+(float(keyd[i]),)].append(i)
# 2D convex clipping of two triangles.
def area(p):
 p=np.array(p);return abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))*.5 if len(p)>2 else 0.
def clip(subject,clipper):
 if np.cross(clipper[1]-clipper[0],clipper[2]-clipper[0])<0:clipper=clipper[::-1]
 out=subject.tolist()
 for a,b in zip(clipper,np.roll(clipper,-1,axis=0)):
  old=out;out=[]
  if not old:return 0.
  e=b-a
  def v(x):return e[0]*(x[1]-a[1])-e[1]*(x[0]-a[0])
  for x,y in zip(old,old[1:]+old[:1]):
   c,d=v(x),v(y)
   if c>=-1e-11:out.append(x)
   if (c>0)!=(d>0) and abs(c-d)>1e-14:out.append([x[0]+(y[0]-x[0])*c/(c-d),x[1]+(y[1]-x[1])*c/(c-d)])
 return area(out)
aabbL=A.min(1);aabbH=A.max(1)
pairs=[];tests=0
for ks,g in groups.items():
 if len(g)<2 or not any(i<n for i in g):continue
 ax=major[g[0]];ij=[k for k in range(3) if k!=ax];g=np.array(g,int);L=aabbL[g][:,ij];H=aabbH[g][:,ij];order=np.argsort(L[:,0]);g=g[order];L=L[order];H=H[order]
 for k,i in enumerate(g):
  end=np.searchsorted(L[:,0],H[k,0]-1e-7)
  if end<=k+1:continue
  js=np.where((H[k,1]>L[k+1:end,1]+1e-7)&(H[k+1:end,1]>L[k,1]+1e-7))[0]+k+1
  for j in g[js]:
   if i>=n and j>=n:continue
   if np.max(abs((A[j]-A[i,0])@norm[i]))>5e-5 or np.max(abs((A[i]-A[j,0])@norm[j]))>5e-5:continue
   tests+=1;a=clip(A[i][:,ij],A[j][:,ij])/max(.3,abs(norm[i,ax]))
   if a>1e-8:
    pairs.append({'a':int(i) if i<n else 'native:'+str(ix[i-n]),'b':int(j) if j<n else 'native:'+str(ix[j-n]),'matA':int(m[i]) if i<n else 'native','matB':int(m[j]) if j<n else 'native','sameFacing':bool(sign[i]==sign[j]),'area':a,'center':((A[i].mean(0)+A[j].mean(0))*.5).tolist()})
pairs.sort(key=lambda p:-p['area'])
rec={'newTri':n,'retainedNativeTriInBounds':len(ix),'coplanarCandidatesTested':tests,'pairs':len(pairs),'sameFacingPairs':sum(x['sameFacing']for x in pairs),'above1mm2':sum(x['sameFacing']and x['area']>1e-6 for x in pairs),'largest':pairs[:150]}
(OUT/'overlap.json').write_text(json.dumps(rec,indent=2,default=lambda v:v.item()));print(json.dumps({k:v for k,v in rec.items() if k!='largest'},indent=2,default=lambda v:v.item()));print(json.dumps(pairs[:20],indent=2,default=lambda v:v.item()))
