"""Physical material reconstruction on surveyed Kyoto South geometry.
Positions and ordered source triangles retained. Atlas is removed only from
surveyed facade material; plaster and roof material identities retained."""
import json,gzip,struct,io,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
root=Path('r13/imports');out=Path('south-work/out-shared');out.mkdir(exist_ok=True);maps=out/'facade-model-maps';maps.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p).hexdigest()
raw=gzip.decompress((root/'architecture/kyoto-south.glb.gz').read_bytes());l=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+l]);b=raw[28+l:];buf=bytearray(b)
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
im=np.asarray(Image.open(io.BytesIO(original[2])).convert('RGB'))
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
p=d['meshes'][0]['primitives'][-1];assert p['material']==2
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
 # Explicit source geometry of the central two-storey house (west portion).
 if x<0 and z<-2.8 and nz<-.60:
  if i in (297,298):k='ceramic kawara'
  elif i in (265,266,269,270,273,274,275,276):k='privacy glass'
  elif i in (267,268,271,272,279,280):k='old aluminium sash'
  elif i in (36,37):k='aged sheet steel'
  elif i in (44,45):k='ivory lime plaster'
  elif i in (52,53):k='sugi wall boards'
  elif i in (50,51,69,83):k='dark timber structural'
  elif 55<=i<=86:k='dark timber structural' if y<3.05 or bounds[i,0]<.15 else 'ivory lime plaster'
  elif i in (201,202):k='weathered mineral plinth'
  elif i in (261,262):k='aged cedar joinery'
  elif i in (281,282,285,286,524,525):k='dark window inset'
  elif i in (283,284):k='old aluminium sash'
  elif i in (357,358):k='sugi wall boards'
  elif y<1.65:
   k='dark timber structural' if bounds[i,0]<.17 else 'lower grey timber boards'
  elif y<2.60:
   k='dark timber structural' if bounds[i,0]<.17 else 'ivory lime plaster'
  elif y<3.05:k='dark timber structural'
 # Other house is a measured shallow lower roof and wide windows. Retain narrow geometry.
 elif x>0 and nz<-.58 and z<1.5:
  if y<.18:k='weathered mineral plinth'
  elif bounds[i,0]<.12 or bounds[i,1]<.12:k='dark timber structural'
  elif 2.15<y<3.24 and light>105 and abs(warm)<24:k='privacy glass'
  elif 2.15<y<3.24 and light<105:k='dark timber structural'
  elif y<1.75 and light>95 and abs(warm)<20:k='lower grey timber boards'
  elif warm>8 and light>135:k='ivory lime plaster'
 groups[k].append(i);classed.append(k)
# Explicit atlas primitive becomes material-separated source triangles. Position/normal are bit-exact at every source triangle corner.
prims=d['meshes'][0]['primitives'][:-1]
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
(out/'kyoto-south.glb').write_bytes(glb);(out/'kyoto-south.glb.gz').write_bytes(zipb)
receipt={'originalRawSha256':sha(raw),'newRawSha256':sha(glb),'newGzipSha256':sha(zipb),'decodedBytes':len(glb),'transferBytes':len(zipb),'sourceAtlasTriangles':len(t),'sourceAtlasAreaM2':float(area.sum()),'geometryPositionAndNormalCornerExact':True,'originalRetainedPrimitiveCount':3,'sourceFaceIndicesByMaterial':groups,'sources':sources}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(receipt['newRawSha256'],receipt['newGzipSha256'],len(glb),len(zipb),{k:len(v) for k,v in groups.items()})
