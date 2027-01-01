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
# Need planted soil behind existing parcel edge, not the accessible public walk
# and not a private building. Actual installed source geometry and nav mask.
sites=[];bays=R['panelBays'];models=['nature-v6-understory-lanceolate','nature-v6-understory-upright','nature-v6-fern-compact','nature-v6-fern-spreading','nature-v6-fern-little']
for i,b in enumerate(bays):
 a,c=np.array(b['a']),np.array(b['b']);d=c-a;d/=np.linalg.norm(d);n=np.array([-d[1],d[0]])
 # By source polygon orientation this is the rear/private side.
 candidates=[]
 for t in [.2,.5,.8]:
  for ofs in [.8,1.10,1.4,1.7]:
   q=a+(c-a)*t+n*ofs;k=cell(q)
   if not(0<=k[0]<P['ground'].shape[0]and 0<=k[1]<P['ground'].shape[1]):continue
   if P['interior'][k]or P['old'][k]or not P['ground'][k] or sourceClear[k]<.8 or roadClear[k]<.6:continue
   hh=hit(*q)
   if not hh or hh[2]!=6:continue
   neighbors=[hit(*(q+v))for v in [[-.15,0],[.15,0],[0,-.15],[0,.15]]]
   if any(v is None or v[2]!=6 or abs(v[0]-hh[0])>.06 for v in neighbors):continue
   if any(math.dist(q,x['position'][::2])<1.8 for x in sites):continue
   candidates.append((-sourceClear[k]+.1*ofs,q,hh,neighbors))
 if not candidates:continue
 if len(sites)>=18:break
 _,q,hh,neighbors=min(candidates,key=lambda q:q[0]);m=models[(len(sites)+b['segment'])%len(models)]
 sites.append({'model':m,'position':[round(float(q[0]),4),round(hh[0]-.002,5),round(float(q[1]),4)],'scale':[.68,.76,.84,.93][len(sites)%4],'yaw':round((len(sites)*2.39996)%6.28,4),'privateParcelSegment':b['segment'],'sourceGround':hh,'neighborGround':neighbors,'scope':'source soil candidate; model exact root and canopy intersections, visual assessment pending'})
print('candidate actual soil planting spots',len(sites),[(x['model'],x['position'],x['sourceGround'][1])for x in sites])
Path('gardens-r23/soil-plan.json').write_text(json.dumps({'refs':['https://fukakusa-archives.city.kyoto.lg.jp/archive/024-002/ historic private yard fence with taller vegetation behind it, 1971 photo as reference only','https://kyoto-bunkaisan.city.kyoto.lg.jp/report/pdf/tyousa/05/bunka_03.pdf Matsukamo low-density residential garden greenery, mixed older homes','https://www.mlit.go.jp/crd/townscape/keikan/pdf/keikanhou-gaiyou050901.pdf 2005 period-near courtyard plantings and urban potted plants'],'sites':sites,'status':'offline source-backed proposed vegetation; no source placement change until exact model intersection and current R22 accepted. Existing source CC0 Poly Haven actual fern02/shrub02 credited; no protected visual copied.'},indent=2))
