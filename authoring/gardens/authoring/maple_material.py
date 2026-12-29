"""Original green Acer palmatum leaf atlas: four directed twig forms with paired leaves."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage as nd
import random,math
P=Path(__file__).resolve().parent.parent
# reuse calibrated texture bake routines without overwriting the six V2 layers
ctx={'__file__':str(P/'authoring'/'make_materials.py')};base=(P/'authoring'/'make_materials.py').read_text();exec(compile(base[:base.index('def make_shoots(')],'make_materials.py','exec'),ctx)
bake_leaf,write=ctx['bake_leaf'],ctx['write']
A=np.array(Image.open(P/'authoring'/'maple-botanical-original.png').convert('RGBA'),float);H,W=A.shape[:2];leaf=[]
for n in range(4):
  c=A[(n//2)*H//2:(n//2+1)*H//2,(n%2)*W//2:(n%2+1)*W//2];green=c[:,:,1]-c[:,:,2];mask=(green>15)&(c[:,:,3]>130);l,nc=nd.label(mask);mask=l==(np.argmax(np.bincount(l.ravel())[1:])+1)
  yy,xx=np.where(mask);t=max(0,yy.min()-3);b=min(c.shape[0],yy.max()+4);l=max(0,xx.min()-3);r=min(c.shape[1],xx.max()+4)
  alpha=np.clip((green-9)/16,0,1)*np.clip((c[:,:,3]-90)/110,0,1)*nd.binary_dilation(mask,iterations=2)
  _,idx=nd.distance_transform_edt(~mask,return_indices=True);tag=c[tuple(idx)][:,:,:3]
  leaf.append(Image.fromarray(np.dstack([tag,alpha*255]).astype('uint8')[t:b,l:r]))
S=384;atlas=Image.new('RGBA',(S*2,S*2));Nall=np.empty((S*2,S*2,3),dtype=np.uint8);Nall[:]=[128,128,255]
for n in range(4):
  rng=random.Random(64578+141*n);can=Image.new('RGBA',(S,S));N=np.empty((S,S,3),np.uint8);N[:]=[128,128,255]
  # Acer leaf buds opposite; arching diagonally and occasionally asymmetric instead of comb needles.
  mid=lambda t: np.array([S*(.50+.046*np.sin(t*3.9+n)*t),S*(.973-.904*t)])
  dr=ImageDraw.Draw(can)
  def path(pl,w):dr.line([tuple(p) for p in pl],fill=(101,95,54,255),width=w)
  path([mid(k/24) for k in range(25)],2)
  for j in range(6):
    t=.09+j*.145+rng.uniform(-.025,.018);ps=mid(t)
    for s in (-1,1):
      a=ps; d=np.array([s*rng.uniform(.18,.34),rng.uniform(-.16,-.035)])*S*(.76+.25*math.sin(t*math.pi));p2=a+d*.88;e=a+d
      path([a,(a+p2)/2,p2],1)
      # grouped paired leaflets on short branches. Each visible component is an actual palmate leaf.
      for k in range(3):
        f=.28+k*.28;pp=a+d*f;per=np.array([-d[1],d[0]])/np.linalg.norm(d);lg=rng.uniform(.14,.195)*S
        norm=d/np.linalg.norm(d);orientation=norm*.73+per*(1 if k%2 else -1)*rng.uniform(.61,.92);vv=orientation/np.linalg.norm(orientation)*lg
        tip=pp+vv
        if min(tip)<6 or max(tip)>S-6:continue
        bake_leaf(can,N,leaf[rng.randrange(4)],pp,tip,.92,rng.uniform(.90,1.045),rng.uniform(-.31,.33))
  X=n%2*S;Y=n//2*S;atlas.paste(can,(X,Y));Nall[Y:Y+S,X:X+S]=N
write(187,atlas,.53,Nall)
print('187 prepared')
