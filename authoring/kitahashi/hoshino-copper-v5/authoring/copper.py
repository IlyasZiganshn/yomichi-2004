"""Locally transfer the real plate pigment and normal onto two underlying pier front surfaces.
Only concealed overlap band <=1.8 mm is cut; true macro copper plate geometry, edges and carrier frames remain.
"""
from build import *
from PIL import Image
def selectfaces(q,sel):
 ids,ix=np.unique(q['I'][sel],return_inverse=True);return {**q,'P':q['P'][ids],'N':q['N'][ids],'uv':q['uv'][ids],'I':ix.reshape(-1,3).astype('i4'),'col':None}
def normals(q):
 t=q['P'][q['I']];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);return n/np.maximum(1e-12,np.linalg.norm(n,axis=1)[:,None])
def clean(q):
 # The underlying body front plane is z=.055. Cut only hidden back or near-contact
 # overlap band through z=.0568, preserving all plate front caps and macro bevel relief.
 z=clip(q,[[-100,-100,-100],[100,100,.0568]],True)
 if not len(z['I']):return z
 p=z['P'];n=z['N'].copy();a=(np.clip((.061-p[:,2])/.0042,0,1)*np.clip((.77-n[:,2])/.77,0,1)*.48)[:,None];n=(1-a)*n+a*np.array([0,0,1]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-7);z['N']=n.astype('f4');return z
def patch(h,n,F,role,sign=None):
 q=h.parts[n][0];p=q['P'];nx=normals(q);sel=nx[:,2]>.999;f=selectfaces(q,sel);other=selectfaces(q,~sel);A=p.min(0);B=p.max(0)
 if not hasattr(h,'pier_patches'):h.pier_patches={}
 if n not in h.pier_patches:
  W,H=240,1536;depth=np.full((H,W),-1e5,'f4');C=np.zeros((H,W,3),'u1');N=np.full((H,W,3),128,'u1');N[:,:,2]=255;cache={}
  def load(i,kind):
   k=(i,kind)
   if k in cache:return cache[k]
   m=h.g.j['materials'][i];tx=m['pbrMetallicRoughness']['baseColorTexture']['index'] if kind=='color' else m['normalTexture']['index'];ii=h.g.j['textures'][tx]['source'];im=Image.open(io.BytesIO(h.g.view(h.g.j['images'][ii]['bufferView'])));im.thumbnail((1024,1024),Image.Resampling.LANCZOS);a=np.asarray(im.convert('RGB'));im.close()
   if kind=='color':
    f=m.get('extras',{}).get('finish','cu_green');old,new={'cu_dark':((69,88,78),(80,93,86)), 'cu_green':((102,127,111),(89,104,94)), 'cu_brown':((95,84,68),(86,96,84))}[f];a=np.clip(a.astype('i2')+np.asarray(new)-np.asarray(old),0,255).astype('u1')
   cache[k]=a;return a
  for v in [f]+[q for k,ms in h.parts.items()if k.startswith(n.replace('Pier','PierPlates'))for q in ms]:
   col=load(v['m'],'color');nm=load(v['m'],'normal');p=v['P'];xy=(p[:,:2]-A[:2])/(B[:2]-A[:2]);xy[:,0]*=W;xy[:,1]=(1-xy[:,1])*H;uv=v['uv'];nn=normals(v)
   for ti,ii in enumerate(v['I']):
    if nn[ti,2]<=.0001:continue
    points=xy[ii];lo=np.maximum(np.floor(points.min(0)).astype(int),0);hi=np.minimum(np.ceil(points.max(0)).astype(int),[W-1,H-1]);
    if (hi<lo).any():continue
    X,Y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5);l=points[1]-points[0];r=points[2]-points[0];d=l[0]*r[1]-l[1]*r[0]
    if abs(d)<1e-7:continue
    u=((X-points[0,0])*r[1]-(Y-points[0,1])*r[0])/d;v0=(l[0]*(Y-points[0,1])-l[1]*(X-points[0,0]))/d;w=1-u-v0;z=w*p[ii[0],2]+u*p[ii[1],2]+v0*p[ii[2],2];dy=slice(lo[1],hi[1]+1);dx=slice(lo[0],hi[0]+1);D=depth[dy,dx];take=(u>-1e-5)&(v0>-1e-5)&(w>-1e-5)&(z>D)
    if not take.any():continue
    D[take]=z[take];st=w[take,None]*uv[ii[0]]+u[take,None]*uv[ii[1]]+v0[take,None]*uv[ii[2]];st=st%1.;
    def sample(a):return a[np.minimum((st[:,1]*a.shape[0]).astype(int),a.shape[0]-1),np.minimum((st[:,0]*a.shape[1]).astype(int),a.shape[1]-1)]
    C[dy,dx][take]=sample(col);N[dy,dx][take]=sample(nm)
  assert (depth>-1e4).mean()>.98,('raster hole',n,(depth>-1e4).mean());C[depth<-1e4]=np.array([89,104,94]);N[depth<-1e4]=[128,128,255]
  t=h.w.tex(Image.fromarray(C),n+':projected original copper pigment',False,1536);nn=h.w.tex(Image.fromarray(N),n+':projected original copper normal',False,1536);m={'name':n+' actual layered patina transfer (original plate UV)','doubleSided':True,'normalTexture':{'index':nn,'scale':1},'pbrMetallicRoughness':{'baseColorTexture':{'index':t},'baseColorFactor':[1,1,1,1],'metallicFactor':0,'roughnessFactor':.62}}
  mi=len(h.w.j['materials']);h.w.j['materials'].append(m);h.pier_patches[n]=mi;h.report.setdefault('pier_pigment_transfer',{})[n]={'atlas':[W,H],'filledFraction':round(float((depth>-1e4).mean()),5),'sourceBaseAndSourcePlateTextureSamples':True,'macroGeometryPreserved':True,'removedContactBandDepthMillimeters':1.8}
 ff=tx(f,F);ff['uv']=((f['P'][:,:2]-A[:2])/(B[:2]-A[:2])).astype('f4');ff['uv'][:,1]=1-ff['uv'][:,1]
 if sign:ff=clip(ff,sign,True)
 h.raws[h.pier_patches[n]].append(ff);h.record[(role,n+' / original front with projected pigment and normal')]+=len(ff['I']);other=tx(other,F)
 if sign:other=clip(other,sign,True)
 h.add(other,role)
