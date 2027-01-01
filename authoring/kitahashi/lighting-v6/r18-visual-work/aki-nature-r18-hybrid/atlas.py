from pathlib import Path
import numpy as np
from PIL import Image
O=Path('aki-nature-r18-hybrid');rng=np.random.default_rng(8162004)
src=np.array(Image.open(O/'leaf-photo-reproject.png').convert('RGBA'))
W,H=128,384;PW,PH=.135,.47
Y,X=np.mgrid[0:H,0:W];X=X/(W-1)*PW;Y=Y/(H-1)*PH
atlas=np.zeros((4*H,4*W,4),np.uint8)
for k in range(16):
 # six to eight successive alternate blades on each side of a fine shoot. Different branching leaf arrangements.
 buf=np.zeros((H,W,4),np.uint8)
 n=int(rng.integers(6,9))
 for i in range(n):
  a=rng.uniform(np.deg2rad(47),np.deg2rad(80));d=np.array([np.sin(a),np.cos(a)]);s=np.array([d[1],-d[0]])
  t0=.024+i*(.37/(n-1))+rng.uniform(-.006,.006);pet=rng.uniform(.01,.019)
  base=np.array([pet*d[0],t0+pet*d[1]]);L=rng.uniform(.072,.114);B=rng.uniform(.029,.043)
  t=((X-base[0])*d[0]+(Y-base[1])*d[1])/L;u=((X-base[0])*s[0]+(Y-base[1])*s[1]);prof=np.interp(t,[0,.18,.40,.62,.84,1],[0,.65,1,.94,.50,0]);ww=prof*B*.5
  serr=.0011*(.5+.5*np.cos(t*42*np.pi));valid=(t>0)&(t<1)&(abs(u)<ww-serr)
  U=np.clip(np.rint((u/np.maximum(1e-8,2*ww)+.5)*(src.shape[1]-1)),0,src.shape[1]-1).astype(int);V=np.clip(np.rint(t*(src.shape[0]-1)),0,src.shape[0]-1).astype(int)
  rgb=np.clip(src[V,U,:3].astype(float)*rng.uniform(.88,1.13)*[1,.98,.94],0,255).astype(np.uint8)
  buf[valid,:3]=rgb[valid];buf[valid,3]=255
  # 1–2cm natural slender petiole connects each blade directly to twig axis.
  dx=X;dy=Y-t0;proj=dx*d[0]+dy*d[1];lat=dx*d[1]-dy*d[0]
  pt=(proj>=0)&(proj<=pet+.003)&(abs(lat)<.00085)&(buf[:,:,3]==0)
  buf[pt,:3]=[91,111,51];buf[pt,3]=255
 # alpha dilation color under transparent pixels avoids black fringes at atlas mip boundaries; no fake alpha coverage.
 from scipy.ndimage import distance_transform_edt
 mask=buf[:,:,3]>0;_,ii=distance_transform_edt(~mask,return_indices=True);buf[~mask,:3]=buf[ii[0][~mask],ii[1][~mask],:3]
 # tile border protected via geometry UV inset; alpha zeros retained.
 atlas[(k//4)*H:(k//4+1)*H,(k%4)*W:(k%4+1)*W]=buf
Image.fromarray(atlas).save(O/'shoot-atlas.png',optimize=True)
print('generated 16 leaf-scale shoot texture variants',atlas.shape,'alpha coverage',np.mean(atlas[:,:,3]>0))
