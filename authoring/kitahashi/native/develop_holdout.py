"""Camera-only QA: apply exact photographic display transfer at a stated manual EV.
Doesn't change or replace gameplay. python develop_holdout.py raw W H output.png multiplier
"""
import numpy as np,sys
from PIL import Image
p,W,H,out,k=sys.argv[1:];a=np.fromfile(p,dtype='<f4').reshape(int(H),int(W),3);assert np.isfinite(a).all();c=np.maximum(0,a)*float(k);l=c@np.array([.2126,.7152,.0722]);s=np.maximum(l-.48,0);L=np.where(l<=.48,l,.48+s/(1+s/.52));rgb=c*(L/np.maximum(1e-8,l))[:,:,None];mx=rgb.max(2);f=np.where(mx>1,np.clip((1-L)/np.maximum(.00001,mx-L),0,1),1);rgb=L[:,:,None]+(rgb-L[:,:,None])*f[:,:,None];im=np.clip(np.round(np.where(rgb>.0031308,1.055*np.maximum(rgb,0)**(1/2.4)-.055,12.92*rgb)*255),0,255).astype(np.uint8);Image.fromarray(im).save(out)
