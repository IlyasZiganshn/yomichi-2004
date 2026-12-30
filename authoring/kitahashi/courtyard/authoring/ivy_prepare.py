"""Extract original photographed ivy from TRIANGLESCAN's CC BY4 wall scan. Preserve its real spatial relationships and UVs. No synthetic leaf cards."""
from pathlib import Path
import numpy as np,json,io
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter
from glbutil import readglb,av,GLB,texture
P=Path(__file__).resolve().parent
def ivy():
 j,b=readglb(P/'source/ivy.glb');p=j['meshes'][0]['primitives'][0];att=p['attributes'];R=np.eye(4)
 for node in j['nodes']:
  if 'matrix'in node:R=R@np.reshape(node['matrix'],(4,4)).T
 pt=av(j,b,att['POSITION'])@R[:3,:3].T+R[:3,3];nn=av(j,b,att['NORMAL'])@R[:3,:3].T;uv=av(j,b,att['TEXCOORD_0']);tri=av(j,b,p['indices']).ravel().reshape(-1,3);mat=j['materials'][0];d=mat['pbrMetallicRoughness'];o=GLB()
 def img(t):
  v=j['bufferViews'][j['images'][j['textures'][t]['source']]['bufferView']];k=v.get('byteOffset',0);return Image.open(io.BytesIO(b[k:k+v['byteLength']])).convert('RGB')
 color=img(d['baseColorTexture']['index']);im=np.array(color);h,w=im.shape[:2]
 # Determine image sampling from the exact source UV0, preserving texture content.
 weight=np.array([[1/3,1/3,1/3],[.72,.14,.14],[.14,.72,.14],[.14,.14,.72],[.50,.40,.10],[.1,.50,.40],[.40,.1,.50]])
 u=np.einsum('fkq,sk->fsq',uv[tri],weight);s=im[(u[:,:,1]*h).astype(int)%h,(u[:,:,0]*w).astype(int)%w].astype(float)/255;R,G,B=np.moveaxis(s,-1,0);l=G*1.24-R*.68-B*.56;plant=(l>.043)&(G>R*1.04)&(G>B*1.015)&(G>.08)
 # Align scan face horizontal normal to +z; local y vertical is survey height, anchored to lowest retained shoot.
 normal=np.array([-.35,0,.937]);normal/=np.linalg.norm(normal);right=np.array([normal[2],0,-normal[0]]);T=np.stack([right,[0,1,0],normal]);pt=pt@T.T;nn=nn@T.T
 def render(mask,path):
  t=tri[mask];pp=pt[t];cent=pp.mean(1);s=im[((uv[t].mean(1)[:,1]%1)*h).astype(int),((uv[t].mean(1)[:,0]%1)*w).astype(int)];xmin,ymin=pt[:,:2].min(0);xmax,ymax=pt[:,:2].max(0);sf=530/(ymax-ymin);im2=Image.new('RGB',(int((xmax-xmin)*sf)+8,538),(116,104,87));dr=ImageDraw.Draw(im2)
  for ix in np.argsort(cent[:,2]):dr.polygon([(round((v[0]-xmin)*sf)+4,round((ymax-v[1])*sf)+4) for v in pp[ix]],fill=tuple(s[ix]))
  im2.save(path)
 # Exclude both cast drainpipe and studio edge by their surveyed image contour. Infer the masonry back plane only from the broad, nearly neutral mortar left of the pipe.
 mean=pt[tri].mean(1);norm=(mean[:,:2]-pt[:,:2].min(0))/np.ptp(pt[:,:2],axis=0);u,v=norm.T
 wall=(u<.658)&(u>.055)&(v>.04)&(v<.98)&(plant.sum(1)==0);D=np.c_[mean[:,:2],np.ones(len(tri))];sel=np.where(wall)[0];rng=np.random.default_rng(17);best=-1
 for k in range(220):
  tt=rng.choice(sel,3,replace=False)
  try:coeff=np.linalg.solve(D[tt],mean[tt,2])
  except np.linalg.LinAlgError:continue
  val=np.abs(mean[sel,2]-D[sel]@coeff)<.24;score=val.sum()
  if score>best:best=score;plane=coeff
 residual=mean[:,2]-D@plane
 bot=(1-v);spine=.30+.055*v+.018*np.sin(v*11);roi=(u<(.70-.18*v))&(u>np.maximum(.015,.21*v-.05))&(v<.984)&(v>.014)
 seeds=(plant.sum(1)>=3)&roi
 from scipy.spatial import cKDTree
 near=cKDTree(mean[seeds][:,:2]).query(mean[:,:2])[0]
 dark=(s.mean(1).mean(1)<.30)
 stems=(np.abs(u-spine)<.065)&(dark|((residual>.16)&(near<.9)))
 keep=seeds|((residual>.26)&(near<1.09))|((plant.sum(1)>=1)&(near<.42)&(residual>-.20))|stems
 mask=roi&keep
 render(np.ones(len(tri),bool),P/'scan-full.jpg');render(mask,P/'scan-extraction.jpg')
 print('selected',np.sum(mask), '/',len(tri), 'world bbox',pt.min(0),pt.max(0))
 # Results are a true open mesh: existing physical venation, scan-matched diffuse, normals and AO data. Do not invent foliage to fill imperfect capture.
 import subprocess,ctypes
 from scipy import ndimage
 tri=tri[mask];use,ii=np.unique(tri,return_inverse=True);pt=pt[use];uv=uv[use];sf=1.84/np.ptp(pt[:,1])
 # Remove only the wall's slope; the surviving leaf blades keep photographed depth and shading. Prune 1% of isolated noisy points next to the pipe.
 residual=pt[:,2]-(pt[:,0]*plane[0]+pt[:,1]*plane[1]+plane[2]);pt=pt.copy();z0=np.percentile(residual,1.);pt[:,2]=np.maximum(0,residual-z0)*.67
 pt*=sf;pt-=np.array([np.median(pt[:,0]),np.min(pt[:,1]),np.min(pt[:,2])]);lo=pt.min(0);hi=pt.max(0);scale=680/1.84;proj=pt.copy();proj[:,0]=(pt[:,0]-lo[0])*scale+3;proj[:,1]=(hi[1]-pt[:,1])*scale+3;W=int(np.ceil((hi[0]-lo[0])*scale))+7;H=687
 so=P/'working/scan_project.so';subprocess.run(['c++','-O2','-std=c++17','-fPIC','-shared',str(P/'scan_project.cpp'),'-o',str(so)],check=True);fn=ctypes.CDLL(str(so)).photo;fn.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int]
 pp=np.ascontiguousarray(proj,dtype='f');uu=np.ascontiguousarray(uv,dtype='f');tt=np.ascontiguousarray(ii.reshape(-1,3),dtype=np.int32);raw=np.zeros((H,W,4),np.uint8);depth=np.full((H,W),-np.inf,np.float32);fn(len(tt),pp.ctypes.data,uu.ctypes.data,tt.ctypes.data,im.ctypes.data,w,h,raw.ctypes.data,depth.ctypes.data,W,H)
 msk=raw[:,:,3]>0;near=ndimage.distance_transform_edt(~msk,return_distances=False,return_indices=True);rgb=raw[near[0],near[1],:3];dd=ndimage.gaussian_filter(depth[near[0],near[1]],2.);img=Image.fromarray(np.dstack([rgb,raw[:,:,3]]));buf=io.BytesIO();img.quantize(256,method=Image.Quantize.FASTOCTREE).save(buf,'PNG',optimize=True);m={'name':'Climbing ivy leaves / TRIANGLESCAN photogrammetry','doubleSided':True,'alphaMode':'MASK','alphaCutoff':.39,'pbrMetallicRoughness':{'metallicFactor':0.,'roughnessFactor':.88,'baseColorTexture':{'index':o.tex(buf.getvalue(),'image/png','Measured ivy contour, original photographic colour')}}};o.d['materials']=[m]
 X,Y=np.meshgrid(np.linspace(0,W-1,25),np.linspace(0,H-1,65));x=X.ravel();y=Y.ravel();vv=np.c_[(x-3)/scale+lo[0],hi[1]-(y-3)/scale,dd[y.astype(int),x.astype(int)]];tu=np.c_[x/(W-1),y/(H-1)];tr=[]
 for i in range(Y.shape[0]-1):
  for k in range(X.shape[1]-1):
   xa,xb=map(int,X[i,k:k+2]);ya,yb=int(Y[i,k]),int(Y[i+1,k])
   if msk[ya:yb+1,xa:xb+1].mean()<.010:continue
   v=i*X.shape[1]+k;tr.extend([[v,v+X.shape[1],v+1],[v+1,v+X.shape[1],v+X.shape[1]+1]])
 tr=np.asarray(tr);ns=np.zeros_like(vv);q=np.cross(vv[tr[:,1]]-vv[tr[:,0]],vv[tr[:,2]]-vv[tr[:,0]]);[np.add.at(ns,tr[:,j],q)for j in range(3)];ns/=np.maximum(1e-7,np.linalg.norm(ns,axis=1))[:,None]
 prim=o.prim({'POSITION':[vv],'NORMAL':[ns],'TEXCOORD_0':[tu],'idx':[tr.ravel()]},0);out=P/'out/assets/courtyard/climbing-ivy.glb';o.write(out,[prim]);print('final measured ivy bounds',vv.min(0),vv.max(0),'triangles',len(tr),'bytes',out.stat().st_size)
if __name__=='__main__':ivy()
