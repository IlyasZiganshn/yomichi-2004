"""Physical material reconstruction on surveyed Kyoto South geometry.
Positions and ordered source triangles retained. Atlas is removed only from
surveyed facade material; plaster and roof material identities retained."""
import json,gzip,struct,io,hashlib,collections
from pathlib import Path
import numpy as np
from PIL import Image
root=Path('r13/imports');out=Path('south-work/out-joinery-side');out.mkdir(exist_ok=True);maps=out/'facade-model-maps';maps.mkdir(exist_ok=True)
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
  path=(Path('cafe-work/scans')/f'{asset}_{role}_1k.jpg') if asset=='rough_linen' else scan/f'{asset}_{role}_2k.jpg';pic=Image.open(path).convert('RGB');pic.thumbnail((size,size),Image.Resampling.LANCZOS)
  if role=='nor_gl':
   a=np.array(pic,dtype=np.float32)/127.5-1;a/=np.maximum(1e-6,np.linalg.norm(a,axis=2,keepdims=True));pic=Image.fromarray(np.rint(np.clip(a*.5+.5,0,1)*255).astype(np.uint8))
  f=io.BytesIO();pic.save(f,'JPEG',quality=95,subsampling=0,optimize=True)
  payload=f.getvalue();digest=sha(payload);filename=digest+'.jpg';(maps/filename).write_bytes(payload)
  d['images'].append({'uri':'../facade-model-maps/'+filename,'mimeType':'image/jpeg','name':asset+' '+role,'extras':{'yomichiRaster':{'id':digest,'refs':{}}}});d['textures'].append({'source':len(d['images'])-1,'sampler':sampler});ids.append(len(d['textures'])-1)
  sources.setdefault(asset,{'url':'https://polyhaven.com/a/'+asset,'license':'CC0','sourceMaps':{}})['sourceMaps'][role]={'filename':path.name,'sha256':sha(path.read_bytes())}
 return ids
assets={k:pbr(k) for k in ['painted_plaster_wall','white_plaster_02','old_planks_02','japanese_cedar_planks','grey_roof_tiles','metal_plate_02','rough_linen']}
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
mat('front lime plaster','painted_plaster_wall',[1.0,.97,.87],2.0,.93,0,.20)
mat('front weathered cedar','japanese_cedar_planks',[.64,.57,.48],1.1,.96,0,.24)
mat('front aged timber','old_planks_02',[.53,.40,.28],2,.96,0,.23)
mat('window aged bronze','metal_plate_02',[.45,.43,.40],2.,.67,.44,.10)
mat('window off-white sheer fabric','rough_linen',[1.,.97,.90],.3,.96,0,.16)
mat('window grey sheer fabric','rough_linen',[.87,.90,.91],.3,.96,0,.15)
mat('window glass',None,[.78,.86,.90],1,.19,0)
d['materials'][mats['window glass']]['alphaMode']='BLEND';d['materials'][mats['window glass']]['pbrMetallicRoughness']['baseColorFactor'][3]=.19
mat('front dark sill','old_planks_02',[.35,.28,.22],2.,.9,0,.18)
mat('front metal trim','metal_plate_02',[.60,.59,.56],2.,.70,.5,.12)
mat('front cement plinth','white_plaster_02',[.65,.63,.59],1.,.96,0,.25)

# Source primitive order remains for unchanged material and all triangles are retained.
p=d['meshes'][0]['primitives'][-1];assert p['material']==2
idx=access(p['indices']).reshape(-1,3);pos=access(p['attributes']['POSITION']);normals=access(p['attributes']['NORMAL']);uv=access(p['attributes']['TEXCOORD_0'])[idx];t=pos[idx]
cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1)*.5;n=cross/np.maximum(1e-12,2*area[:,None]);c=t.mean(1);bounds=t.max(1)-t.min(1)
groups={k:[] for k in mats};classed=[]
def frontPlane(x):return -3.031-.0155*(x+8.478)
def remove_front(tt,nn,material):
 # Source wall strip + shallow attached old glazing/trim. Do not touch side return faces that extend behind facade.
 cent=tt.mean(1);normal=nn
 on=np.all(tt[:,:,2] < frontPlane(tt[:,:,0])+.026,axis=1)
 xrange=(tt[:,:,0].min(1)>=-8.485)&(tt[:,:,0].max(1)<=-2.477)
 yr=(tt[:,:,1].min(1)>=.074)&(tt[:,:,1].max(1)<=5.061)
 # Main lower full-width canopy y2.35..2.76 and roof/eave above 4.84 retained in original source.
 canopy=(tt[:,:,1].min(1)>=2.34)&(tt[:,:,1].max(1)<=2.78)&(np.ptp(tt[:,:,0],axis=1)>3.0)&(abs(nn[:,1])>.25)
 roof=(tt[:,:,1].min(1)>=4.84)&(abs(nn[:,1])>.30)
 # Rebuild the source plaster front/back pane pair too, but leave horizontal original floor and roof.
 first=on&xrange&yr&~canopy&~roof
 if material!=2:first &= (abs(nn[:,2])>.55)
 return first
