"""Metric LOD made by reprojecting the author's scanned wisteria leaf surface, not the spring flower, catalogue example or a camera-facing billboard."""
from pathlib import Path
from glbutil import readglb,av
from scipy import ndimage,spatial
from PIL import Image
import numpy as np,io,ctypes,subprocess,sys
P=Path(__file__).resolve().parent
def photo():
 j,b=readglb(P/'source/fuji.glb');ps=[];uvs=[];ts=[];offset=0
 for m in j['meshes']:
  for q in m['primitives']:
   mat=j['materials'][q['material']]
   if 'leaf' not in mat['name'].lower():continue
   p=av(j,b,q['attributes']['POSITION']);uv=av(j,b,q['attributes']['TEXCOORD_0']);t=av(j,b,q['indices']).ravel().reshape(-1,3).astype('i4')+offset;offset+=len(p);ps.append(p);uvs.append(uv);ts.append(t)
 p=np.vstack(ps);uv=np.vstack(uvs);t=np.vstack(ts);normal,width,along=np.linalg.eigh(np.cov(p.T))[1].T
 # At frame 0, the narrow unattached end of the petiole is on the far -X of the source scan.
 front=np.column_stack((width,along,normal));xyz=p@front;lim=xyz.min(0);span=np.ptp(xyz,axis=0);sc=940/span[1];proj=xyz.copy();proj[:,:2]=(xyz[:,:2]-lim[:2])*sc+3;W,H=(np.ceil(span[:2]*sc).astype(int)+7);di=next(m for m in j['materials']if 'leaf'in m['name'].lower())['pbrMetallicRoughness']['baseColorTexture']['index'];ii=j['images'][j['textures'][di]['source']];v=j['bufferViews'][ii['bufferView']];off=v.get('byteOffset',0);im=np.asarray(Image.open(io.BytesIO(b[off:off+v['byteLength']])).convert('RGB')).copy()
 so=P/'working/scan_project.so';subprocess.run(['c++','-O2','-std=c++17','-shared','-fPIC',str(P/'scan_project.cpp'),'-o',str(so)],check=True)
 fn=ctypes.CDLL(str(so)).photo;fn.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int];pp=np.ascontiguousarray(proj,dtype='f');uu=np.ascontiguousarray(uv,dtype='f');tt=np.ascontiguousarray(t,dtype=np.int32);rgba=np.zeros((H,W,4),np.uint8);depth=np.full((H,W),-np.inf,np.float32);fn(len(tt),pp.ctypes.data,uu.ctypes.data,tt.ctypes.data,im.ctypes.data,im.shape[1],im.shape[0],rgba.ctypes.data,depth.ctypes.data,W,H)
 # Record source projection and depth before any trimming for reproducibility.
 Image.fromarray(rgba).save(P/'working/fuji-actual.png');np.savez_compressed(P/'working/fuji-frame.npz',rgba=rgba,depth=depth,scale=np.array(sc));print('sourceLeafTris',len(t),'projected atlas',W,H,'source range',lim,span,'row coverage quarters',np.array_split(rgba[:,:,3]>0,4)[0].sum(),(rgba[:,:,3]>0).sum(),flush=True)
if __name__=='__main__':photo()
