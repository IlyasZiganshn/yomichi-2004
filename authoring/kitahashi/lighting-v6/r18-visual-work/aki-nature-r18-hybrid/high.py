from pathlib import Path
import sys,json,gzip,hashlib,copy,struct,io
import numpy as np
from PIL import Image
sys.path[:0]=['aki-bark-r17','architect-10','aki-r16']
from rings import groups,ringtop
from components import GLB
import cross_owner as co
co.root=Path('r16-b/imports')
p=json.load(open(co.root/'placements.json'));co.models={m['id']:m for m in p['models']}
row=p['instances'][6];position=np.array(row['position']);scale=np.array(row['scale']);O=Path('aki-nature-r18-hybrid')
src=GLB(co.root/co.models[row['model']]['url'].split('?')[0])
rng=np.random.default_rng(20040816)
def unit(v):return v/max(1e-20,np.linalg.norm(v))
def basis(d):
 a=unit(np.cross(d,[0,1,0] if abs(d[1])<.95 else [1,0,0]));return a,np.cross(d,a)
# Strict occupied bounding boxes of all surrounding source buildings; no old roof/body assumptions.
boxes=[]
for i,r in enumerate(p['instances']):
 if not (r['model'].startswith('arch-') or r['model'].startswith('aki-')):continue
 if np.linalg.norm(np.array(r['position'])[[0,2]]-position[[0,2]])>17:continue
 try:_,lo,hi=co.footprint(r)
 except Exception:continue
 if np.all(hi>=position+[-5,0,-5]) and np.all(lo<=position+[5,8,5]): boxes.append((i,lo-.025,hi+.025))
print('nearby exclusion boxes',[(i,np.round(a,3),np.round(b,3)) for i,a,b in boxes])
los=np.array([x[1]for x in boxes]);his=np.array([x[2]for x in boxes])
def safe(P):
 lo=P.min(0);hi=P.max(0)
 return not np.any(((hi>=los)&(lo<=his)).all(1)) and lo[1]>2.0 and (lo[1]>=2.5 or hi[0]<-2.2 or lo[0]>2.2)
class Mesh:
 def __init__(self):self.P=[];self.I=[];self.U=[];self.C=[];self.count=0
 def add(self,P,I,U,C):
  off=self.count;self.count+=len(P);self.P.extend(P);self.I.extend(np.array(I)+off);self.U.extend(U);self.C.extend(C)
leaf=Mesh();wood=Mesh();card=Mesh();records=[];cards=[]
def rod(a,b,r0,r1):
 d=unit(b-a);u,v=basis(d);rings=np.array([np.cos(t)*u+np.sin(t)*v for t in np.arange(3)*2*np.pi/3])
 P=np.concatenate([a+r0*rings,b+r1*rings]);I=[]
 for i in range(3):
  j=(i+1)%3;I.extend([[i,j,i+3],[j,j+3,i+3]])
 U=np.array([[i/3,y]for y in [0,1]for i in range(3)])
 # seam duplicated? no textured twig; UV only for validator and repair, no map.
 if safe(P):wood.add(P,I,U,np.tile([.8,.8,.8],(6,1)));return True
 return False
