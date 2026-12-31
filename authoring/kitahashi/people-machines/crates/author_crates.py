"""Rebuild the original measured Komatsu timber display/stock crates using
actual CC0 metric photogrammetric rough_wood PBR maps. No coloration/desaturation.
Usage: python author_crates.py <source project root>
"""
from pathlib import Path
import sys,math,gzip,json,hashlib,struct,itertools,collections,random
import numpy as np
R=Path(__file__).resolve().parent;S=Path(sys.argv[1]).resolve();M=S/'authoring/kitahashi/manifests';E=R/'export';E.mkdir(exist_ok=True)
prefix='Komatsu family fruit shop | '
NAMES=[prefix+x for x in ('shop display trestle','outdoor stepped display top','low front crate lip','higher rear crate lip','separate seasonal tray divider','rear stock crates bottom','rear stock crates slatted front/back','rear stock crates slatted ends','rear stock crates cleat')]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=S/'sources/northlane.json.gz';records=json.load(gzip.open(source,'rt'))['geo'];groups=collections.defaultdict(list)
for r in records:
 if r[3] in NAMES:groups[r[3]].append(r)
assert set(groups)==set(NAMES)
names=json.load(open(M/'names.json'));ids=np.frombuffer(gzip.decompress((M/'ids.u16.gz').read_bytes()),dtype='<u2')
counts={n:int(np.count_nonzero(ids==names.index(n)))for n in NAMES}
manifest=json.load(open(S/'authoring/architecture/next-materials/manifest.json'));sources=[next(x for x in manifest if x['id']=='rough_wood'and x['channel']==ch) for ch in ['Diffuse','nor_gl','arm']]
for t in sources:
 f=S/'sources/scans'/t['file'];assert sha(f)==t['sha256'],f;assert t['license']=='CC0-1.0' and t['dimensions_metres']==[.5,.5]
origin=np.array([-1.1,0.,-63.19]);rng=random.Random(20040810);output=[[],[]];boxes=[];supports=[];oldBoxes=[]
def bevel(lo,hi,rad,name,kind,adjustment='original dimensions'):
 lo=np.array(lo,dtype='f8');hi=np.array(hi,dtype='f8');dim=hi-lo;rad=min(rad,min(dim)*.16)
 assert np.all(dim>rad*2)
 mid=(lo+hi)/2;grain=int(np.argmax(dim));off=np.array([rng.random(),rng.random()]);faces=[]
 def v(fixes):
  return np.array([fixes.get(i,mid[i])for i in range(3)])
 def end(i,s,r=0):return lo[i]+r if s<0 else hi[i]-r
 def face(pts,n):
  n=np.asarray(n,dtype='f8');n/=np.linalg.norm(n)
  if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),n)<0:pts=pts[::-1]
  a=int(np.argmax(abs(n)));proj=[i for i in range(3)if i!=a]
  va=grain if grain!=a else max(proj,key=lambda x:dim[x]);ua=next(i for i in proj if i!=va)
  for k in range(1,len(pts)-1):
   A=np.array([pts[0],pts[k],pts[k+1]]);assert np.dot(np.cross(A[1]-A[0],A[2]-A[0]),n)>1e-12
   U=np.column_stack(((A[:,ua]-lo[ua])/.5,(A[:,va]-lo[va])/.5))+off
   faces.append((A-origin,np.tile(n,(3,1)),U))
 for a in range(3):
  b,c=[i for i in range(3)if i!=a]
  for s in (-1,1):
   pts=[v({a:end(a,s),b:end(b,j,rad),c:end(c,k,rad)})for j,k in [(-1,-1),(1,-1),(1,1),(-1,1)]]
   n=np.eye(3)[a]*s;face(pts,n)
 for a,b in itertools.combinations(range(3),2):
  c=next(i for i in range(3)if i not in (a,b))
  for sa,sb in itertools.product((-1,1),repeat=2):
   pts=[]
   for sc,j in [(-1,0),(-1,1),(1,1),(1,0)]:
    pts.append(v({a:end(a,sa,rad if j else 0),b:end(b,sb,0 if j else rad),c:end(c,sc,rad)}))
   n=np.eye(3)[a]*sa+np.eye(3)[b]*sb;face(pts,n)
 for signs in itertools.product((-1,1),repeat=3):
  pts=[v({j:end(j,signs[j],0 if j==a else rad)for j in range(3)})for a in range(3)]
  face(pts,np.array(signs))
 P=np.concatenate([q[0] for q in faces]);assert len(P)==132
 assert np.max(abs(P.min(0)+origin-lo))<1e-8 and np.max(abs(P.max(0)+origin-hi))<1e-8
 # Verify the beveled boundary is closed (shared edges 2), one convex solid.
 edges=collections.Counter()
 for A,N,U in faces:
  for a,b in zip(A,np.roll(A,-1,axis=0)):
   edges[tuple(sorted([tuple(np.round(a,7)),tuple(np.round(b,7))]))]+=1
 assert set(edges.values())=={2}
 output[kind].extend(faces);boxes.append(dict(group=name,bounds=[lo.round(6).tolist(),hi.round(6).tolist()],chamfer=rad,physicalChange=adjustment,grainAxis='xyz'[grain]))