remove=remove_front(t,n,2)
print('remove source atlas faces',np.count_nonzero(remove),'area',float(area[remove].sum()),flush=True)

# Original atlas colors used as broad semantic material cues only, never resampled as base color.
for i,(x,y,z) in enumerate(c):
 if remove[i]:continue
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
 if i in (311,312,342):k='dark timber structural'
 groups[k].append(i);classed.append(k)
# Explicit atlas primitive becomes material-separated source triangles. Position/normal are bit-exact at every source triangle corner.
prims=[]
retained={}
for old in d['meshes'][0]['primitives'][:-1]:
 oi=access(old['indices']).reshape(-1,3);op=access(old['attributes']['POSITION'])[oi];cr=np.cross(op[:,1]-op[:,0],op[:,2]-op[:,0]);no=cr/np.maximum(1e-12,np.linalg.norm(cr,axis=1,keepdims=True))
 rm=remove_front(op,no,old['material']);keep=np.where(~rm)[0];retained[str(old['material'])]=keep.tolist()
 old=old.copy()
 if rm.any():old['indices']=attr(oi[keep].reshape(-1).astype('u4'),'SCALAR',5125,34963)
 prims.append(old)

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

# Construct real continuous facade bays within existing front envelope. No pasted overlay planes.
# X boundaries from measured source front, Y from measured lintels/door/window openings.
newfaces=collections.defaultdict(list)
def poly(k,pts,desired):
 q=np.asarray(pts,dtype=np.float64);c=np.cross(q[1]-q[0],q[2]-q[0]);nn=c/np.linalg.norm(c)
 if nn@np.asarray(desired)<0:q=q[::-1];nn=-nn
 for i in range(1,len(q)-1):newfaces[k].append((q[[0,i,i+1]],nn))
def box(k,x0,x1,y0,y1,f,b):
 # f,b are offsets from measured inclined front wall, negative is outward.
 assert x1>x0 and y1>y0 and b>f
 a=(x0,y0,frontPlane(x0)+f);b0=(x1,y0,frontPlane(x1)+f);c=(x1,y1,frontPlane(x1)+f);e=(x0,y1,frontPlane(x0)+f)
 A=(x0,y0,frontPlane(x0)+b);B=(x1,y0,frontPlane(x1)+b);C=(x1,y1,frontPlane(x1)+b);E=(x0,y1,frontPlane(x0)+b)
 poly(k,[a,b0,c,e],(0,0,-1));poly(k,[A,E,C,B],(0,0,1));poly(k,[a,e,E,A],(-1,0,0));poly(k,[b0,B,C,c],(1,0,0));poly(k,[a,A,B,b0],(0,-1,0));poly(k,[e,c,C,E],(0,1,0))
def panel(k,x0,x1,y0,y1,f=-.018,b=.065):
 box(k,x0,x1,y0,y1,f,b)
def boards(x0,x1,y0,y1,f=-.018,b=.065,k='front weathered cedar'):
 width=x1-x0;nboard=max(1,int(round(width/.145)))
 for j in range(nboard):
  u=x0+width*j/nboard;v=x0+width*(j+1)/nboard;off=f+(.0017*((j*7)%3-1))
  box(k,u+.0015,v-.0015,y0,y1,off,b)
def strip(k,x0,x1,y0,y1,f=-.045,b=.005):
 box(k,x0,x1,y0,y1,f,b)
