"""Develop a linear RGB PFM to standard sRGB for inspection, retaining original HDR."""
import argparse, numpy as np, math
from PIL import Image
a=argparse.ArgumentParser();a.add_argument('infile');a.add_argument('out');a.add_argument('--ev',type=float,default=0);a.add_argument('--curve',choices=['aces','neutral','daylight'],default='aces');o=a.parse_args()
with open(o.infile,'rb')as f:
 assert f.readline().strip()==b'PF';w,h=map(int,f.readline().split());assert f.readline().strip()==b'-1.0';c=np.frombuffer(f.read(),'<f4').reshape(h,w,3)[::-1].copy()*2**o.ev
assert np.isfinite(c).all()
def aces(c):return np.clip((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0,1)
if o.curve=='aces':c=aces(c)
elif o.curve=='daylight':
 c*=.24694190344;y=c@np.array([.2126,.7152,.0722],np.float32);k=.48;s=np.maximum(y-k,0);Y=np.where(y<=k,y,k+s/(1+s/(1-k)));c*= (Y/np.maximum(y,1e-8))[...,None];mx=c.max(axis=2);t=np.where(mx>1,np.clip((1-Y)/np.maximum(1e-5,mx-Y),0,1),1);c=Y[...,None]+(c-Y[...,None])*t[...,None]
else:c=c/(1+c)
u=np.where(c<=.0031308,12.92*c,1.055*np.maximum(c,0)**(1/2.4)-.055);Image.fromarray(np.rint(np.clip(u,0,1)*255).astype('uint8')).save(o.out)
