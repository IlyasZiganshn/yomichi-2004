"""Build only audited exposed curb returns; exact top and lower source support."""
from pathlib import Path
from PIL import Image
import numpy as np,io,json,struct,gzip,hashlib
P=Path('curb-r21');root=Path('r19-visual');s=json.load(open(P/'edge-audit.json'));raw=gzip.decompress((root/'scene.bin.gz').read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest();assert sha(raw)==s['sourceGeometrySHA256']
w=json.load(open(root/'world.json'));clr=np.array([119,117,108])/255;mean=np.array(w['averages'][7]);C=np.array(Image.open(root/'maps/7-c.webp')).astype(float)/255;S=np.array(Image.open(root/'maps/7-n.webp')).astype(float)/255
# Source native shader exactly applies vertex color divided by tile mean in sRGB, then linearizes.
base=np.round(np.clip(C*clr/np.maximum(mean,.1),.008,1)*255).astype('u1')
xy=(S[:,:,:2]*2-1)*.64;n=np.concatenate([xy,np.sqrt(np.maximum(.02,1-np.sum(xy*xy,axis=2,keepdims=True)))],2);normal=np.round(np.clip(n*.5+.5,0,1)*255).astype('u1')
mr=np.zeros_like(base);mr[:,:,0]=255;mr[:,:,1]=np.round(np.clip(S[:,:,2],.32,.98)*255).astype('u1');mr[:,:,2]=0
D={'asset':{'version':'2.0','generator':'Yomichi source-derived concrete curb returns'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'buffers':[{}],'bufferViews':[],'accessors':[],'images':[],'textures':[],'samplers':[{'minFilter':9987,'magFilter':9729,'wrapS':10497,'wrapT':10497}],'materials':[{'name':'Native concrete_floor_02 exact source color-normal-roughness conversion','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':2},'metallicFactor':0,'roughnessFactor':1},'normalTexture':{'index':1,'scale':1}}]}
B=bytearray()
for k,im in enumerate([base,normal,mr]):
 f=io.BytesIO();Image.fromarray(im).save(f,'PNG');d=f.getvalue();B.extend(b'\0'*((-len(B))%4));off=len(B);B.extend(d);j=len(D['bufferViews']);D['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(d)});D['images'].append({'name':['Native matched albedo conversion','Native measured reconstructed tangent normal','Native source roughness'][k],'bufferView':j,'mimeType':'image/png'});D['textures'].append({'source':k,'sampler':0})
pos=[];norm=[];uv=[];tan=[];faceSource=[]
def triangle(p,tex,wanted,tag):
 p=np.array(p,float);tex=np.array(tex,float);n=np.cross(p[1]-p[0],p[2]-p[0])
 if np.dot(n,wanted)<0:p=p[[0,2,1]];tex=tex[[0,2,1]];n=-n
 n=n/np.linalg.norm(n);du=tex[1]-tex[0];dv=tex[2]-tex[0];dt=du[0]*dv[1]-du[1]*dv[0];assert abs(dt)>1e-9;T=((p[1]-p[0])*dv[1]-(p[2]-p[0])*du[1])/dt;T-=n*np.dot(n,T);T=T/np.linalg.norm(T);bb=((p[2]-p[0])*du[0]-(p[1]-p[0])*dv[0])/dt;sign=1 if np.dot(np.cross(n,T),bb)>0 else -1
 pos.extend(p);norm.extend([n]*3);uv.extend(tex);tan.extend([[*T,sign]]*3);faceSource.append(tag)
for row in s['rows']:
 for q in row['intervals']:
  if q['status']!='exposed source edge lower native ground confirmed':continue
  a=np.array(q['a']);b=np.array(q['b']);a[1]-=.00001;b[1]-=.00001;l=a.copy();k=b.copy();l[1]=q['bottom'][0]-.002;k[1]=q['bottom'][1]-.002;assert l[1]<a[1]-.004 and k[1]<b[1]-.004
  d=(b-a);u=d/np.linalg.norm(d);wanted=np.array([q['outwardXZ'][0],0,q['outwardXZ'][1]])
  p=np.array([a,l,k,b]);t=np.stack((p@u/1.82,p[:,1]/1.82),axis=1)
  for idx in [[0,1,2],[0,2,3]]:triangle(p[idx],t[idx],wanted,{'topTriangle':row['sourceTopTriangle'],'groundTriangleIds':q['groundSourceIds']})
def access(a,typ,target):
 a=np.ascontiguousarray(a);B.extend(b'\0'*((-len(B))%4));o=len(B);p=a.tobytes();B.extend(p);vi=len(D['bufferViews']);D['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(p),'target':target});i=len(D['accessors']);d={'bufferView':vi,'componentType':5126 if a.dtype.kind=='f'else 5125,'count':len(a),'type':typ}
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 D['accessors'].append(d);return i
p,n,u,t=(np.array(x,'<f4')for x in [pos,norm,uv,tan]);D['meshes'][0]['primitives']=[{'attributes':{'POSITION':access(p,'VEC3',34962),'NORMAL':access(n,'VEC3',34962),'TEXCOORD_0':access(u,'VEC2',34962),'TANGENT':access(t,'VEC4',34962)},'indices':access(np.arange(len(p),dtype='<u4'),'SCALAR',34963),'material':0,'mode':4}]
D['buffers'][0]['byteLength']=len(B);j=json.dumps(D,separators=(',',':')).encode();j+=b' '*((-len(j))%4);b=struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(B),0x004e4942)+B;z=gzip.compress(b,6,mtime=0)
(P/'curb-returns.glb').write_bytes(b);(P/'curb-returns.glb.gz').write_bytes(z)
report={'faces':len(p)//3,'bottomEmbedM':.002,'topClearanceM':.00001,'sourceGeometrySHA256':s['sourceGeometrySHA256'],'topComponentIds':s['components'],'sourceNativeMaps':{f:sha((root/'maps'/f).read_bytes())for f in ['7-c.webp','7-n.webp']},'nativeColorMean':mean.tolist(),'nativeVertexColorSRGB':clr.tolist(),'faceSource':faceSource,'bounds':[p.min(0).tolist(),p.max(0).tolist()],'rawSHA256':sha(b),'gzipSHA256':sha(z),'scope':'offline source exact exposed return geometry only; retain top triangles/UV, no visible coplanar overlap expected, actual source crossing + visual check + lighting required'}
(P/'receipt.json').write_text(json.dumps(report,indent=2));print('faces',report['faces'],'bound',report['bounds'],'sha',report['rawSHA256'])