for name in NAMES:
 rs=groups[name];assert len(rs)%6==0 and counts[name]==len(rs)*2
 for i in range(0,len(rs),6):
  xyz=np.array([p for r in rs[i:i+6]for p in r[0]]);lo=xyz.min(0);hi=xyz.max(0);assert len(np.unique(xyz.round(7),axis=0))==8
  oldBoxes.append(dict(group=name,bounds=[lo.tolist(),hi.tolist()]))
  kind=int('rear stock' in name);change='original dimensions'
  if name.endswith('trestle'):
   if (lo[2]+hi[2])/2<-63.6:
    # Existing rear legs stood behind, and 98.5 mm below, the upper shelf.
    # Correct within its existing x-z footprint and retain the walk corridor.
    z=-63.56;half=(hi[2]-lo[2])*.5;lo[2]=z-half;hi[2]=z+half;hi[1]=.9955
    change='rear support now directly under 1.0645m shelf; old phantom gap removed'
   cx,cz=(hi[[0,2]]+lo[[0,2]])*.5;supports.append([round(float(cx),6),round(float(cz),6),round(float(hi[0]-lo[0]),6),round(float(hi[2]-lo[2]),6),round(float(hi[1]),6),round(float(lo[1]),6),'Komatsu reclaimed timber stand | support '+str(len(supports)+1)])
  bevel(lo,hi,.0015 if kind else .0020,name,kind,change)
# Side stretchers physically connect each front and rear post within the
# original non-walkable shelf envelope. No new object outside rack.
for x in [-2.65,-.80,.55]:
 bevel([x-.025,.475,-63.56],[x+.025,.529,-63.15],.0015,'Komatsu | mortised under-frame stretcher',0,'connects existing support pair; no altered shelf/price geometry')
# Single asset, two mesh nodes/culling volumes, shared actual texture images.
buf=bytearray();vv=[];aa=[]
def view(b,target=None):
 buf.extend(b'\0'*(-len(buf)%4));q=dict(buffer=0,byteOffset=len(buf),byteLength=len(b));buf.extend(b)
 if target:q['target']=target
 vv.append(q);return len(vv)-1
def attr(a,ty,comp,target):
 a=np.asarray(a,dtype='<f4' if comp==5126 else '<u2');q=dict(bufferView=view(a.tobytes(),target),componentType=comp,count=len(a),type=ty)
 if ty=='VEC3' and comp==5126:q.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 aa.append(q);return len(aa)-1
