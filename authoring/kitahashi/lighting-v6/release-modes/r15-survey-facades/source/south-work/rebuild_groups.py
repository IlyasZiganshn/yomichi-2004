"""Physical material reconstruction on surveyed Kyoto South geometry.
Positions and ordered source triangles retained. Atlas is removed only from
surveyed facade material; plaster and roof material identities retained."""
import json,gzip,struct,io,hashlib,sys,collections
from pathlib import Path
import numpy as np
from PIL import Image
root=Path('r13/imports');out=Path('south-work/out-shared');out.mkdir(exist_ok=True);maps=out/'facade-model-maps';maps.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p).hexdigest()
model=sys.argv[1];raw=gzip.decompress((root/'architecture'/(model+'.glb.gz')).read_bytes());l=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+l]);b=raw[28+l:];buf=bytearray(b)
def access(i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5126:'f4',5125:'u4',5123:'u2'}[a['componentType']]);n={'VEC3':3,'SCALAR':1,'VEC2':2,'VEC4':4}[a['type']];return np.ndarray((a['count'],n),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*n),dt.itemsize)).copy()
def append(raw,target=None):
 while len(buf)%4:buf.append(0)
 v={'buffer':0,'byteOffset':len(buf),'byteLength':len(raw)};buf.extend(raw)
 if target:v['target']=target
 d['bufferViews'].append(v);return len(d['bufferViews'])-1
def attr(data,kind,component=5126,target=34962):
 data=np.ascontiguousarray(data)
 a={'bufferView':append(data.tobytes(),target),'componentType':component,'count':len(data),'type':kind}
 if kind=='VEC3' and target==34962:a.update(min=data.min(0).tolist(),max=data.max(0).tolist())
 d['accessors'].append(a);return len(d['accessors'])-1
# Convert existing exact fallback JPEGs to ordinary embedded image data (no source dependency or decode extension).
original=[]
for im in d['images']:
 m=im['extras']['yomichiFallback'];p=root/'texture-fallback'/m['groupURL'];payload=p.read_bytes()[m['offset']:m['offset']+m['packedBytes']];assert sha(payload)==m['sha256'];original.append(payload)
 # Preserve original URI and fallback/raster metadata exactly.
atlasMat=next(i for i,m in enumerate(d['materials']) if m['name']=='Photogrammetric facade colour');atlasTexture=d['materials'][atlasMat]['pbrMetallicRoughness']['baseColorTexture']['index'];atlasImage=d['textures'][atlasTexture]['source'];im=np.asarray(Image.open(io.BytesIO(original[atlasImage])).convert('RGB'))
if not d.get('samplers'):d['samplers']=[]
d['samplers'].append({'minFilter':9987,'magFilter':9729,'wrapS':10497,'wrapT':10497});sampler=len(d['samplers'])-1
scan=Path('facade-scans')
sources={}
def pbr(asset,size=1024):
 ids=[]
 for role in ['diff','nor_gl','arm']:
  path=scan/f'{asset}_{role}_2k.jpg';pic=Image.open(path).convert('RGB');pic.thumbnail((size,size),Image.Resampling.LANCZOS)
  if role=='nor_gl':
   a=np.array(pic,dtype=np.float32)/127.5-1;a/=np.maximum(1e-6,np.linalg.norm(a,axis=2,keepdims=True));pic=Image.fromarray(np.rint(np.clip(a*.5+.5,0,1)*255).astype(np.uint8))
  f=io.BytesIO();pic.save(f,'JPEG',quality=95,subsampling=0,optimize=True)
  payload=f.getvalue();digest=sha(payload);filename=digest+'.jpg';(maps/filename).write_bytes(payload)
  d['images'].append({'uri':'../facade-model-maps/'+filename,'mimeType':'image/jpeg','name':asset+' '+role,'extras':{'yomichiRaster':{'id':digest,'refs':{}}}});d['textures'].append({'source':len(d['images'])-1,'sampler':sampler});ids.append(len(d['textures'])-1)
  sources.setdefault(asset,{'url':'https://polyhaven.com/a/'+asset,'license':'CC0','sourceMaps':{}})['sourceMaps'][role]={'filename':path.name,'sha256':sha(path.read_bytes())}
 return ids
