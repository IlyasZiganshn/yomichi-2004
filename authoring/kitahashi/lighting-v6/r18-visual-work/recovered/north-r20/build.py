"""Source-bound native north-side rain-screen and drainage detail; isolated, not installed."""
from pathlib import Path
import numpy as np,math,json,struct,gzip,hashlib,random,collections
ROOT=Path('r19-visual');OUT=Path('north-r20');sha=lambda x:hashlib.sha256(x).hexdigest()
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
D={'asset':{'version':'2.0','generator':'Yomichi source-bound timber rainscreen / 105mm eave drainage'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Kosen north existing house weather-side detail'}],'meshes':[{'primitives':[]}],'buffers':[{}],'bufferViews':[],'accessors':[],'images':ims,'textures':[{'source':k,'sampler':0}for k in range(3)],'samplers':[{'minFilter':9987,'magFilter':9729,'wrapS':10497,'wrapT':10497}],'materials':[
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
   uv=face_uv(np.array(p)) if face_uv and ax==0 and sg<0 else None
   quad(m,p,uv,tag)
# 6.26m continuous, individual 138mm weatherboards. Backs enter substrate 1mm,
# exposed relief ~19–22mm, actual 1.8mm gaps. UV crop lies strictly inside
# original 2m-wide photo board, no painted seam introduced in the geometry.
rng=random.Random(20040816);z0=-50.06;z1=-43.80;n=45;w=(z1-z0)/n;seams=[0,.145,.29,.433,.577,.727,.876,1.]
for k in range(n):
 a=z0+k*w+.0009;b=z0+(k+1)*w-.0009;u=rng.choice(range(7));offset=seams[u]+.025+rng.random()*.018;vy=rng.random()*.20
 assert offset+(b-a)/2<seams[u+1]-.009
 def uv(p,a=a,offset=offset,vy=vy):return np.stack((offset+(p[:,2]-a)/2,vy+(1.10-p[:,1])/2),1)
 x=4.719+rng.uniform(-.0015,.0015)
 box(0,[x,.195,a],[4.741,1.10,b],'individual timber board',skip=[(0,1)],face_uv=uv)
# Drip rail, siding bottom weather clearance. Avoid covering source wall beyond its exact endpoints.
box(0,[4.698,1.10,z0-.006],[4.741,1.148,z1+.006],'top drip trim',skip=[(0,1)])
# Half-round gutter (105mm) on actual low eave, x4.43..11.30; outer rim below fascia.
# Taper 5 mm per metre toward collector at west. Outer/inner shell with open top.
xs=(4.43,11.30);cy=(3.503,3.53735);cz=-43.22;N=24
def ring(x,y,r):return np.array([[x,y-r*math.sin(math.pi*k/N),cz+r*math.cos(math.pi*k/N)]for k in range(N+1)])
# Aperture for the collector: actual open hole in the low end, not a pipe
# terminating against an intact trough. The short molded outlet transitions
# the rectangular opening into the circular 60mm downpipe.
cuts=[xs[0],4.474,4.546,xs[1]]
rings=[(ring(x,cy[0]+.005*(x-xs[0]),.0525),ring(x,cy[0]+.005*(x-xs[0]),.0495))for x in cuts]
def oriented(m,p,normal,tag):
 p=np.array(p);n=np.cross(p[1]-p[0],p[2]-p[0])
 if np.dot(n,normal)<0:p=p[::-1]
 quad(m,p,tag=tag)
for seg in range(3):
 o0,i0=rings[seg];o1,i1=rings[seg+1]
 for k in range(N):
  if seg==1 and 6<=k<18:continue
  rad=np.array([0,(o0[k][1]+o0[k+1][1])/2-(cy[0]+.005*(cuts[seg]-xs[0])),(o0[k][2]+o0[k+1][2])/2-cz])
  oriented(1,[o0[k],o0[k+1],o1[k+1],o1[k]],rad,'gutter outer shell')
  oriented(1,[i0[k],i0[k+1],i1[k+1],i1[k]],-rad,'gutter inner shell')
 for k in [0,N]:quad(1,[o0[k],o1[k],i1[k],i0[k]],tag='gutter rim thickness')
# Close axial ends with half-disc caps, actual solid 3mm material.
for (o,i),sg in [(rings[0],-1),(rings[-1],1)]:
 y=o[0,1];x=o[0,0];center=np.array([x,y,cz]);normal=np.array([sg,0,0])
 for k in range(N):
  a=[center,o[k],o[k+1]]
  if np.dot(np.cross(a[1]-a[0],a[2]-a[0]),normal)<0:a=a[::-1]
  tri(1,a,[[.5,.5],[0,0],[1,0]],'gutter end cap')
# The rectangular curved hole is bounded by 28 exact inner-ring vertices.
# A ruled funnel connects it to the circular mouth, open on both ends.
A=rings[1][1];C=rings[2][1]
rim=np.concatenate([A[6:19],C[6:19][::-1]])
center=np.array([4.51,3.428,cz]);phi=np.arctan2(rim[:,2]-cz,rim[:,0]-4.51)
bottom=np.stack([center[0]+.030*np.cos(phi),np.full(len(phi),center[1]),center[2]+.030*np.sin(phi)],axis=1)
for k in range(len(rim)):
 l=(k+1)%len(rim);a=[rim[k],rim[l],bottom[l],bottom[k]]
 # different radii but identical radial ordering; outward shell
 normal=np.mean(a,0)-center;normal[1]=.08
 oriented(1,a,normal,'open collector transition')
# Eave brackets: 8 thin fasteners attached to the exact fascia (outer z=-43.282).
for x in np.linspace(4.56,11.15,9):
 y=cy[0]+(x-xs[0])*.005
 box(2,[x-.013,y-.070,-43.287],[x+.013,y-.057,-43.18],'gutter support')
 box(2,[x-.013,y-.057,-43.287],[x+.013,y+.038,-43.279],'fascia fixing')
# Drain route 60mm from low west-side collector, bent under the roof to side wall.
# Ring frames use constant lateral basis (mostly in yz, x constant) plus tangent.
path=np.array([[4.51,3.428,-43.22],[4.51,3.40,-43.22],[4.54,3.35,-43.24],[4.60,3.31,-43.34],[4.648,3.28,-43.57],[4.65,3.23,-43.76],[4.65,3.18,-43.85],[4.65,3.08,-43.86],[4.65,.37,-43.86],[4.645,.29,-43.86],[4.60,.24,-43.86],[4.54,.22,-43.86]])
def tube_path(points,r,m,tag):
 rings=[]
 for i,p in enumerate(points):
  axis=unit(points[min(i+1,len(points)-1)]-points[max(i-1,0)])
  basis=unit(np.cross(axis,[1.,0,0]));other=unit(np.cross(axis,basis))
  rings.append(np.array([p+r*(basis*math.cos(k*2*math.pi/20)+other*math.sin(k*2*math.pi/20))for k in range(20)]))
 for i in range(len(rings)-1):
  for k in range(20):
   a=[rings[i][k],rings[i][(k+1)%20],rings[i+1][(k+1)%20],rings[i+1][k]]
   mid=np.mean(a,0)-(points[i]+points[i+1])/2
   if np.dot(np.cross(a[1]-a[0],a[2]-a[0]),mid)<0:a=a[::-1]
   quad(m,a,tag=tag)
 # open mouth, dark actual interior wall collar near endpoint; no face closing the outlet.
tube_path(path,.030,1,'continuous 60mm downpipe')
# Downpipe straps and exact wall anchors away from board faces.
for y in [.57,1.85,2.95]:
 box(2,[4.678,y-.014,-43.88],[4.741,y+.014,-43.84],'downpipe anchor')
 # thin paired clamp silhouette, closed boxes with source-contact only
 box(2,[4.614,y-.014,-43.895],[4.625,y+.014,-43.825],'downpipe clip outside')
 box(2,[4.625,y-.014,-43.895],[4.678,y+.014,-43.886],'downpipe clip lower flange')
 box(2,[4.625,y-.014,-43.834],[4.678,y+.014,-43.825],'downpipe clip upper flange')
# GLB: world coordinates, identity instance.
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
p=OUT/'north-rain-detail.glb';p.write_bytes(glb);gz=gzip.compress(glb,6,mtime=0);(OUT/'north-rain-detail.glb.gz').write_bytes(gz)
a=np.array(allp);report={'sourceNativeSHA256':sha(raw),'sourceFaceIds':ids,'verifiedSourceFaceCoordinates':{str(i):V[i].tolist()for i in ids},'retainsOriginalGeometry':True,'newTriangles':int(sum(tags.values())),'components':dict(tags),'bounds':[a.min(0).tolist(),a.max(0).tolist()],'rawSHA256':sha(glb),'gzipSHA256':sha(gz),'rawBytes':len(glb),'gzipBytes':len(gz),'placement':{'model':'north-rain-detail','position':[0,0,0],'scale':[1,1,1]},'materialProvenance':{'old_planks_02':'Rob Tuytel, CC0, actual source 2m wide, https://polyhaven.com/a/old_planks_02','sourceMaps':[{i['name']:Path(i['uri']).stem}for i in ims],'architecturalReferences':['https://www.city.kyoto.lg.jp/tokei/cmsfiles/contents/0000291/291405/guidebook.pdf','https://www.city.kyoto.lg.jp/toshi/cmsfiles/contents/0000281/281612/00ponto_guideline.pdf','https://sumai.panasonic.jp/amatoi/naruhodo/50ayumi/']},'scope':'isolated offline detail; source geometry/ground contacts, final validation, actual visual and fresh lighting required before installation'}
(OUT/'receipt.json').write_text(json.dumps(report,indent=2));print('generated',report['newTriangles'],report['bounds'],report['rawSHA256'])