meshes=[];meshBounds=[]
for kind,b in enumerate(output):
 P=np.concatenate([q[0]for q in b]);N=np.concatenate([q[1]for q in b]);U=np.concatenate([q[2]for q in b]);I=np.arange(len(P),dtype='<u2')
 assert len(P)<65536
 meshBounds.append([np.round(P.min(0)+origin,6).tolist(),np.round(P.max(0)+origin,6).tolist()])
 at={'POSITION':attr(P,'VEC3',5126,34962),'NORMAL':attr(N,'VEC3',5126,34962),'TEXCOORD_0':attr(U,'VEC2',5126,34962)}
 meshes.append({'name':['Komatsu outdoor stepped timber stand','Komatsu rear produce stock crates'][kind],'primitives':[{'attributes':at,'indices':attr(I,'SCALAR',5123,34963),'material':0}]})
ims=[]
for t in sources:
 f=S/'sources/scans'/t['file'];ims.append({'bufferView':view(f.read_bytes()),'mimeType':'image/jpeg','name':t['file']})
mat={'name':'CC0 Rob Tuytel | metric worn timber, no tint','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'baseColorFactor':[1,1,1,1],'metallicRoughnessTexture':{'index':2},'metallicFactor':1,'roughnessFactor':1},'normalTexture':{'index':1,'scale':1},'occlusionTexture':{'index':2,'strength':1},'alphaMode':'OPAQUE'}
g={'asset':{'version':'2.0','generator':'Yomichi | recovered original wood box geometry with licensed scan','extras':{'materialSource':sources[0]['catalog'],'creator':'Rob Tuytel','license':'CC0-1.0','unitMeters':.5,'geometry':'Measured semantic source quads, bevel and support fix; not a downloaded crate or photographed crate.'}},'scene':0,'scenes':[{'nodes':[0,1]}],'nodes':[{'mesh':i,'name':q['name']}for i,q in enumerate(meshes)],'meshes':meshes,'materials':[mat],'textures':[{'source':i,'sampler':0}for i in range(3)],'images':ims,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'accessors':aa,'bufferViews':vv,'buffers':[{'byteLength':len(buf)}]}
j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);buf+=b'\0'*(-len(buf)%4);f=E/'komatsu-worn-crates.glb';f.write_bytes(b'glTF'+struct.pack('<II',2,28+len(j)+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
pr={'id':'komatsu-worn-crates','sourceGeometry':{'file':'sources/northlane.json.gz','sha256':sha(source),'semanticGroups':counts,'oldBoxes':oldBoxes},'materials':sources,'sourceAssetClaim':'Reconstructed existing original native crate geometry, not an external crate/model; only genuine scanned CC0 timber maps external. Exact unmodified JPEG PBR maps, 0.5m scale, grain-oriented per board.','adaptedGeometry':{'beveledClosedBoxes':len(boxes),'triangles':sum(len(b)for b in output),'meshWorldBounds':meshBounds,'boxes':boxes,'origin':origin.tolist(),'solidReplacements':supports},'bytes':f.stat().st_size,'adaptedSHA256':sha(f),'shelfTopHeights':[.8945,1.0645],'preservedSemantics':[prefix+'paper price card',prefix+'price in yen',prefix+'store real shelf'],'removedSolids':[prefix+'shop display trestle']}
(E/'provenance.json').write_text(json.dumps(pr,ensure_ascii=False,indent=2)+'\n')
(E/'CREDITS-KOMATSU-CRATES.txt').write_text('Rough Wood (Rob Tuytel, Poly Haven), CC0 1.0. https://polyhaven.com/a/rough_wood\nhttps://polyhaven.com/license\nActual source 0.5 × 0.5 m diffuse, normal, AO/roughness/metal maps retain their unmodified JPEG bytes. No saturation adjustment. Original Yomichi Komatsu display and crate dimensions re-used, edges beveled, three rear supports shifted under the shelf and connected with three stretchers. Prices, produce, shelf top and collision contract preserved.\n')
print(json.dumps(dict(oldTriangles=sum(counts.values()),newTriangles=sum(len(b)for b in output),oldBoxes=len(oldBoxes),beveledBoxes=len(boxes),bytes=f.stat().st_size,sourceMapsVerified=3,sha=sha(f),bounds=meshBounds),indent=2))