assets={k:pbr(k) for k in ['painted_plaster_wall','white_plaster_02','old_planks_02','japanese_cedar_planks','grey_roof_tiles','metal_plate_02']}
mats={};scales={}
def mat(k,asset,color,scale,rough=.9,metal=0,norm=.25):
 p={'baseColorFactor':color+[1.0],'metallicFactor':metal,'roughnessFactor':rough};m={'name':'Measured Kyoto physical | '+k,'pbrMetallicRoughness':p,'doubleSided':False}
 if asset:
  a,n,arm=assets[asset];p['baseColorTexture']={'index':a};p['metallicRoughnessTexture']={'index':arm};m['normalTexture']={'index':n,'scale':norm};m['occlusionTexture']={'index':arm,'strength':.20}
 mats[k]=len(d['materials']);scales[k]=scale;d['materials'].append(m)
mat('ivory lime plaster','painted_plaster_wall',[.83,.79,.69],2.0)
mat('weathered stucco','white_plaster_02',[.71,.68,.62],1.0)
mat('aged cedar joinery','old_planks_02',[.48,.34,.24],2.0)
mat('dark timber structural','old_planks_02',[.26,.20,.16],2.0)
mat('sugi wall boards','japanese_cedar_planks',[.55,.45,.37],1.1)
mat('lower grey timber boards','japanese_cedar_planks',[.61,.62,.60],1.1)
mat('ceramic kawara','grey_roof_tiles',[.69,.72,.77],3.0,.88)
mat('aged sheet steel','metal_plate_02',[.36,.38,.40],2.0,.84,.35,.24)
mat('old aluminium sash','metal_plate_02',[.41,.43,.44],2.0,.67,.48,.12)
mat('privacy glass','white_plaster_02',[.46,.51,.55],1.0,.44,0,.065)
mat('dark window inset',None,[.105,.12,.125],1,.32,0)
mat('weathered mineral plinth','white_plaster_02',[.49,.49,.46],1.0)
# Source primitive order remains for unchanged material and all triangles are retained.
assert len(d['meshes'])==1
oldprims=d['meshes'][0]['primitives'];p=next(p for p in oldprims if p['material']==atlasMat)
idx=access(p['indices']).reshape(-1,3);pos=access(p['attributes']['POSITION']);normals=access(p['attributes']['NORMAL']);uv=access(p['attributes']['TEXCOORD_0'])[idx];t=pos[idx]
cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1)*.5;n=cross/np.maximum(1e-12,2*area[:,None]);c=t.mean(1);bounds=t.max(1)-t.min(1)
groups={k:[] for k in mats};classed=[]
# Original atlas colors used as broad semantic material cues only, never resampled as base color.
for i,(x,y,z) in enumerate(c):
 nx,ny,nz=n[i];u=uv[i].mean(0);px,py=np.clip(np.rint(u*np.array([im.shape[1]-1,im.shape[0]-1])).astype(int),0,[im.shape[1]-1,im.shape[0]-1]);r,g,b0=im[py,px].astype(float);light=(r+g+b0)/3;warm=r-b0
 # Geometrically unambiguous material classes outside street fronts.
 if abs(ny)>.68 and y>3.2:k='ceramic kawara'
 elif y<.19:k='weathered mineral plinth'
 elif abs(ny)>.65:k='aged cedar joinery' if y>1.5 else 'weathered mineral plinth'
 elif light>155 and warm>10:k='ivory lime plaster'
 elif light>150 and abs(warm)<12:k='weathered stucco'
 elif warm>8:k='aged cedar joinery'
 elif light<85:k='dark timber structural'
 else:k='lower grey timber boards'
 # Model-specific street-facing axes and measured window bands, derived from orthographic source survey.
 # Use only actual panel triangles confined to a window-height region with neutral source patch and finite area;
 # the windows are opaque privacy panes where no actual interior exists, never hole-cut in surveyed walls.
 panel=None
 if model=='kyoto-east' and nx<-.6:
  if -6.8<z<-2.8 and 4.65<y<5.58:panel='privacy glass'
  elif -12.4<z<-7.0 and .6<y<3.7:panel='dark window inset'
  elif 6.5<z<10.3 and 1.0<y<1.9:panel='dark window inset'
 elif model=='kyoto-west' and nx>.6:
  if -13.2<z<-7.3 and 2.35<y<3.80:panel='privacy glass'
  elif -3.55<z<3.7 and 2.55<y<4.0:panel='dark window inset'
  elif 8.0<z<13.4 and .5<y<1.85:panel='dark window inset'
 elif model=='kyoto-north':
  if nz<-.6 and -3.95<x<4.1 and 2.2<y<3.8:panel='privacy glass'
  elif nz>.6 and -2.35<x<1.3 and .35<y<1.4:panel='dark window inset'
 elif model=='kyoto-northeast' and nx<-.6:
  if -8.8<z<-5.9 and 2.65<y<3.65:panel='privacy glass'
  elif -3.55<z<-.8 and .35<y<1.8:panel='dark window inset'
  elif 1.6<z<6.7 and 1.8<y<2.55:panel='privacy glass'
 elif model=='kyoto-northwest' and nx>.6:
  if -9.1<z<-3.1 and 2.75<y<4.27:panel='privacy glass'
  elif 3.85<z<8.6 and 2.3<y<3.5:panel='privacy glass'
  elif -8.5<z<-6 and .65<y<1.85:panel='dark window inset'
 elif model=='kyoto-exchange':
  if nz>.6 and -3.2<x<4.0 and 2.2<y<4.0:panel='privacy glass'
  elif nx>.6 and -1.4<z<1.9 and 4<y<5.5:panel='dark window inset'
  elif nz>.6 and 8.1<x<14.9 and .45<y<1.8:panel='dark window inset'
 elif model=='kyoto-exchange-south' and nz<-.6:
  if -2.0<x<4.2 and 2.95<y<5.0:panel='dark window inset'
  elif 9.2<x<13.0 and 2.6<y<4.5:panel='privacy glass'
  elif 14.0<x<21.4 and 2.5<y<4.5:panel='privacy glass'
 if panel and 0.10<bounds[i,1]<2.2 and 0.10<max(bounds[i,0],bounds[i,2])<8.1 and abs(warm)<22 and (light>115 if panel=='privacy glass' else light<105):
  k=panel
 elif abs(ny)<.25 and y>.25 and (bounds[i,1]<.13 or max(bounds[i,0],bounds[i,2])<.11):k='dark timber structural'
 groups[k].append(i);classed.append(k)
