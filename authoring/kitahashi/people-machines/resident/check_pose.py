from gltfutil import *
from PIL import Image, ImageDraw
import io
R=Path(__file__).resolve().parents[1];B=GL(R/'resident/deliver/imports/residents/kana.glb');f=np.load(R/'proof/kana-poses.npz');A=np.array(Image.open(io.BytesIO(B.buf(B.g['images'][0]['bufferView']))).convert('RGB'));F=f['indices'].reshape(-1,3);uv=f['uv'][F].mean(1)%1;rgb=A[np.clip((uv[:,1]*A.shape[0]).astype(int),0,A.shape[0]-1),np.clip((uv[:,0]*A.shape[1]).astype(int),0,A.shape[1]-1)].astype(float)
near=['p0','p8','p16','p24','idle'];out=Image.new('RGB',(5*180,2*275),(185,186,183));dr=ImageDraw.Draw(out)
for i,key in enumerate(near):
 for row,ang in enumerate([.08,.82]):
  xyz=f[key];vx=[np.cos(ang),0,-np.sin(ang)];vz=[np.sin(ang),.015,np.cos(ang)];x=xyz@vx*148;z=xyz@vz;uvp=np.c_[x+90,-xyz[:,1]*148+255];pts=xyz[F];N=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]);N/=np.maximum(np.linalg.norm(N,axis=1)[:,None],.000001);br=.80+.20*np.abs(N@np.array([.29,.47,.81]));col=np.clip(rgb*br[:,None],0,255).astype(int)
  for t in np.argsort(z[F].mean(1)):
   a=uvp[F[t]]+[i*180,row*275];dr.polygon([tuple(q) for q in a],fill=tuple(col[t]))
  dr.text((i*180+5,row*275+5),key,fill='black')
out.save(R/'proof/retarget-poses.jpg',quality=92)
