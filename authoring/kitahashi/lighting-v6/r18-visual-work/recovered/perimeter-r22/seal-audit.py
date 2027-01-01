"""Source-visible barrier test along proposed parcel line. Includes actual
opaque/non-foliage source triangles clipped to physical body range, actual
new wood and masonry panels/posts, and separate visual wood gate."""
import numpy as np,json,struct,collections,math
from pathlib import Path
from scipy.ndimage import distance_transform_edt,binary_fill_holes,label
G={};exec(Path('south-r20/grade_junction3.py').read_text().split('def densify')[0],G);H=G['height']
P=json.load(open('perimeter-r22/plan2.json'));R=json.load(open('perimeter-r22/receipt.json'));W=json.load(open('garden-r21/receipt.json'))
A=[];B=[];SR=[]
for q in R['proposedColliders']:A.append(q['a']);B.append(q['b']);SR.append(.08)
for q in R['postPositions']:A.append(q);B.append(q);SR.append(.075)
for q in W['proposedColliders']:
 x,z,w,d,*_=q;A.append([x-w/2,z]);B.append([x+w/2,z]);SR.append(d/2)
A=np.array(A);B=np.array(B);D=B-A;rad=np.array(SR)
def fencenearest(p):
 t=np.clip(np.sum((p-A)*D,axis=1)/np.maximum(np.sum(D*D,axis=1),1e-12),0,1);return float(np.min(np.linalg.norm(p-A-t[:,None]*D,axis=1)-rad))
s=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);fi=np.memmap('r20-bake/night/face-info.bin','u1','r').reshape(-1,76)
mi=np.ndarray((len(fi),),dtype='<i4',buffer=fi,strides=(76,))
# Exact material source ABI: 88 byte base + 4 40-byte texture bindings.
opt=Path('r20-bake/night/optical-materials.bin');f=opt.open('rb');magic,mats,img,nt=struct.unpack('<4I',f.read(16));assert magic==0x324d484b and nt==len(s);M=np.frombuffer(f.read(mats*248),dtype=np.dtype([('alpha','<i4'),('double','<i4'),('foliage','<i4'),('misc','u1',(236,))]));f.close()
# Opaque or actual glass physical surfaces only. Do not count cutout foliage.
validM=(M['foliage']==0)&np.isin(M['alpha'],[0,2,6])
assert len(M)==mats and mi.max()<mats
T=[];ids=[]
for start in range(0,len(s),100000):
 t=np.array(s[start:start+100000,:9]).reshape(-1,3,3);mn=t.min(1);mx=t.max(1);k=np.flatnonzero((mn[:,0]<15)&(mx[:,0]>-46)&(mn[:,2]<60)&(mx[:,2]>14)&(mn[:,1]<1.85)&(mx[:,1]>.15)&validM[mi[start:start+len(t)]])
 if len(k):T.append(t[k]);ids.extend((start+k).tolist())
T=np.concatenate(T).astype(float);ids=np.array(ids);mn=T.min(1);mx=T.max(1);cell=.55;idx=collections.defaultdict(list)
for i,t in enumerate(T):
 l=np.floor(mn[i,[0,2]]/cell).astype(int);h=np.floor(mx[i,[0,2]]/cell).astype(int)
 for x in range(l[0],h[0]+1):
  for z in range(l[1],h[1]+1):idx[x,z].append(i)
def clip(poly,y,lower):
 if not len(poly):return []
 o=[];a=poly[-1];ok=a[1]>=y if lower else a[1]<=y
 for b in poly:
  yes=b[1]>=y if lower else b[1]<=y
  if yes!=ok:o.append(a+(b-a)*(y-a[1])/(b[1]-a[1]))
  if yes:o.append(b)
  a=b;ok=yes
 return o
def pd(p,poly):
 a=np.array(poly)[:,[0,2]];b=np.roll(a,-1,axis=0);d=b-a;ee=p-a;cross=d[:,0]*ee[:,1]-d[:,1]*ee[:,0]
 if len(a)>2 and (np.all(cross>=-1e-10)or np.all(cross<=1e-10)):return 0.
 t=np.clip(np.sum(ee*d,axis=1)/np.maximum(np.sum(d*d,axis=1),1e-14),0,1);return float(np.linalg.norm(ee-t[:,None]*d,axis=1).min())
def sourcenearest(p,ground):
 x,z=np.floor(p/cell).astype(int);ks=set()
 for a in range(x-1,x+2):
  for b in range(z-1,z+2):ks.update(idx.get((a,b),()))
 ks=np.array(sorted(ks),int);best=100.;tri=None
 if not len(ks):return best,tri
 ks=ks[((mn[ks][:,[0,2]]<=p+.4)&(mx[ks][:,[0,2]]>=p-.4)).all(1)&(mx[ks,1]>=ground+.25)&(mn[ks,1]<=ground+1.6)]
 for k in ks:
  poly=clip(clip(list(T[k]),ground+.24,True),ground+1.6,False)
  if len(poly)<2:continue
  d=pd(p,poly)
  if d<best:best=d;tri=int(ids[k])
 return best,tri
res=[];openGroups=[]
for i,seg in enumerate(P['segments']):
 a,b=np.array(seg['a']),np.array(seg['b']);length=np.linalg.norm(b-a);n=max(1,math.ceil(length/.05));rows=[]
 for u,p in zip(np.linspace(0,length,n+1),np.linspace(a,b,n+1)):
  ground,_=H(*p)
  if ground is None:rows.append({'u':float(u),'p':p.tolist(),'gap':100,'source':None,'fence':None,'class':'missing ground'});continue
  f=fencenearest(p);q,k=sourcenearest(p,ground);g=min(f,q)
  rows.append({'u':float(u),'p':p.tolist(),'gap':g,'source':k,'fence':f,'class':'fence'if f<=q else 'source'})
 res.append({'segment':i,'rows':rows})
 bad=[q for q in rows if q['gap']>.205]
 # Compound groups need actual topology review; a line inside an enclosed solid
 # parcel footprint is not a physical gap reachable by the player.
 Gs=[];group=[]
 for q in rows+[None]:
  if q is not None and q['gap']>.205:group.append(q)
  elif group:Gs.append(group);group=[]
 for group in Gs:openGroups.append({'segment':i,'u':[group[0]['u'],group[-1]['u']],'spanM':group[-1]['u']-group[0]['u'],'points':[group[0]['p'],group[-1]['p']],'maxGap':max(q['gap']for q in group)})
 print(i,'open source line samples',len(bad),'groups',[(round(v[0]['u'],2),round(v[-1]['u'],2))for v in Gs])
Path('perimeter-r22/seal-audit.json').write_text(json.dumps({'physicsRadiusM':.21,'lineThresholdM':.205,'sourceMaterialSolidCount':int(validM.sum()),'sourceCandidateTriangles':len(T),'proposedFenceColliderCount':len(A),'openGroups':openGroups,'segments':res,'scope':'exact source visible shape at body heights and true new polygonal fences. Open groups inside source enclosed building footprints can be legitimate but must pass physical flood/ordinary movement; open exterior not admitted.'},indent=2))