# individual blade with 3 arched cross-section rows, no alpha-cut geometry silhouette, sharp tip, nuanced curvature.
def blade(stem,d,length,width,shade):
 d=unit(d);side=unit(np.cross(d,[0,1,0]));side=unit(side+rng.uniform(-.5,.5)*np.cross(side,d));normal=unit(np.cross(side,d));normal*=1 if normal[1]>=0 else -1
 base=stem+d*rng.uniform(.013,.023)
 P=[base];U=[[.5,0]];I=[];bend=rng.uniform(-.12,.035)*length
 for t,w in [(.30,.82),(.66,.86)]:
  ctr=base+d*(length*t)+normal*(bend*t*t)
  ww=width*.5*w;ridge=normal*(length*.032*np.sin(np.pi*t))
  P.extend([ctr-side*ww,ctr+ridge,ctr+side*ww]);U.extend([[0,t],[.5,t],[1,t]])
 P.append(base+d*length+normal*bend);U.append([.5,1]);I=[[0,1,2],[0,2,3]]
 for k in [1]:
  for j in [k,k+1]:I.extend([[j,j+3,j+1],[j+1,j+3,j+4]])
 I.extend([[4,7,5],[5,7,6]])
 P=np.array(P);I=np.array(I);U=np.array(U)
 if not safe(P):return
 if np.dot(np.cross(P[I[0,1]]-P[I[0,0]],P[I[0,2]]-P[I[0,0]]),normal)<0:I=I[:,[0,2,1]]
 # Shade leaves larger and slightly cooler, sun-exposed somewhat brighter; no fluorescent uniform color.
 v=rng.uniform(.71,1.18);t=rng.uniform(-.075,.075);col=np.tile(np.clip([v+t,v,v-t*.6],.52,1.2),(len(P),1));col[:,0]*=np.linspace(.96,1.03,len(P))
 leaf.add(P,I,U,col);records.append((length,width,*P.mean(0)))
 # real small petiole, only if geometry remains in legal crown volume.
 pet=unit(np.cross(d,[0,1,0])); q=np.array([stem+pet*.0008,stem-pet*.0008,base+pet*.0005,base-pet*.0005]);
 if safe(q):wood.add(q,[[0,1,2],[2,1,3]],[[0,0],[1,0],[0,1],[1,1]],np.tile([.8,.8,.8],(4,1)))
