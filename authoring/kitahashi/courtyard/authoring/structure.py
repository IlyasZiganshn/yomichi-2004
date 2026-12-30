"""Physical cross-sections of the six trellis posts, exported LOD against licensed original. This catches holes introduced by naive GLB-vertex decimation."""
from glbutil import *
from scipy import ndimage
from pathlib import Path
import json
def section(j,b,ms,y,xb,zb,rad=.151):
 r=Image.new('L',(221,221));dr=ImageDraw.Draw(r)
 for m in ms:
  for pr in m['primitives']:
   p=av(j,b,pr['attributes']['POSITION']);t=av(j,b,pr['indices']).reshape(-1,3);v=p[t];v=v[(v[:,:,1].min(1)<y)&(v[:,:,1].max(1)>y)&(np.abs(v[:,:,0].mean(1)-xb)<.21)&(np.abs(v[:,:,2].mean(1)-zb)<.21)]
   for tr in v:
    cut=[]
    for a,bb in zip(tr,np.roll(tr,1,axis=0)):
     if (a[1]<y)!=(bb[1]<y):
      q=a+(bb-a)*(y-a[1])/(bb[1]-a[1]);cut.append(tuple((np.clip((q[[0,2]]-[xb,zb])/(rad*2)+.5,0,1)*219).tolist()))
    if len(cut)==2:dr.line(cut,fill=255,width=1)
 return np.asarray(r)>0
if __name__=='__main__':
 p=Path(__file__).resolve().parent;j,b=readglb(p/'source/park.glb');n,bb=readglb(p/'out/assets/courtyard/pergola.glb');r=[]
 for u in [-2.4,0.,2.4]:
  for v in [-1.35,1.35]:
   for y in [.35,1.17,1.94]:
    a=section(j,b,[m for m in j['meshes']if m['name']=='TRL_Posts'],y,u,v);z=section(n,bb,n['meshes'],y,u,v);d=ndimage.distance_transform_edt(~z);rec=(d[a]<2.1).mean();r.append([u,v,y,round(float(rec),6)])
 assert min(i[-1]for i in r)>.985,r;(p/'out/QA/structural-sections.json').write_text(json.dumps({'method':'18 sampled axial silhouettes, exact source vs shipped treasury; 2.1 px/approximately 2.9mm tolerance','retained':r},indent=2));print('all',len(r),'min',min(i[-1]for i in r))