# Union same physical coplanar original UV-chart rectangles (e.g. diagonal triangles within one board).
# Prevent a lighting/shadow bake in old photograph from creating different-material diagonal seams.
parents=list(range(len(t)))
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
def union(i,j):
 i,j=find(i),find(j)
 if i!=j:parents[j]=i
edges=collections.defaultdict(list)
for i in range(len(t)):
 for k,j in [(0,1),(1,2),(2,0)]:
  def key(v):return tuple(np.rint(np.r_[t[i,v]*10000,uv[i,v]*100000]).astype(np.int64))
  e=tuple(sorted([key(k),key(j)]));edges[e].append(i)
for ids in edges.values():
 for i in ids:
  for j in ids:
   if n[i]@n[j]>.9998 and abs((c[i]-c[j])@n[i])<1e-5:union(i,j)
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
def polyarea(p):
 if len(p)<3:return 0.
 return .5*abs(sum(cross2(p[k],p[(k+1)%len(p)]) for k in range(len(p))))
def overlap(p,q):
 # CCW clips.
 if sum(cross2(q[k],q[(k+1)%len(q)]) for k in range(len(q)))<0:q=q[::-1]
 l=list(p)
 for i in range(3):
  a=q[i];v=q[(i+1)%3]-a
  out=[]
  if not l:return 0.
  x=l[-1];sx=cross2(v,x-a)
  for y in l:
   sy=cross2(v,y-a)
   if (sx>=-1e-9)!=(sy>=-1e-9):
    t=sx/(sx-sy) if sx!=sy else 0;out.append(x+(y-x)*t)
   if sy>=-1e-9:out.append(y)
   x,sx=y,sy
  l=out
 return polyarea(l)


