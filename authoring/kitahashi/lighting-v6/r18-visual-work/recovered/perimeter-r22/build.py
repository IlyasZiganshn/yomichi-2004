"""Source-bound native north-side rain-screen and drainage detail; isolated, not installed."""
from pathlib import Path
import numpy as np,math,json,struct,gzip,hashlib,random,collections
ROOT=Path('r19-visual');OUT=Path('perimeter-r22');sha=lambda x:hashlib.sha256(x).hexdigest()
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
D={'asset':{'version':'2.0','generator':'Yomichi period southern district property boundaries'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Actual south residential parcel edge joinery'}],'meshes':[{'primitives':[]}],'buffers':[{}],'bufferViews':[],'accessors':[],'images':ims,'textures':[{'source':k,'sampler':0}for k in range(3)],'samplers':[{'minFilter':9987,'magFilter':9729,'wrapS':10497,'wrapT':10497}],'materials':[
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
# Isolated source terrain context; do not shadow its owner and triangle arrays.
G={};exec(Path('south-r20/grade_junction3.py').read_text().split('def densify')[0],G);H=G['height']
plan=json.load(open(OUT/'plan2.json'))
rng=random.Random(20040816);coll=[];bays=[];joins=[];postPositions=set();existingGatePosts={(-39.75,17.65),(-34.55,17.65)}
def obbox(m,O,e,n,lo,hi,tag,wood=False):
 lo=np.array(lo);hi=np.array(hi);assert np.all(hi>lo)
 for ax in range(3):
  ab=(ax+1)%3;ac=(ax+2)%3
  for sg in [-1,1]:
   p=[]
   for a,b in [(0,0),(1,0),(1,1),(0,1)]:
    q=lo.copy();q[ax]=hi[ax]if sg>0 else lo[ax];q[ab]=hi[ab]if a else lo[ab];q[ac]=hi[ac]if b else lo[ac];p.append(q)
   if sg<0:p=p[::-1]
   p=np.array(p);world=np.column_stack([O[0]+e[0]*p[:,0]+n[0]*p[:,2],p[:,1],O[1]+e[1]*p[:,0]+n[1]*p[:,2]])
   if wood and ax==2:
    u0=.014+.14*rng.randrange(7);v0=rng.uniform(.03,.19);uv=np.column_stack([u0+(p[:,0]-lo[0])/2,v0+(hi[1]-p[:,1])/2]);quad(m,world,uv,tag)
   else:quad(m,world,None,tag)
def base_y(O,e,n,u0,u1,r):
 vals=[]
 for u in np.linspace(u0,u1,max(3,math.ceil((u1-u0)/.12)+1)):
  for w in [-r,0,r]:
   q=O+e*u+n*w;y,o=H(*q);assert y is not None,(q,o);vals.append(y)
 return min(vals),max(vals)
def panel(O,e,n,u0,u1,style,seg):
 # Each lot bay is physically graded: lower footing embedded in actual
 # substrate; top rails use distinct bay-level elevations, visible step
 # joints at posts as in masonry/cedar street frontages.
 g0,g1=base_y(O,e,n,u0,u1,.085);base=g1+.07;length=u1-u0
 if length<.06:return
 if style=='cedar':
  top=base+1.20
  # Actual low concrete sill prevents floating lower edge on sloped ground.
  s0=u0; s1=u1
  if min(math.dist(O+e*u0,g)for g in existingGatePosts)<.15:s0+=.03
  if min(math.dist(O+e*u1,g)for g in existingGatePosts)<.15:s1-=.03
  if s1>s0+.01:obbox(1,O,e,n,[s0,g0-.025,-.075],[s1,base,.075],'concrete sill')
  for y in [base+.15,top-.10]:obbox(0,O,e,n,[u0,y-.027,.018],[u1,y+.027,.048],'timber back rail')
  N=max(1,round(length/.103));w=length/N
  for i in range(N):
   a=u0+i*w+.003;b=u0+(i+1)*w-.003
   if b-a>.008:obbox(0,O,e,n,[a,base+.045,-.021],[b,top+rng.uniform(-.003,.003),.018],'individual vertical cedar boards',wood=True)
  obbox(0,O,e,n,[u0,top+.005,-.045],[u1,top+.035,.055],'splayed timber cap')
 else:
  top=base+(.57 if style=="lowblock" else 1.14)
  # Individual block units plus recessed mortar backing. 6 rows,
  # 390x190mm typical post-war Japanese masonry unit proportions.
  obbox(1,O,e,n,[u0,g0-.027,-.085],[u1,base,.085],'buried concrete footing')
  obbox(1,O,e,n,[u0,base,-.057],[u1,top,.057],'recessed mortar core')
  rows=3 if style=="lowblock" else 6;h=(top-base)/rows
  for r in range(rows):
   # Stagger bonded block faces, no procedural painted seams.
   cuts=[u0];start=u0+(.195 if r%2 else .39)
   while start<u1-.035:cuts.append(start);start+=.39
   cuts.append(u1)
   for a,b in zip(cuts,cuts[1:]):
    if b-a<.014:continue
    for side in [-1,1]:
     w0,w1=(-.074,-.057)if side<0 else(.057,.074)
     obbox(1,O,e,n,[a+.004,base+r*h+.004,w0],[b-.004,base+(r+1)*h-.004,w1],'individual bonded concrete block faces')
  obbox(1,O,e,n,[u0,top+.003,-.093],[u1,top+.055,.093],'projecting concrete rain cap')
 a=O+e*u0;b=O+e*u1
 coll.append({'a':a.tolist(),'b':b.tolist(),'radiusM':.08,'bottomM':g0-.027,'topM':top+.055,'source':'actual visible '+style+' property boundary','segmentIndex':seg})
 bays.append({'segment':seg,'style':style,'a':a.tolist(),'b':b.tolist(),'groundMin':g0,'groundMax':g1,'gradeStep':g1-g0,'top':top})
def post(O,e,n,u,style,seg):
 q=O+e*u;key=tuple(np.round(q,3))
 if key in postPositions or min(math.dist(key,g)for g in existingGatePosts)<.151:return
 postPositions.add(key);y0,y1=base_y(O,e,n,u-.075,u+.075,.075);base=y1+.07
 obbox(1,O,e,n,[u-.08,y0-.025,-.08],[u+.08,base,.08],'post footing')
 if style=='cedar':
  obbox(0,O,e,n,[u-.046,base-.005,-.046],[u+.046,base+1.30,.046],'cedar post')
  obbox(0,O,e,n,[u-.055,base+1.30,-.055],[u+.055,base+1.335,.055],'cedar post cap')
 else:
  ph=.60 if style=='lowblock' else 1.225
  obbox(1,O,e,n,[u-.08,base,-.08],[u+.08,base+ph,.08],'concrete pier')
  obbox(1,O,e,n,[u-.09,base+ph+.002,-.09],[u+.09,base+ph+.04,.09],'concrete pier cap')
for s in plan['segments']:
 i=s['i'];O=np.array(s['a']);v=np.array(s['b'])-O;length=np.linalg.norm(v);e=v/length;n=np.array([-e[1],e[0]])
 if 'REJECT' in ' '.join(s['classification']):raise RuntimeError(s)
 if i==3:continue # built separately exact cedar gate; retained.
 # Split into open spans at source structures. Ends are tested against actual
 # source mesh separately. Need physical seal via source outer wall at joins,
 # never invisible collision to skip missing geometry.
 points=s['samples'];opened=[q[4] in ['open private lot frontage','source support contact']for q in points];N=len(points)-1;spans=[];a=None
 for k,ok in enumerate(opened+[False]):
  if ok and a is None:a=k
  if not ok and a is not None:
   spans.append((max(0,(a-.45)/N*length),min(length,(k-.55)/N*length)));a=None
 styles={0:'cedar',1:'cedar',2:'cedar',4:'cedar',5:'cedar',6:'block',7:'block',8:'block',9:'cedar',10:'block',11:'block',12:'cedar',13:'block',14:'cedar',15:'cedar',16:'block',17:'block',18:'cedar',19:'cedar',20:'block',21:'cedar',22:'cedar',23:'block',24:'cedar',25:'cedar',26:'cedar',27:'cedar',28:'lowblock',29:'lowblock',30:'cedar'}
 style=styles[i]
 for a,b in spans:
  # Exact measured old-source obstruction trims: avoid interpenetrating actual
  # house/wall geometry while maintaining narrow existing wall join gaps.
  if i==2 and b<.30:continue
  if i==2:b=min(b,length-.045)
  if i==4:a=max(a,.045)
  if i==7:b=min(b,length-.13)
  if i==8 and a<.5:a=max(a,.24)
  if i==13 and a<.1:b=min(b,.555)
  if i==13 and .5<a<2:a=max(a,.92);b=min(b,1.29)
  if i==26:a=max(a,1.20)
  if i==27:b=min(b,3.22)
  if b-a<.11:continue
  Nbay=max(1,math.ceil((b-a)/1.85));ps=np.linspace(a,b,Nbay+1);joins.append({'segment':i,'points':[(O+e*a).tolist(),(O+e*b).tolist()],'style':style})
  for u in ps:post(O,e,n,float(u),style,i)
  for u,v in zip(ps,ps[1:]):
   pad=.047 if style=='cedar' else .079
   if v-u>2*pad+.03:panel(O,e,n,float(u+pad),float(v-pad),style,i)
# Save exact world-space mesh, source audit and physical collider plan.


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
p=OUT/'residential-parcel-edges.glb';p.write_bytes(glb);gz=gzip.compress(glb,6,mtime=0);(OUT/'residential-parcel-edges.glb.gz').write_bytes(gz)
a=np.array(allp);report={'sourcePlanSHA256':sha((OUT/'plan2.json').read_bytes()),'newTriangles':int(sum(tags.values())),'components':dict(tags),'bounds':[a.min(0).tolist(),a.max(0).tolist()],'rawSHA256':sha(glb),'gzipSHA256':sha(gz),'rawBytes':len(glb),'gzipBytes':len(gz),'panelBays':bays,'sourceOpenSpanJoins':joins,'postPositions':[list(q)for q in sorted(postPositions)],'proposedColliders':coll,'placement':{'model':'residential-parcel-edges','position':[0,0,0],'scale':[1,1,1]},'scope':'offline physically modeled public/private parcel boundary draft. Exact old source intersections, road and pedestrian clearance and physical seal must pass; no collision-only perimeter.'}
(OUT/'receipt.json').write_text(json.dumps(report,indent=2));print('generated',report['newTriangles'],len(bays),len(joins),report['bounds'],report['rawSHA256'])
