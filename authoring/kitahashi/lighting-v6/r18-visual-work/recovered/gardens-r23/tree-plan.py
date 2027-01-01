"""Actual source soil positions behind newly built private parcel edges.
Do not plant through a sidewalk, wall, roadway or previous vegetation."""
import numpy as np,json,struct,gzip,math,collections,bisect
from pathlib import Path
from scipy.ndimage import distance_transform_edt
P=np.load('perimeter-r22/navigation-source.npz');Q=np.load('perimeter-r22/height-graph.npz');lo=P['lo'];pitch=float(P['pitch']);h=P['height'];sourceClear=distance_transform_edt(~P['sourceObs'])*pitch;roadClear=distance_transform_edt(~Q['road'])*pitch
R=json.load(open('perimeter-r22/receipt.json'));F=json.load(open('garden-r21/receipt.json'))
# Source-ground materials from actual packed native/edge geometry, not from
# a guessed color. Reserve shade garden soil tile6; no pots rooted through road.
s=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);fi=np.memmap('r20-bake/night/face-info.bin','u1','r').reshape(-1,76);mi=np.ndarray((len(fi),),dtype='<i4',buffer=fi,strides=(76,))
with Path('r20-bake/night/optical-materials.bin').open('rb')as f:
 magic,mats,img,nt=struct.unpack('<4I',f.read(16));M=np.frombuffer(f.read(mats*248),dtype=np.dtype([('alpha','<i4'),('double','<i4'),('foliage','<i4'),('unlit','<i4'),('legacy','<i4'),('tile','<i4'),('misc','u1',(224,))]))
j=json.load(open('r20-bake/night/capture-input.json'));counts=j['byModel'];names=[];offsets=[];n=0
for k,v in counts.items():names.append(k);offsets.append(n);n+=v
edge0=offsets[names.index('edge-full-visible-geometry')];raw=gzip.decompress(Path('r20-visual/edge-scene.bin.gz').read_bytes());E=np.frombuffer(raw,'<f4',offset=16).reshape(-1,3,16);assert len(E)==counts['edge-full-visible-geometry']
tileEdge=E[:,0,11].round().astype(int)
T=[];ids=[]
for start in range(0,len(s),100000):
 t=np.array(s[start:start+100000,:9]).reshape(-1,3,3);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);nr=np.linalg.norm(n,axis=1);mn=t.min(1);mx=t.max(1);k=np.flatnonzero((mn[:,0]<16)&(mx[:,0]>-47)&(mn[:,2]<61)&(mx[:,2]>13)&(mn[:,1]>-.31)&(mx[:,1]<.31)&(abs(n[:,1])>.8*nr)&(nr>1e-10)&(M['foliage'][mi[start:start+len(t)]]==0))
 if len(k):T.append(t[k]);ids.extend((start+k).tolist())
T=np.concatenate(T).astype(float);ids=np.array(ids);T0=T[:,0];TU=T[:,1]-T0;TV=T[:,2]-T0;den=TU[:,0]*TV[:,2]-TU[:,2]*TV[:,0];mn=T.min(1);mx=T.max(1);idx=collections.defaultdict(list)
for i,t in enumerate(T):
 ld=np.floor(mn[i,[0,2]]).astype(int);hd=np.floor(mx[i,[0,2]]).astype(int)
 for x in range(ld[0],hd[0]+1):
  for z in range(ld[1],hd[1]+1):idx[x,z].append(i)
def hit(x,z):
 k=np.array(idx.get((math.floor(x),math.floor(z)),[]),int);q=np.array([x,z])-T0[k][:,[0,2]]
 su=(q[:,0]*TV[k,2]-q[:,1]*TV[k,0])/den[k];sv=(TU[k,0]*q[:,1]-TU[k,2]*q[:,0])/den[k];m=(su>=-1e-7)&(sv>=-1e-7)&(su+sv<=1+1e-7);k=k[m];yy=T0[k,1]+su[m]*TU[k,1]+sv[m]*TV[k,1]
 if not len(yy):return None
 n=int(yy.argmax());i=int(ids[k[n]]);model=names[bisect.bisect_right(offsets,i)-1];tile=int(tileEdge[i-edge0])if i>=edge0 else int(M['tile'][mi[i]])if model=='legacy' else -1
 return [float(yy[n]),model,tile,i]
def cell(q):
 x,z=np.floor((np.array(q)-lo)/pitch).astype(int);return int(z),int(x)

# Two distinct, actual source trees behind established residential boundaries.
# Root in native soil and canopy clearance tested against actual mesh later.
out=[];already=json.load(open('gardens-r23/exact-plants-receipt.json'))['accepted']
for b in R['panelBays']:
 a,c=np.array(b['a']),np.array(b['b']);d=c-a;d/=np.linalg.norm(d);n=np.array([-d[1],d[0]])
 for t in [.25,.5,.75]:
  for ofs in [1.8,2.3,2.7,3.2]:
   q=a+(c-a)*t+n*ofs;k=cell(q)
   if not(0<=k[0]<P['ground'].shape[0]and 0<=k[1]<P['ground'].shape[1]):continue
   if P['interior'][k]or P['old'][k]or not P['ground'][k] or sourceClear[k]<1.6 or roadClear[k]<1.35:continue
   hh=hit(*q)
   if not hh or hh[2]!=6:continue
   if any(math.dist(q,x['position'][::2])<.9 for x in already):continue
   nbr=[hit(*(q+v))for v in [[-.25,0],[.25,0],[0,-.25],[0,.25]]]
   if any(x is None or x[2]!=6 or abs(x[0]-hh[0])>.07 for x in nbr):continue
   out.append({'position':[round(float(q[0]),4),round(hh[0]-.002,5),round(float(q[1]),4)],'sourceGround':hh,'neighborGround':nbr,'sourceClearM':float(sourceClear[k]),'roadClearM':float(roadClear[k]),'privateParcelSegment':b['segment'],'score':float(min(sourceClear[k],3.0)+min(roadClear[k],3.0)-.2*ofs),'normalOut':n.tolist()})
out.sort(key=lambda q:-q['score'])
chosen=[]
for model,scale in [('nature-v6-kuro-matsu-authentic',.77),('nature-v6-open-green-beech',.64)]:
 q=next((x for x in out if not any(math.dist(x['position'][::2],y['position'][::2])<12 for y in chosen)),None)
 if q:
  q=dict(q,model=model,scale=scale,yaw=round(math.atan2(q['normalOut'][0],q['normalOut'][1]),4),scope='candidate actual Japanese ornamental black pine and distinct beech garden, source terrain checked, exact canopy geometry still required');chosen.append(q)
print('tree candidates',len(out),chosen)
Path('gardens-r23/tree-plan.json').write_text(json.dumps({'sites':chosen,'otherCandidateCount':len(out),'candidates':out,'source':'actual native tile6 soil, existing physical parcel perimeter and source clearances, two distinct existing credited source models. Not yet admitted.'},indent=2))
