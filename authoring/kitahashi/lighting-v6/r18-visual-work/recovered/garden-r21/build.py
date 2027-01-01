"""Source-bound native north-side rain-screen and drainage detail; isolated, not installed."""
from pathlib import Path
import numpy as np,math,json,struct,gzip,hashlib,random,collections
ROOT=Path('r19-visual');OUT=Path('garden-r21');sha=lambda x:hashlib.sha256(x).hexdigest()
raw=gzip.decompress((ROOT/'scene.bin.gz').read_bytes())
V=np.ndarray((len(raw)//28,3),dtype='<f4',buffer=raw,strides=(28,4)).reshape(-1,3,3)
ids=[13282,13283,13284,13285,13286,13287,13328,13329,13398,13399,13400,13401,13402,13403,13636,13637]
assert np.allclose(V[13286:13288,:,0],4.74,atol=1e-5)
assert np.allclose(V[13286:13288,:,1].min(),.14,atol=1e-5)
assert np.allclose(V[13286:13288,:,1].max(),3.57,atol=1e-5)
# Retain all native triangles. Materials bind exact existing CC0 source maps.
source=gzip.decompress((ROOT/'imports/architecture/kyoto-south-r16.glb.gz').read_bytes());s=json.loads(source[20:20+struct.unpack_from('<I',source,12)[0]])
ims=[i for i in s['images'] if i.get('name','').startswith('old_planks_02 ')]
ims=sorted(ims,key=lambda x:['diff','arm','nor_gl'].index(x['name'].split()[-1]))
assert len(ims)==3
for i in ims:
 p=ROOT/'imports/facade-model-maps'/Path(i['uri']).name;assert sha(p.read_bytes())==p.stem
# authorship metadata retained from originating GLB image bindings.
D={'asset':{'version':'2.0','generator':'Yomichi period western private lot frontage'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Private western lot cedar screen and closed gate'}],'meshes':[{'primitives':[]}],'buffers':[{}],'bufferViews':[],'accessors':[],'images':ims,'textures':[{'source':k,'sampler':0}for k in range(3)],'samplers':[{'minFilter':9987,'magFilter':9729,'wrapS':10497,'wrapT':10497}],'materials':[
 {'name':'Old planks 02, aged timber, CC0 scanned actual 2m', 'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':1},'baseColorFactor':[.83,.79,.73,1],'metallicFactor':0,'roughnessFactor':1},'normalTexture':{'index':2,'scale':.38},'occlusionTexture':{'index':1,'strength':.3}},
 {'name':'Brown PVC gutter and downpipe, semi-matte dielectric','pbrMetallicRoughness':{'baseColorFactor':[.098,.072,.053,1],'metallicFactor':0,'roughnessFactor':.64}},
 {'name':'Weathered galvanized clip coated dark gray','pbrMetallicRoughness':{'baseColorFactor':[.105,.11,.108,1],'metallicFactor':.25,'roughnessFactor':.62}}
]}
B=bytearray();batches=collections.defaultdict(list);tags=collections.Counter()
def unit(x):return x/np.linalg.norm(x)
def tri(m,p,uv,tag):
 p=np.array(p,float);u=np.array(uv,float);n=np.cross(p[1]-p[0],p[2]-p[0]);assert np.linalg.norm(n)>1e-10
 # Derive tangent in same metric UV basis, exact per planar face.
 du=u[1]-u[0];dv=u[2]-u[0];det=du[0]*dv[1]-du[1]*dv[0];assert abs(det)>1e-10
 N=unit(n);T=unit(((p[1]-p[0])*dv[1]-(p[2]-p[0])*du[1])/det);T=unit(T-N*np.dot(T,N));bb=((p[2]-p[0])*du[0]-(p[1]-p[0])*dv[0])/det;sgn=1 if np.dot(np.cross(N,T),bb)>0 else -1
 batches[m].append((p,np.tile(N,(3,1)),u,np.tile([*T,sgn],(3,1))));tags[tag]+=1
def quad(m,p,uv=None,tag='component'):
 p=np.array(p,float)
 if uv is None:
  a=unit(p[1]-p[0]);n=unit(np.cross(p[1]-p[0],p[2]-p[0]));b=unit(np.cross(n,a));uv=np.stack((p@a,p@b),axis=1)/2
 uv=np.array(uv,float)
 for q in [[0,1,2],[0,2,3]]:tri(m,p[q],uv[q],tag)
def box(m,lo,hi,tag,skip=(),face_uv=None):
 lo=np.array(lo);hi=np.array(hi);assert np.all(hi>lo)
 for ax in range(3):
  ab=(ax+1)%3;ac=(ax+2)%3
  for sg in [-1,1]:
   if (ax,sg) in skip:continue
   p=[]
   for a,b in [(0,0),(1,0),(1,1),(0,1)]:
    q=lo.copy();q[ax]=hi[ax]if sg>0 else lo[ax];q[ab]=hi[ab]if a else lo[ab];q[ac]=hi[ac]if b else lo[ac];p.append(q)
   if sg<0:p=p[::-1]
   uv=face_uv(np.array(p)) if face_uv and ax==2 else None
   quad(m,p,uv,tag)
# Actual material source from measured road package, scanned concrete.
srcraw=gzip.decompress((ROOT/'imports/infra/district-road.glb.gz').read_bytes());src=json.loads(srcraw[20:20+struct.unpack_from('<I',srcraw,12)[0]])
m=json.loads(json.dumps(src['materials'][1]));refs=[m['pbrMetallicRoughness']['baseColorTexture'],m['pbrMetallicRoughness']['metallicRoughnessTexture'],m['normalTexture']];rebase={}
for b in refs:
 old=b['index']
 if old not in rebase:
  tt=json.loads(json.dumps(src['textures'][old]));im=src['images'][tt['source']];p=ROOT/'imports/facade-model-maps'/Path(im['uri']).name;assert sha(p.read_bytes())==p.stem
  tt['source']=len(D['images']);tt['sampler']=0;D['images'].append(im);rebase[old]=len(D['textures']);D['textures'].append(tt)
 b['index']=rebase[old]
