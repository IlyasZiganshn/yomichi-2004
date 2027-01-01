"""CPU projected source-material diagnostic, not integrated ordinary game QA."""
import json,struct,gzip,sys,math,io,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'../commerce-r16');from detail_inspect import read,tridata
ROOT=Path('../r17-light');base=ROOT/'imports/infra';out=Path('out')
def glb(p):
 a=gzip.decompress(p.read_bytes());L=struct.unpack_from('<I',a,12)[0];return json.loads(a[20:20+L]),a[28+L:]
def norm(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def linear(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(a):return np.where(a<=.0031308,12.92*a,1.055*a**(1/2.4)-.055)
def render(fn,origin,yaw,pitch,wh):
 j,data=glb(fn);W,H=wh;F=norm(np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]));R=norm(np.cross(F,[0,1,0]));U=np.cross(R,F);O=np.array(origin)
 depth=np.full((H,W),np.inf);rgb=np.zeros((H,W,3))+.82;L=norm(np.array([-.59194,.763147,.259254]));cache={}
 def image(ti):
  if ti in cache:return cache[ti]
  q=j['images'][j['textures'][ti]['source']];u=q.get('uri')
  if u:
   pp=out/'maps'/Path(u).name
   if not pp.exists():pp=base/u
   z=pp.read_bytes();f=q.get('extras',{}).get('yomichiFallback')
   if f:z=z[f['offset']:f['offset']+f['bytes']]
  else:
   f=j['bufferViews'][q['bufferView']];k=f.get('byteOffset',0);z=data[k:k+f['byteLength']]
  # Emulate ordinary software path mip base around 256. Preserve direct
  # source asset mapping; sample at screen-space derivatives below.
  im=Image.open(io.BytesIO(z)).convert('RGB');im.thumbnail((256,256),Image.Resampling.BOX);levels=[np.asarray(im,float)/255]
  while min(im.size)>1:
   im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.Resampling.BOX);levels.append(np.asarray(im,float)/255)
  cache[ti]=levels;return levels
 def sample(levels,UV,lod):
  ii=int(np.clip(round(lod),0,len(levels)-1));a=levels[ii];h,w=a.shape[:2];uv=UV%1;xx=uv[:,0]*w-.5;yy=uv[:,1]*h-.5;x=np.floor(xx).astype(int);y=np.floor(yy).astype(int);tx=(xx-x)[:,None];ty=(yy-y)[:,None]
  return (a[y%h,x%w]*(1-tx)+a[y%h,(x+1)%w]*tx)*(1-ty)+(a[(y+1)%h,x%w]*(1-tx)+a[(y+1)%h,(x+1)%w]*tx)*ty
 for p in j['meshes'][0]['primitives']:
  m=j['materials'][p['material']];P=m['pbrMetallicRoughness'];C=np.array(P.get('baseColorFactor',[1,1,1,1]))[:3];M=P.get('metallicFactor',1.);rough=P.get('roughnessFactor',1.);sc=m.get('normalTexture',{}).get('scale',1.)
  maps=[image(P['baseColorTexture']['index']) if 'baseColorTexture' in P else None,image(m['normalTexture']['index']) if 'normalTexture'in m else None,image(P['metallicRoughnessTexture']['index']) if 'metallicRoughnessTexture'in P else None]
  _,I,T,N,A=tridata(j,data,p);UV=read(j,data,p['attributes']['TEXCOORD_0'])[I]
  for i,t in enumerate(T):
   D=t-O;z=D@F
   if min(z)<.025:continue
   X=(D@R/z/(math.tan(math.radians(66)/2)*W/H)+1)*.5*W-.5;Y=(1-D@U/z/math.tan(math.radians(66)/2))*.5*H-.5
   if max(X)<0 or min(X)>W-1 or max(Y)<0 or min(Y)>H-1:continue
   if not m.get('doubleSided',False) and np.dot(N[i],O-t.mean(0))<0:continue
   a=max(0,int(np.floor(min(X))));b=min(W-1,int(np.ceil(max(X))));c=max(0,int(np.floor(min(Y))));d=min(H-1,int(np.ceil(max(Y))));Q=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2])
   if abs(Q)<1e-10:continue
   px,py=np.meshgrid(np.arange(a,b+1),np.arange(c,d+1));w0=((Y[1]-Y[2])*(px-X[2])+(X[2]-X[1])*(py-Y[2]))/Q;w1=((Y[2]-Y[0])*(px-X[2])+(X[0]-X[2])*(py-Y[2]))/Q;w2=1-w0-w1
   ww=np.stack((w0,w1,w2),2)/z;dep=1/ww.sum(2);dd=depth[c:d+1,a:b+1];ok=(w0>=-1e-7)&(w1>=-1e-7)&(w2>=-1e-7)&(dep<dd)
   if not np.any(ok):continue
   dd[ok]=dep[ok];W2=ww[ok]*dep[ok,None];uv=W2@UV[i];pos=W2@t;geo=N[i];V=norm(O-pos);nn=np.tile(geo,(len(pos),1))
   # Conservative footprint, capped by source hardware mip base: approximate 
   # major footprint only; no claim of matching game anisotropic sampling.
   dUV=UV[i,1:]-UV[i,:1];dXY=np.column_stack((X[1:]-X[0],Y[1:]-Y[0]));lod=max(0,math.log2(max(1,np.linalg.norm(np.linalg.solve(dXY,dUV),axis=1).max()*256))) if abs(np.linalg.det(dXY))>1e-10 else 0
   if maps[0] is not None:col=C*linear(sample(maps[0],uv,lod))
   else:col=np.broadcast_to(C,(len(pos),3)).copy()
   if maps[1] is not None:
    zN=sample(maps[1],uv,lod)*2-1;zN[:,:2]*=sc;zN=norm(zN);S=np.linalg.solve(dUV,t[1:]-t[:1]);Ta=norm(S[0]-geo*np.dot(geo,S[0]));Bi=norm(np.cross(geo,Ta))*np.sign(np.dot(np.cross(geo,Ta),S[1]));nn=norm(zN@np.array([Ta,Bi,geo]))
   if maps[2] is not None: mr=sample(maps[2],uv,lod);r=np.clip(mr[:,1]*rough,.045,1);metal=mr[:,2]*M
   else:r=np.full(len(pos),rough);metal=np.full(len(pos),M)
   nv=np.maximum(.0005,np.sum(nn*V,1));nl=np.maximum(0,nn@L);h=norm(V+L);nh=np.maximum(0,np.sum(nn*h,1));vh=np.maximum(0,np.sum(V*h,1));a2=r**4
   D=a2/(np.pi*(nh*nh*(a2-1)+1)**2);Vis=.5/np.maximum(1e-5,nl*np.sqrt(nv*nv*(1-a2)+a2)+nv*np.sqrt(nl*nl*(1-a2)+a2))
   F0=.04*(1-metal[:,None])+col*metal[:,None];Fr=F0+(1-F0)*(1-vh[:,None])**5
   direct=np.array([3.79177,3.49807,2.84906])*nl[:,None]*((1-Fr)*(1-metal[:,None])*col+np.pi*(D*Vis)[:,None]*Fr)
   E=np.array([.42,.48,.58]);amb=col*(1-F0)*(1-metal[:,None])*E
   lin=direct+amb; mapped=lin/(1+lin)
   rgb[c:d+1,a:b+1][ok]=np.clip(srgb(mapped),0,1)
 return Image.fromarray(np.uint8(rgb*255+.5))
old=base/'district-road.glb.gz';new=out/'district-road.glb.gz'
for name,origin,yaw,pitch,wh in [('ordinary-ground',[10.6,1.605,23.95],1.5685,.1,(640,400)),('curb-close',[14.6,1.0,25.55],1.78,-.42,(640,400))]:
 a=render(old,origin,yaw,pitch,wh);b=render(new,origin,yaw,pitch,wh);W,H=wh;O=Image.new('RGB',(2*W,H+27),'white');O.paste(a,(0,27));O.paste(b,(W,27));d=ImageDraw.Draw(O);d.text((8,7),'BEFORE exact R17 mesh and source maps | CPU material proxy','black');d.text((W+8,7),'AFTER candidate metric UV and physical scans | CPU proxy','black');O.save(out/(name+'.jpg'),quality=92)