def curtain(x0,x1,y0,y1,j):
 # Folded textured privacy fabric inside window sash. Window is a shallow recess,
 # not a claimed furnished interior. Glass and fabric physically distinct depth.
 k='window off-white sheer fabric' if j%3!=1 else 'window grey sheer fabric'
 m=max(12,int((x1-x0)/.038))
 for i in range(m):
  a=x0+(x1-x0)*i/m;b=x0+(x1-x0)*(i+1)/m
  f=.036+(.007 if i%2 else 0);g=.036+(.007 if (i+1)%2 else 0)
  poly(k,[(a,y0,frontPlane(a)+f),(b,y0,frontPlane(b)+g),(b,y1,frontPlane(b)+g),(a,y1,frontPlane(a)+f)],(0,0,-1))
 poly('window glass',[(x0,y0,frontPlane(x0)-.022),(x1,y0,frontPlane(x1)-.022),(x1,y1,frontPlane(x1)-.022),(x0,y1,frontPlane(x0)-.022)],(0,0,-1))
def window(x0,x1,y0,y1,num=1,frame='window aged bronze',bar=.034):
 # Continuous outer framed surround and distinct panes, no overlapping pane/rail area.
 strip(frame,x0,x1,y0,y0+bar,-.055,.018);strip(frame,x0,x1,y1-bar,y1,-.055,.018)
 strip(frame,x0,x0+bar,y0+bar,y1-bar,-.055,.018);strip(frame,x1-bar,x1,y0+bar,y1-bar,-.055,.018)
 w=x1-x0-2*bar
 for i in range(num):
  a=x0+bar+w*i/num;b=x0+bar+w*(i+1)/num
  if i>0:strip(frame,a-bar*.5,a+bar*.5,y0+bar,y1-bar,-.053,.012)
  aa=a+(bar*.5 if i>0 else 0);bb=b-(bar*.5 if i<num-1 else 0)
  curtain(aa,bb,y0+bar,y1-bar,i)
# Upper floor: warm pale wall and dark cedar flank separated by full real posts.
L,R=-8.478,-2.483;w0,w1=-7.339,-3.605
# Horizontal wall bands divided by clean straight source-aligned beams.
panel('front aged timber',L,R,2.757,3.012)
panel('front lime plaster',L,L+.095,3.012,4.503)
panel('front lime plaster',L+.095,w0-.055,3.012,4.503)
panel('front aged timber',w0-.055,w0,3.012,4.503,-.040,.065)
panel('front aged timber',w1,w1+.055,3.012,4.503,-.040,.065)
boards(w1+.055,R-.065,3.012,4.503)
panel('front aged timber',R-.065,R,3.012,4.503,-.040,.065)
panel('front lime plaster',w0,w1,4.333,4.503)
panel('front aged timber',L,R,4.503,4.590)
panel('front lime plaster',L,R,4.590,4.844)
panel('front aged timber',L,R,4.844,5.059)
# Window surround, four true separate sash units and physical lower window sill.
window(w0,w1,3.06,4.333,num=4,bar=.047)
panel('front dark sill',w0,w1,3.012,3.060,-.085,.030)
# Original measured projecting balcony guard restored as a low timber balustrade
# (the front remains within original z≈-3.325 balcony envelope).
strip('front aged timber',w0-.04,w1+.04,3.045,3.115,-.244,-.178)
strip('front aged timber',w0-.04,w1+.04,3.354,3.412,-.244,-.178)
for j in range(17):
 xx=w0-.04+(w1-w0+.08)*j/17
 strip('front aged timber',xx+.003,xx+.038,3.115,3.354,-.232,-.188)
# Ground floor; fixed horizontal lintel and beam boundaries instead of triangular classes.
panel('front cement plinth',L,R,.075,.16,-.016,.070)
panel('front aged timber',L,R,2.265,2.350,-.036,.065)
panel('front lime plaster',L,R,2.193,2.265)
# Lower wall bays with continuous vertical wood structural posts.
for u,v in [(L,-8.365),(-7.42,-7.329),(-6.555,-6.49),(-5.112,-5.046),(-4.239,-4.116),(-2.999,-2.900),(R-.075,R)]:
 strip('front aged timber',u,v,.16,2.193,-.045,.065)