# Preserve same material on any already-overlapping same-facing source pieces; avoid introducing
# distinct shading on coincident source geometry. Position/topology unchanged.
tt=t.astype(np.float64);nn=n.astype(np.float64);mins=tt.min(1);maxs=tt.max(1)
for i in range(len(tt)):
 cand=np.where(((nn[i+1:]@nn[i])>.999999)&np.all(mins[i+1:]<=maxs[i]+1e-5,axis=1)&np.all(maxs[i+1:]>=mins[i]-1e-5,axis=1))[0]+i+1
 axis=int(np.argmax(abs(nn[i])));axes=[k for k in range(3) if k!=axis]
 for j in cand:
  if find(i)==find(j) or np.max(abs((tt[j]-tt[i,0])@nn[i]))>1e-5:continue
  if overlap(tt[i][:,axes],tt[j][:,axes])/abs(nn[i,axis])>1e-6:union(i,int(j))
cc=collections.defaultdict(list)
for i in range(len(t)):cc[find(i)].append(i)
groups={k:[] for k in mats}
for ids in cc.values():
 vote=collections.defaultdict(float)
 for i in ids:vote[classed[i]]+=float(area[i])
 k=max(vote,key=vote.get)
 for i in ids:groups[k].append(i)
# Explicit atlas primitive becomes material-separated source triangles. Position/normal are bit-exact at every source triangle corner.
prims=[q for q in oldprims if q['material']!=atlasMat]
def emit(k,ii):
 q=t[ii].reshape(-1,3).astype('f4');nn=normals[idx[ii]].reshape(-1,3).astype('f4');uvs=[];tans=[]
 for face,faceN,faceNormals in zip(t[ii],n[ii],nn.reshape(-1,3,3)):
  axis=np.argmax(np.abs(faceN));axu=0 if axis!=0 else 2;axv=1 if axis!=1 else 2
  u=face[:,axu]/scales[k];v=-face[:,axv]/scales[k]
  uvs.extend(np.stack([u,v],axis=1).tolist())
  e1,e2=face[1]-face[0],face[2]-face[0];du1,dv1=u[1]-u[0],v[1]-v[0];du2,dv2=u[2]-u[0],v[2]-v[0];det=du1*dv2-du2*dv1
  tangent=(e1*dv2-e2*dv1)/det;bitangent=(-e1*du2+e2*du1)/det
  for normal in faceNormals:
   tt=tangent-np.dot(tangent,normal)*normal;tt/=np.linalg.norm(tt);tans.append([*tt,1.0 if np.dot(np.cross(normal,tt),bitangent)>0 else -1.0])
 attrs={'POSITION':attr(q,'VEC3'),'NORMAL':attr(nn,'VEC3'),'TEXCOORD_0':attr(np.asarray(uvs,'f4'),'VEC2')}
 if 'normalTexture' in d['materials'][mats[k]]:attrs['TANGENT']=attr(np.asarray(tans,'f4'),'VEC4')
 prims.append({'attributes':attrs,'indices':attr(np.arange(len(q),dtype='u4'),'SCALAR',5125,34963),'material':mats[k]})
for k,ii in groups.items():
 if ii:emit(k,ii)
d['meshes'][0]['primitives']=prims
# Keep original non-atlas primitives byte-for-byte and original mesh envelope.
assert sum(map(len,groups.values()))==len(t)
assert np.all(area>0)
while len(buf)%4:buf.append(0)
d['buffers'][0]['byteLength']=len(buf)
j=json.dumps(d,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
glb=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(buf))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf
zipb=gzip.compress(glb,compresslevel=9,mtime=0)
(out/(model+'.glb')).write_bytes(glb);(out/(model+'.glb.gz')).write_bytes(zipb)
receipt={'originalRawSha256':sha(raw),'newRawSha256':sha(glb),'newGzipSha256':sha(zipb),'decodedBytes':len(glb),'transferBytes':len(zipb),'sourceAtlasTriangles':len(t),'sourceAtlasAreaM2':float(area.sum()),'geometryPositionAndNormalCornerExact':True,'originalRetainedPrimitiveCount':len(oldprims)-1,'sourceFaceIndicesByMaterial':groups,'sources':sources}
(out/(model+'-receipt.json')).write_text(json.dumps(receipt,indent=2))
print(receipt['newRawSha256'],receipt['newGzipSha256'],len(glb),len(zipb),{k:len(v) for k,v in groups.items()})