def card_patch(a,d,L,radial,k,phase):
 # Each small leaf section begins at a real shoot, curved in two axes; no detached planes.
 d=unit(d);radial=unit(radial);other=unit(np.cross(d,radial));W=.135*rng.uniform(.90,1.13)
 P=[];UV=[];I=[];u0=(k%4)/4;v0=(k//4)/4
 for i,t in enumerate([0,.34,.67,1]):
  center=a+d*(L*t);theta=.30*np.sin(t*np.pi+phase)
  o=unit(radial*np.cos(theta)+other*np.sin(theta))
  end=center+o*W+other*(.013*np.sin(t*np.pi+phase))
  P.extend([center,end])
  UV.extend([[u0+.0008,v0+.002+t*.246],[u0+.2492,v0+.002+t*.246]])
 for i in range(3):I.extend([[2*i,2*i+2,2*i+1],[2*i+1,2*i+2,2*i+3]])
 P=np.array(P);I=np.array(I);UV=np.array(UV)
 if not safe(P):return
 # small shoot sheet varies its green naturally, and photo texture provides actual leaf individual veins.
 v=rng.uniform(.82,1.12);col=np.tile([v*.98,v,v*.94],(len(P),1));card.add(P,I,UV,col);cards.append((L,W,k))
def shoot(a,d,L,depth,shade):
 d=unit(d);b=a+d*L
 if not rod(a,b,.0055 if depth==0 else .0025,.0011):return
 u,v=basis(d);ang=rng.uniform(0,6.28)
 # 2 alternate-side leaf patches on same actual fine shoot. Radials differ, so grouped leaves actually occupy volume.
 # lower reachable leaves geometry retained for perspective and real shadows; upper blades as local volume patches.
 if a[1]<2.8 and rng.random()<.48:
  n=max(3,round(L/.046))
  for k in range(n):
   theta=ang+k*2.39996;q=a+(b-a)*(k+.6)/n;radial=np.cos(theta)*u+np.sin(theta)*v
   ld=unit(.35*d+.92*radial+[0,rng.uniform(-.13,.18),0]);ll=rng.uniform(.067,.117);blade(q,ld,ll,np.clip(ll*rng.uniform(.36,.47),.027,.05),shade)
 else:
  # At ~12–47cm shoot scale use two or three different photographed individual-leaf arrays.
  # The third plane exists only for a longer stem, from a different segment and direction.
  for h in range(3 if L>.5 else 2):
   theta=ang+h*2.39996;radial=np.cos(theta)*u+np.sin(theta)*v
   start=a+d*(.08*L*(h%2));card_patch(start,d,L*(.90 if h%2 else 1),radial,int(rng.integers(16)),rng.uniform(-.5,.5))
 if depth==0:
  for j in range(5):
   t=(j+.65)/5;theta=ang+j*2.39996;radial=np.cos(theta)*u+np.sin(theta)*v
   d2=unit(.47*d+.87*radial+[0,.14,0]);shoot(a+(b-a)*t,d2,rng.uniform(.31,.55),1,shade)
plan=json.load(open('aki-bark-r17/plan.json'))
total_length=0
for g,pl in zip(groups,plan):
 k=pl['cutLevel'];U,F,L,R,C=ringtop(g[3])
 if k<2:continue
 c=np.array(C[:k+1])*scale+position
 terminal=k==len(R)-1
 if not terminal:c=c[:-1] # avoid fresh cut collar
 if len(c)<3:continue
 runs=np.linalg.norm(np.diff(c,axis=0),axis=1);dist=np.r_[0,np.cumsum(runs)];total_length+=dist[-1]
 # only distal or fully grown healthy limbs, not entire trunk.
 start=max(.35,dist[-1]*(.37 if pl['component']==0 else .19))
 for t in np.arange(start,dist[-1]-.02,.105):
  i=np.clip(np.searchsorted(dist,t)-1,0,len(c)-2);a=c[i]+(c[i+1]-c[i])*((t-dist[i])/max(runs[i],1e-10))
  if a[1]<2.17:continue
  d=unit(c[i+1]-c[i]);u,v=basis(d);phase=rng.uniform(0,6.28)
  # differentiated clustered extension branches; multiple lateral shoots with air pockets.
  for j in range(5):
   theta=phase+j*2.39996;radial=np.cos(theta)*u+np.sin(theta)*v
   outward=unit(.30*d+.82*radial+[0,.17,0]);shoot(a,outward,rng.uniform(.44,.83),0,a[1]<4.3)
print('leaf count',len(records),'leaf tris',len(leaf.I),'wood tris',len(wood.I),'source branch length',total_length,flush=True)
j=copy.deepcopy(src.j);B=bytearray(src.b)
def view(a,target=None):
 data=a if isinstance(a,bytes) else a.tobytes();B.extend(b'\0'*((-len(B))%4));d={'buffer':0,'byteOffset':len(B),'byteLength':len(data)};B.extend(data)
 if target:d['target']=target
 j['bufferViews'].append(d);return len(j['bufferViews'])-1
def ac(a,typ,ct=5126,target=34962,bounds=False):
 a=np.asarray(a,dtype={5126:'<f4',5125:'<u4',5121:'u1'}[ct]);v=view(a,target);d={'bufferView':v,'componentType':ct,'count':len(a),'type':typ}
 if bounds:d['min']=a.min(0).tolist();d['max']=a.max(0).tolist()
 if ct==5121:d['normalized']=True
 j['accessors'].append(d);return len(j['accessors'])-1
texb=(O/'leaf-photo-reproject.png').read_bytes();imno=len(j['images']);j['images'].append({'name':'Poly Haven shrub_02 leaf surface, reprojected; CC0','mimeType':'image/png','bufferView':view(texb)});tx=len(j['textures']);j['textures'].append({'sampler':1,'source':imno})
mat=len(j['materials']);j['materials'].append({'name':'August yamazakura individual mature leaf | physical two-sided blade','doubleSided':True,'alphaMode':'MASK','alphaCutoff':.45,'pbrMetallicRoughness':{'baseColorTexture':{'index':tx},'roughnessFactor':.71,'metallicFactor':0,'baseColorFactor':[1,.98,.92,1]}})
j['materials'].append({'name':'August yamazakura fine lignified shoots and petioles','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.091,.057,.026,1],'metallicFactor':0,'roughnessFactor':.86}})
atlas=(O/'shoot-atlas.png').read_bytes();imno=len(j['images']);j['images'].append({'name':'16 mature cherry shoot leaf-group photo atlas','mimeType':'image/png','bufferView':view(atlas)});tx2=len(j['textures']);j['textures'].append({'sampler':1,'source':imno});j['materials'].append({'name':'Geometric fine shoots, local alternate leaf clusters','doubleSided':True,'alphaMode':'MASK','alphaCutoff':.45,'pbrMetallicRoughness':{'baseColorTexture':{'index':tx2},'roughnessFactor':.71,'metallicFactor':0,'baseColorFactor':[1,.98,.92,1]}})
receipts={}
def primitive(mesh,mt,name):
 P=((np.asarray(mesh.P)-position)/scale).astype('<f4');I=np.array(mesh.I,dtype=np.uint32);UV=np.asarray(mesh.U,dtype='<f4');C=np.dstack([]) if False else np.column_stack([np.clip(np.array(mesh.C)*232,0,255).astype(np.uint8),np.full(len(P),255,np.uint8)])
 T=P[I];N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);area=np.linalg.norm(N,axis=1)/2;ns=np.zeros_like(P)
 for i in range(3):np.add.at(ns,I[:,i],N)
 ns/=np.maximum(1e-20,np.linalg.norm(ns,axis=1,keepdims=True));assert np.min(np.linalg.norm(ns,axis=1))>.999
 UVT=UV[I];uvA=np.abs(np.cross(UVT[:,1]-UVT[:,0],UVT[:,2]-UVT[:,0]))/2
 assert area.min()>1e-11 and uvA.min()>1e-9
 # Test actual emitted triangle world coordinates against every surrounding source building envelope.
 Tw=T*scale+position;lo=Tw.min(1);hi=Tw.max(1);cross={i:int((((hi>=a)&(lo<=b)).all(1)).sum())for i,a,b in boxes};assert not any(cross.values()),cross
 receipts[name]={'vertices':len(P),'triangles':len(I),'minLocalArea':float(area.min()),'minUVArea':float(uvA.min()),'maxNormalError':float(np.abs(np.linalg.norm(ns,axis=1)-1).max()),'nearbyBuildingAABBOverlaps':cross,'minWorldY':float(Tw[:,:,1].min()),'surfaceAreaM2':float(np.linalg.norm(np.cross(Tw[:,1]-Tw[:,0],Tw[:,2]-Tw[:,0]),axis=1).sum()/2)}
 return {'attributes':{'POSITION':ac(P,'VEC3',bounds=True),'NORMAL':ac(ns,'VEC3'),'TEXCOORD_0':ac(UV,'VEC2'),'COLOR_0':ac(C,'VEC4',5121)},'indices':ac(I.ravel(),'SCALAR',5125,34963),'material':mt}
pr=j['meshes'][0]['primitives'];pr[1]=primitive(card,mat+2,'shootCards');pr.append(primitive(wood,mat+1,'twigs'));pr.append(primitive(leaf,mat,'leaf'))
assert pr[0]==src.j['meshes'][0]['primitives'][0]and pr[2]==src.j['meshes'][0]['primitives'][2]and bytes(B[:len(src.b)])==src.b
j['buffers'][0]['byteLength']=len(B);J=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();J+=b' '*((-len(J))%4);B+=b'\0'*((-len(B))%4);raw=struct.pack('<III',0x46546c67,2,28+len(J)+len(B))+struct.pack('<II',len(J),0x4e4f534a)+J+struct.pack('<II',len(B),0x004e4942)+B
dest=O/'yamazakura-i6-hybrid.glb.gz';dest.write_bytes(gzip.compress(raw,compresslevel=6,mtime=0))
sha=lambda b:hashlib.sha256(b).hexdigest()
rec={'sourceRawSha256':sha(src.raw),'rawSourceSha256':sha(raw),'gzipSha256':sha(dest.read_bytes()),'decodedBytes':len(raw),'transferBytes':dest.stat().st_size,'unchangedPlacement':row,'exactBarkAndCapPrimitivesAndOriginalBufferPrefix':True,'leaves':len(records),'cards':len(cards),'cardSizeMedianM':np.median(np.array(cards)[:,:2],0).tolist(),'cardSizeMaxM':np.max(np.array(cards)[:,:2],0).tolist(),'atlasSHA256':sha(atlas),'leafSizeM':{'min':np.min(np.array(records)[:,:2],0).tolist(),'median':np.median(np.array(records)[:,:2],0).tolist(),'max':np.max(np.array(records)[:,:2],0).tolist()},'geometry':receipts,'photoSource':'Poly Haven shrub_02 CC0, actual supplied fallback scan, reprojected','photoSha256':sha(texb),'minimumBuildingEnvelopeClearanceM':.025,'allOriginalCollidersUnchanged':True}
(O/'receipt.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec,indent=2))
