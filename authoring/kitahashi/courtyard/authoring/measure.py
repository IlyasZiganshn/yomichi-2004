"""Horizontal slices of shipped triangles (not colliders alone), plus exact collision envelope during walking."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,sys,json
from scipy.ndimage import distance_transform_edt
C=Path(sys.argv[1]); B=Path(sys.argv[2]);w=json.loads((C/'world.json').read_text());tri=np.memmap(B/'mixed.f32',dtype='<f4',mode='r').reshape(-1,12)[:,:9].reshape(-1,3,3);data=json.load(open(B/'capture-input.json'));scale=80;X,Z=9.,4.;W,H=15.,21.;Wpx,Hpx=int(W*scale),int(H*scale)
def px(x,z):return ((x-X)*scale,(z-Z)*scale)
def pos(x,z):return (x/scale+X,z/scale+Z)
im=Image.new('L',(Wpx,Hpx),0);dr=ImageDraw.Draw(im);debug=Image.new('RGB',(Wpx,Hpx),(218,216,202));label=ImageDraw.Draw(debug)
for x in np.arange(X,X+W,1):
 a,b=px(x,Z);label.line((a,0,a,Hpx),fill='#c2c0b0');label.text((a+1,1),str(x),fill='#291622')
for z in np.arange(Z,Z+H,1):
 a,b=px(X,z);label.line((0,b,Wpx,b),fill='#c2c0b0');label.text((0,b+1),str(z),fill='#291622')
total=0
for mid,count in data['byModel'].items():
 t=tri[total:total+count];total+=count
 if mid.startswith('nature-'):continue
 a=t.min(1);b=t.max(1);t=t[(a[:,0]<=X+W)&(b[:,0]>=X)&(a[:,2]<=Z+H)&(b[:,2]>=Z)&(b[:,1]>.21)&(a[:,1]<1.85)]
 for yy in [.24,.45,.80,1.15,1.5,1.77]:
  tt=t[(t[:,:,1].min(1)<yy)&(t[:,:,1].max(1)>yy)]
  for g in tt:
   pts=[]
   for o,k in [(0,1),(1,2),(2,0)]:
    a,b=g[o],g[k]
    if(a[1]-yy)*(b[1]-yy)<=0 and abs(b[1]-a[1])>.000001:
     s=a+(b-a)*(yy-a[1])/(b[1]-a[1]);pts.append(px(s[0],s[2]))
   if len(pts)==2:
    dr.line(pts,fill=255,width=1);label.line(pts,fill={'legacy':'#715f5c','district-road':'#42535b'}.get(mid,'#8a7064'),width=1)
for p in w['solids']:
 x,z,s,t,hi,lo=p[:6]
 if hi<=.24 or lo>=1.6:continue
 r=(*px(x-s/2,z-t/2),*px(x+s/2,z+t/2));dr.rectangle(r,fill=255);label.rectangle(r,outline='#443234')
 if s*t>5:label.text(px(x-s/2+.08,z),p[6][-29:],fill='#443234')
im.save('collision-mask.png');dist=distance_transform_edt(1-np.asarray(im)/255)/scale;np.save('clearance.npy',dist);debug.resize((720,1008)).save('sections.jpg')
