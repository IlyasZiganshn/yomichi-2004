"""Compare the adapted actual GLB, measured support geometry, actual existing
raw v4 fruit vertex data and the isolated staged manifest. No rendering."""
from pathlib import Path
import json,sys,hashlib,struct,math
import numpy as np
from PIL import Image
from io import BytesIO
R=Path(__file__).resolve().parent;src,staged,raw=[Path(x).resolve()for x in sys.argv[1:4]];pr=json.load(open(R/'export/provenance.json'));P=pr['adaptedGeometry'];sha=lambda b:hashlib.sha256(b).hexdigest()
def glb(f):
 b=f.read_bytes();assert b[:4]==b'glTF' and struct.unpack_from('<I',b,8)[0]==len(b);jlen=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+jlen]),memoryview(b)[28+jlen:]
def attrs(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt={5122:'<i2',5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];n={'VEC2':2,'VEC3':3,'SCALAR':1}[a['type']];return np.ndarray((a['count'],n),dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',n*np.dtype(dt).itemsize),np.dtype(dt).itemsize))
j,b=glb(R/'export/komatsu-worn-crates.glb');assert len(j['meshes'])==2 and len(j['images'])==3
stats=[]
for i,im in enumerate(j['images']):
 v=j['bufferViews'][im['bufferView']];image=bytes(b[v['byteOffset']:v['byteOffset']+v['byteLength']]);assert sha(image)==pr['materials'][i]['sha256'];a=np.asarray(Image.open(BytesIO(image)).convert('RGB'));stats.append(dict(name=im['name'],sha256=sha(image),medianRGB=np.median(a,axis=(0,1)).tolist(),size=a.shape[:2]))
tops=[]
for box in P['boxes']:
 if box['group'].endswith('outdoor stepped display top'):tops.append(box)
tops.sort(key=lambda v:v['bounds'][1][1]);assert [q['bounds'][1][1]for q in tops]==pr['shelfTopHeights']
origin=P['origin'];present=[]
for node in j['nodes']:
 m=j['meshes'][node['mesh']]['primitives'][0];p=attrs(j,b,m['attributes']['POSITION']).astype('f8')+origin;n=attrs(j,b,m['attributes']['NORMAL']);I=attrs(j,b,m['indices']).ravel();assert np.isfinite(p).all() and np.isfinite(n).all() and I.max()<len(p);assert len(I)%3==0;present.append(len(I)//3)
 # Verify material-mapped actual geometry has horizontal top surfaces at the exact positions.
 ordinary=np.all(np.isclose(n,[0,1,0]),axis=1)
 if node['mesh']==0:
  for v in tops:
   l,h=map(np.array,v['bounds']);q=p[ordinary & np.isclose(p[:,1],h[1],atol=1e-7)]
   assert len(q)>=6 and q[:,0].min()>=l[0]-1e-6 and q[:,0].max()<=h[0]+1e-6
d=json.load(open(raw/'imports/placements.json'));w=json.load(open(raw/'world.json'));fruit=[q for q in d['instances']if q['model']in ['market-momo','market-kosui']];assert len(fruit)==76
actualModels={}
for model in ('market-momo','market-kosui'):
 row=next(x for x in d['models']if x['id']==model);f=raw/'imports'/row['url'];q,a=glb(f);node=q['nodes'][0];m=q['meshes'][0]['primitives'][0];p=attrs(q,a,m['attributes']['POSITION']).astype('f8')*node.get('scale',[1,1,1]);actualModels[model]=p
heightErrors=[];edgeMargins=[]
for f in fruit:
 p=actualModels[f['model']]*f['scale'];a=f['yaw'];co=math.cos(a);si=math.sin(a);xyz=np.column_stack((co*p[:,0]+si*p[:,2],p[:,1],-si*p[:,0]+co*p[:,2]))+f['position'];tray=min(tops,key=lambda v:abs(v['bounds'][1][1]-xyz[:,1].min()));lo,hi=map(np.array,tray['bounds']);heightErrors.append(abs(xyz[:,1].min()-hi[1]));margin=min(xyz[:,0].min()-lo[0],hi[0]-xyz[:,0].max(),xyz[:,2].min()-lo[2],hi[2]-xyz[:,2].max());edgeMargins.append(margin)
assert max(heightErrors)<.000002 and min(edgeMargins)>.002
# Exact affected solids: three rear posts now physically under upper shelf; front posts stay.
post=P['solidReplacements'];rear=[q for q in post if q[1]<-63.4];front=[q for q in post if q[1]>-63.4];assert len(rear)==len(front)==3
contacts=[]
for group,top in [(front,tops[0]),(rear,tops[1])]:
 lo,hi=top['bounds']
 for x,z,a,b,h,l,name in group:
  assert lo[0]<=x-a/2<x+a/2<=hi[0] and lo[2]<=z-b/2<z+b/2<=hi[2];assert h>=lo[1] and h<=hi[1];contacts.append(round(h-lo[1],6))
s0=json.load(open(src/'prop-placements.json'));s1=json.load(open(staged/'prop-placements.json'));assert [q for q in s1['instances']if q['model']!=pr['id']]==s0['instances']
r0=json.load(open(src/'architecture-removals.json'));r1=json.load(open(staged/'architecture-removals.json'))
names=lambda v:set(v if isinstance(v,list)else [n for a in v.values()for n in a])
assert names(r1['objectNames'])-names(r0['objectNames'])==set(pr['sourceGeometry']['semanticGroups'])
assert not set(pr['preservedSemantics'])&names(r1['objectNames']);assert [q for q in s1['models']if q['id']!=pr['id']]==s0['models']
act=next(x for x in w['actions']if 'августовский прилавок'in x['label']);assert act['pos']==[-1.15,1.13,-62.72]
print(json.dumps({'scope':'actual GLB + measured semantic bounds + fruit vertices + isolated staged manifests; not a browser/optical acceptance','actualTriangles':present,'oldTrianglesReplaced':sum(pr['sourceGeometry']['semanticGroups'].values()),'sourceImages':stats,'actualFruitInstances':len(fruit),'maximumFruitContactErrorMetres':max(heightErrors),'minimumFruitFootprintMarginMetres':min(edgeMargins),'shelfTopHeights':pr['shelfTopHeights'],'priceCardsAndYenRetained':True,'originalFruitPlacementsIdentical':True,'supportOverlapMetres':contacts,'unchangedAction':act,'exactOtherModelPlacements':True,'newSolids':post},ensure_ascii=False,indent=2))