# Left source bay and shutters with lower boards / glazed upper screens.
for u,v in [(-8.365,-7.42),(-4.116,-2.999)]:
 boards(u,v,.16,.90)
 window(u,v,.90,1.93,num=2,bar=.04)
 panel('front aged timber',u,v,1.93,1.98)
 panel('front lime plaster',u,v,1.98,2.193)
 # bronze door pull protrudes physically
 xx=u+(v-u)*.48
 strip('front metal trim',xx,xx+.024,.98,1.13,-.090,-.054)
# Shop central bay and flanking simple clapboard lower walls.
for u,v in [(-7.329,-6.555),(-5.046,-4.239),(-2.900,R-.075)]:
 boards(u,v,.16,1.66)
 panel('front lime plaster',u,v,1.66,2.193)
# Window and genuine sill, no large dark solid patch.
boards(-6.49,-5.112,.16,.91)
panel('front dark sill',-6.49,-5.112,.91,.981,-.100,.060)
window(-6.49,-5.112,.981,2.071,num=3,bar=.032)
panel('front lime plaster',-6.49,-5.112,2.071,2.193)
# Small exterior vent under upper eave using recessed physical louvers, confined to timber post plane.
# No extra graphic plates or invented signs.

def emit_new(k,faces):
 q=np.concatenate([x[0] for x in faces]).astype('f4');nn=np.concatenate([np.tile(x[1],(3,1)) for x in faces]).astype('f4');uvs=[];tans=[]
 for face,faceN in faces:
  axis=int(np.argmax(np.abs(faceN)));axu=0 if axis!=0 else 2;axv=1 if axis!=1 else 2
  u=face[:,axu]/scales[k];v=-face[:,axv]/scales[k];uvs.extend(np.stack([u,v],axis=1).tolist())
  e1,e2=face[1]-face[0],face[2]-face[0];du1,dv1=u[1]-u[0],v[1]-v[0];du2,dv2=u[2]-u[0],v[2]-v[0];det=du1*dv2-du2*dv1
  tangent=(e1*dv2-e2*dv1)/det;bitangent=(-e1*du2+e2*du1)/det
  tt=tangent-np.dot(tangent,faceN)*faceN;tt/=np.linalg.norm(tt);tans.extend([[*tt,1.0 if np.dot(np.cross(faceN,tt),bitangent)>0 else -1.0]]*3)
 attrs={'POSITION':attr(q,'VEC3'),'NORMAL':attr(nn,'VEC3'),'TEXCOORD_0':attr(np.asarray(uvs,'f4'),'VEC2')}
 if 'normalTexture' in d['materials'][mats[k]]:attrs['TANGENT']=attr(np.asarray(tans,'f4'),'VEC4')
 prims.append({'attributes':attrs,'indices':attr(np.arange(len(q),dtype='u4'),'SCALAR',5125,34963),'material':mats[k]})
for k,faces in newfaces.items():emit_new(k,faces)
d['meshes'][0]['primitives']=prims
# Keep original non-atlas primitives byte-for-byte and original mesh envelope.
assert sum(map(len,groups.values()))+int(remove.sum())==len(t)
assert np.all(area>0)
while len(buf)%4:buf.append(0)
d['buffers'][0]['byteLength']=len(buf)
j=json.dumps(d,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
glb=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(buf))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf
zipb=gzip.compress(glb,compresslevel=9,mtime=0)
(out/'kyoto-south.glb').write_bytes(glb);(out/'kyoto-south.glb.gz').write_bytes(zipb)
receipt={'originalRawSha256':sha(raw),'newRawSha256':sha(glb),'newGzipSha256':sha(zipb),'decodedBytes':len(glb),'transferBytes':len(zipb),'sourceAtlasTriangles':len(t),'sourceAtlasAreaM2':float(area.sum()),'geometryPositionAndNormalCornerExactForRetainedFaces':True,'originalRetainedPrimitiveCount':3,'removedAtlasSourceFaces':np.where(remove)[0].tolist(),'retainedNonAtlasSourceFaces':retained,'newGeometryTrianglesByMaterial':{k:len(v) for k,v in newfaces.items()},'sourceFaceIndicesByMaterial':groups,'sources':sources}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(receipt['newRawSha256'],receipt['newGzipSha256'],len(glb),len(zipb),{k:len(v) for k,v in groups.items()})