D['materials'][1]=m
plan=json.load(open(OUT/'frontage-plan.json'))['segments'][0];samples=np.array([q[:3]for q in plan['sourceGroundSamples']]);z=17.65
def y(x):return float(np.interp(x,samples[:,0],samples[:,2]))
posts=[-39.75,-38.42,-36.49,-34.55];coll=[]
for x in posts:
 g=y(x);lo=min(y(x-.08),y(x+.08))-.014;hi=max(y(x-.08),y(x+.08))+.075
 box(1,[x-.085,lo,z-.085],[x+.085,hi,z+.085],'individual concrete footing')
 box(0,[x-.048,hi-.006,z-.048],[x+.048,g+1.38,z+.048],'graded timber post')
 box(0,[x-.058,g+1.355,z-.058],[x+.058,g+1.401,z+.058],'chamfered protective post cap')
 coll.append([x,z,.17,.17,1.42,g,'private timber fence post'])
# Individual panels graded separately, no decal or painted repetitive stripe.
rng=random.Random(20040816)
for lane,(x1,x2) in enumerate(zip(posts,posts[1:])):
 a=x1+.052;b=x2-.052;g0=max(y(a),y(b));floor=g0+.12;top=g0+1.29
 if lane==1:spans=[(a,(a+b)/2-.012),((a+b)/2+.012,b)]
 else:spans=[(a,b)]
 for si,(u,v) in enumerate(spans):
  # timber board width ~93mm and vent gaps, slightly varying source crop.
  n=max(3,round((v-u)/.105));w=(v-u)/n
  for i in range(n):
   l=u+i*w+.0045;r=u+(i+1)*w-.0045;gy=floor+rng.uniform(0,.005);h=top+rng.uniform(-.004,.004);tex=rng.randrange(7)*.14+.012;vy=rng.uniform(.025,.20)
   def uv(p,l=l,tex=tex,vy=vy):return np.stack([tex+(p[:,0]-l)/2,vy+(h-p[:,1])/2],axis=1)
   box(0,[l,gy,z-.021],[r,h,z+.021],'individual cedar slat',face_uv=uv)
  # Actual top/bottom rail behind slats, hidden joining surfaces transverse.
  for gy in [floor+.095,top-.11]:box(0,[u,gy-.032,z+.021],[v,gy+.032,z+.054],'rear structural rail')
  if lane==1:
   for x in [u+.018,v-.018]:box(0,[x-.021,floor,z+.021],[x+.021,top,z+.061],'gate leaf stile')
   # Mortised iron hinge straps on the actual visible outer face.
   x=u+.04 if si==0 else v-.04
   for gy in [floor+.11,top-.13]:box(2,[x-.058,gy-.017,z-.028],[x+.058,gy+.017,z-.021],'gate hinge strap')
   x=v-.075 if si==0 else u+.075
   box(2,[x-.012,floor+.56,z-.045],[x+.012,floor+.64,z-.021],'worn gate pull')
  coll.append([(u+v)/2,z,v-u,.108,top-floor,floor,'closed private cedar gate'if lane==1 else 'private cedar screen'])
# World-space identity mesh; preserve real material source maps.

allp=[]
def accessor(a,typ,target):
 a=np.ascontiguousarray(a);B.extend(b'\0'*((-len(B))%4));o=len(B);b=a.tobytes();B.extend(b);v=len(D['bufferViews']);D['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(b),'target':target})
 q={'bufferView':v,'componentType':5126 if a.dtype.kind=='f'else 5125,'count':len(a),'type':typ}
 if typ=='VEC3':q.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 j=len(D['accessors']);D['accessors'].append(q);return j
for m,records in batches.items():
 p,nn,uv,tan=[np.concatenate([r[k]for r in records]).astype('<f4')for k in range(4)];allp.extend(p);ix=np.arange(len(p),dtype='<u4')
 attrs={'POSITION':accessor(p,'VEC3',34962),'NORMAL':accessor(nn,'VEC3',34962),'TEXCOORD_0':accessor(uv,'VEC2',34962),'TANGENT':accessor(tan,'VEC4',34962)}
 D['meshes'][0]['primitives'].append({'attributes':attrs,'indices':accessor(ix,'SCALAR',34963),'material':m,'mode':4})
D['buffers'][0]['byteLength']=len(B);j=json.dumps(D,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*((-len(j))%4)
glb=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+B
p=OUT/'west-private-frontage.glb';p.write_bytes(glb);gz=gzip.compress(glb,6,mtime=0);(OUT/'west-private-frontage.glb.gz').write_bytes(gz)
a=np.array(allp);report={'sourcePlanSHA256':sha((OUT/'frontage-plan.json').read_bytes()),'newTriangles':int(sum(tags.values())),'components':dict(tags),'bounds':[a.min(0).tolist(),a.max(0).tolist()],'rawSHA256':sha(glb),'gzipSHA256':sha(gz),'rawBytes':len(glb),'gzipBytes':len(gz),'proposedColliders':coll,'placement':{'model':'west-private-frontage','position':[0,0,0],'scale':[1,1,1]},'scope':'offline geometry anchored to source terrain, not admitted navigation; exact intersection and final route/visual validation required'}
(OUT/'receipt.json').write_text(json.dumps(report,indent=2));print('generated',report['newTriangles'],report['bounds'],report['rawSHA256'])
