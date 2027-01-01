"""Feed the existing native C++ path tracer precisely the in-game glTF meshes
with world transforms, per-triangle sampled reflectance and actual plant masks.
This is an illumination bake, not a geometry budget or painted AO.
"""
from pathlib import Path
import json,numpy as np,io,math,gzip,struct,sys,hashlib
from PIL import Image
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'infra'))
from models import av,readglb
def srgb(c):return np.where(c<=.0031308,12.92*c,1.055*np.maximum(c,.000001)**(1/2.4)-.055)
def linear(c):return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def mat(node):
 if 'matrix'in node:return np.array(node['matrix']).reshape(4,4).T
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()@np.diag(node.get('scale',[1,1,1]));m[:3,3]=node.get('translation',[0,0,0]);return m
def run(d,out):
 out.mkdir(parents=True,exist_ok=True);p=d/'imports';doc=json.loads((p/'placements.json').read_text());scene=out/'scene.f32';opt=out/'materials.u8';uvf=out/'scene.f32.alpha-uv.f32'
 f,g,h=[open(q,'wb')for q in[scene,opt,uvf]];ntri=0;maskList={};masks=[]
 def write(pts,col,kind,uv,lay=-1):
  nonlocal ntri
  z=len(pts);a=np.empty((z,12),dtype='<f4');a[:,:9]=pts.reshape(-1,9);a[:,9:]=np.clip(col,0,1);a.tofile(f);np.asarray(np.broadcast_to(kind,(z,)),dtype='u1').tofile(g);u=np.zeros((z,7),dtype='<f4');u[:,6]=lay
  if uv is not None:u[:,:6]=uv.reshape(-1,6)
  u.tofile(h);ntri+=z
 # Preserve unmasked native geometry. Its RGB calibrations correspond to
 # measured face reflectance in the same ABI as the original native tracer.
 dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);old=np.frombuffer(gzip.decompress((d/'scene.bin.gz').read_bytes()),dtype=dt).reshape(-1,3);old=old[old['flag'][:,0]!=-1];oc=old['flag'][:,0];oa=np.zeros(len(old),dtype=np.uint8);oa[oc==1]=1;oa[oc==2]=2;write(old['p'],old['c'][:,0]/255,oa,None)
 modelInfo={m['id']:m for m in doc['models']}
 for model in modelInfo:
  instances=[row for row in doc['instances']if row['model']==model];fpath=p/modelInfo[model]['url'];j,b=readglb(fpath);mats=j.get('materials',[]);nodes=j['nodes']; images={}
  def getImage(ix):
   if ix not in images:
    im=j['images'][ix];bv=j['bufferViews'][im['bufferView']];off=bv.get('byteOffset',0);im=Image.open(io.BytesIO(b[off:off+bv['byteLength']])).convert('RGBA');images[ix]=im
   return images[ix]
  def geometry(nodeid,parent):
   node=nodes[nodeid];m=parent@mat(node)
   for child in node.get('children',[]):yield from geometry(child,m)
   if 'mesh'not in node:return
   for pr in j['meshes'][node['mesh']]['primitives']:
    at=pr['attributes'];mode=pr.get('mode',4); 
    if mode!=4:continue
    raw=av(j,b,at['POSITION']);raw=raw@m[:3,:3].T+m[:3,3]
    ind=av(j,b,pr['indices']).reshape(-1).astype(np.int64)if 'indices'in pr else np.arange(len(raw))
    if len(ind)%3:continue
    ind=ind.reshape(-1,3);ma=mats[pr.get('material',0)]if mats else {};pm=ma.get('pbrMetallicRoughness',{});factor=np.array(pm.get('baseColorFactor',[1,1,1,1]),dtype=float)[:3];col=np.broadcast_to(factor,(len(ind),3)).copy();uv=None;lay=-1;tc=pm.get('baseColorTexture')
    rgb=None
    if tc is not None:
     t=j['textures'][tc['index']];imj=t.get('source',t.get('extensions',{}).get('EXT_texture_webp',{}).get('source',-1));im=getImage(imj);layer=tc.get('texCoord',0);xs=tc.get('extensions',{}).get('KHR_texture_transform',{});layer=xs.get('texCoord',layer);key='TEXCOORD_'+str(layer)
     if key in at:
      uvi=av(j,b,at[key]) *np.array(xs.get('scale',[1,1]));theta=xs.get('rotation',0);rt=np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]]);uvi=uvi@rt.T+np.array(xs.get('offset',[0,0]));uv=uvi[ind]
      uvmean=uv.mean(1)%1;sm=np.asarray(im.resize((min(im.width,256),min(im.height,256)),Image.Resampling.BOX));rgb=sm[np.minimum((uvmean[:,1]*sm.shape[0]).astype(int),sm.shape[0]-1),np.minimum((uvmean[:,0]*sm.shape[1]).astype(int),sm.shape[1]-1),:3].astype(float)/255;col*=linear(rgb)
      if ma.get('alphaMode')=='MASK':
       ic=(model,imj,ma.get('alphaCutoff',.5))
       if ic not in maskList:
        if len(masks)>=96:raise ValueError('too many cutout atlases')
        maskList[ic]=len(masks);alpha=im.getchannel('A').resize((128,128),Image.Resampling.BOX);masks.append(np.where(np.asarray(alpha)/255>=ic[-1],255,0).astype('u1'))
       lay=maskList[ic]
    if 'COLOR_0' in at:col*=av(j,b,at['COLOR_0'])[ind].mean(1)[:,:3]
    alpha=ma.get('alphaMode','OPAQUE');glass='glass'in ma.get('name','').lower() or pm.get('baseColorFactor',[1]*4)[3]<.7
    kind=1 if alpha=='BLEND' and glass else 2 if alpha=='MASK' else 0
    yield raw,ind,srgb(col),kind,uv,lay,ma.get('doubleSided',False)
  data=[]
  for root in j.get('scenes',[{'nodes':list(range(len(nodes)))}])[j.get('scene',0)].get('nodes',[]):data.extend(geometry(root,np.eye(4)))
  for row in instances:
   ss=row.get('scale',1);scale=[ss]*3 if isinstance(ss,(float,int))else ss;angle=row.get('yaw',0.);xm=Rotation.from_rotvec([0,angle,0]).as_matrix()@np.diag(scale);tr=np.array(row.get('position',[0,0,0]))
   for raw,ind,col,kind,uv,lay,double in data:
    pts=(raw@xm.T+tr)[ind];flip=np.linalg.det(xm)<0
    if flip:pts=pts[:,[0,2,1]];uv=uv[:,[0,2,1]] if uv is not None else None
    write(pts,col,kind,uv if lay>=0 else None,lay)
  print(model,len(instances),ntri,flush=True)
 f.close();g.close();h.close()
 # The original native tracer supports <=32 layers. Pack independent cutout masks
 # in 4x4 128px cells of each 512px page without changing source UV interpolation.
 U=np.memmap(uvf,dtype='<f4',mode='r+').reshape(-1,7);layer=U[:,6].astype(np.int16);npg=max(1,(len(masks)+15)//16);pages=np.zeros((npg,512,512),'u1')
 for idx,mask in enumerate(masks):
  pg=idx//16;cx=idx%4;cy=(idx%16)//4;i=layer==idx
  pages[pg,cy*128:cy*128+128,cx*128:cx*128+128]=mask
  # Half-texel margin keeps atlas sampling in its own isolated cell.
  for k in [0,2,4]:U[i,k]=cx*.25+(np.clip(U[i,k],0,1)*127+.5)/512;U[i,k+1]=cy*.25+(np.clip(U[i,k+1],0,1)*127+.5)/512
  U[i,6]=pg
 U.flush();(out/'scene.f32.alpha.u8').write_bytes(struct.pack('<3I',512,512,npg)+pages.tobytes())
 print('actual triangles',ntri,'cutout masks',len(masks),'native pages',npg)
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))
