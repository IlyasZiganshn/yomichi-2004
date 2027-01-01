"""CPU orthographic mesh and albedo diagnostic, not a game screenshot."""
import numpy as np,sys,gzip,json,struct,io
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,'../commerce-r16');from detail_inspect import tridata,read
from collections import defaultdict
def load(fn):
 raw=gzip.decompress(Path(fn).read_bytes());L=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+L]),raw[28+L:]
def picture(fn,bounds,wh,angle=0):
 j,b=load(fn);W,H=wh;x0,x1,y0,y1=bounds;depth=np.full((H,W),np.inf);rgb=np.zeros((H,W,3),np.float32)+.86;maps={}
 def texture(ti):
  if ti in maps:return maps[ti]
  a=j['images'][j['textures'][ti]['source']];u=a.get('uri');z=None
  if u:
   f=Path('out/maps')/Path(u).name
   if not f.exists():f=Path('../r17-light/imports/infra')/u
   z=f.read_bytes()
   if ('yomichiFallback' in a.get('extras',{})):
    f=a['extras']['yomichiFallback'];z=z[f['offset']:f['offset']+f['bytes']]
  else:
   f=j['bufferViews'][a['bufferView']];start=f.get('byteOffset',0);z=b[start:start+f['byteLength']]
  maps[ti]=np.asarray(Image.open(io.BytesIO(z)).convert('RGB'),float)/255;return maps[ti]
 for p in j['meshes'][0]['primitives']:
  mat=j['materials'][p['material']];P=mat['pbrMetallicRoughness'];col=np.array(P.get('baseColorFactor',[1,1,1,1]))[:3];tex=texture(P['baseColorTexture']['index']) if 'baseColorTexture' in P else None
  _,I,T,N,A=tridata(j,b,p);uv=read(j,b,p['attributes']['TEXCOORD_0'])[I] if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(T),3,2))
  for i,q in enumerate(T):
   qx=q[:,2]*np.cos(angle)+q[:,0]*np.sin(angle);qz=q[:,0]*np.cos(angle)-q[:,2]*np.sin(angle)
   u=(qx-x0)/(x1-x0)*(W-1);v=(y1-q[:,1])/(y1-y0)*(H-1);D=(v[1]-v[2])*(u[0]-u[2])+(u[2]-u[1])*(v[0]-v[2])
   if abs(D)<1e-10 or max(u)<0 or min(u)>W-1 or max(v)<0 or min(v)>H-1:continue
   xa=max(0,int(np.floor(min(u))));xb=min(W-1,int(np.ceil(max(u))));ya=max(0,int(np.floor(min(v))));yb=min(H-1,int(np.ceil(max(v))))
   X,Y=np.meshgrid(np.arange(xa,xb+1),np.arange(ya,yb+1));w0=((v[1]-v[2])*(X-u[2])+(u[2]-u[1])*(Y-v[2]))/D;w1=((v[2]-v[0])*(X-u[2])+(u[0]-u[2])*(Y-v[2]))/D;w2=1-w0-w1;dep=w0*qz[0]+w1*qz[1]+w2*qz[2]
   pp=depth[ya:yb+1,xa:xb+1];ok=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)&(dep<pp)
   if not np.any(ok):continue
   pp[ok]=dep[ok]
   c=np.broadcast_to(col**(1/2.2),(sum(ok.ravel()),3)).copy()
   if tex is not None:
    U=(w0[ok,None]*uv[i,0]+w1[ok,None]*uv[i,1]+w2[ok,None]*uv[i,2])%1
    ix=np.minimum(tex.shape[1]-1,(U[:,0]*tex.shape[1]).astype(int));iy=np.minimum(tex.shape[0]-1,(U[:,1]*tex.shape[0]).astype(int));c*=tex[iy,ix]
   L=np.array([-.8,.55,.38]);L/=np.linalg.norm(L);n=N[i];light=.50+.5*max(0,np.dot(n,L));rgb[ya:yb+1,xa:xb+1][ok]=np.clip(c*light,0,1)
 return Image.fromarray(np.uint8(rgb*255+.5))
old='../r17-light/imports/infra/kitahashi-gate.glb.gz';new='out/kitahashi-gate.glb.gz'
for name,bounds,wh,a in [('full',(-3.8,3.8,0,9.5),(555,695),0),('brick-close',(1.78,2.82,.35,2.44),(450,750),.25)]:
 A=picture(old,bounds,wh,a);B=picture(new,bounds,wh,a);O=Image.new('RGB',(wh[0]*2,wh[1]+27),'white');O.paste(A,(0,27));O.paste(B,(wh[0],27));d=ImageDraw.Draw(O);d.text((8,8),'BEFORE: actual R16b mesh',fill='black');d.text((wh[0]+8,8),'AFTER: candidate, mesh/albedo diagnostic',fill='black');O.save('out/'+name+'-comparison.jpg',quality=91)
