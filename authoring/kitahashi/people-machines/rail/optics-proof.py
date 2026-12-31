"""Line-of-sight test through the source visors/indicator aperture from the ordinary road. Tests real source triangles, not display placeholders."""
from author_rail import *
fixed=[];targets={};names=[]
for nm,i in nds.items():
 if not nm.startswith('RLW_'):continue
 tri=np.concatenate([P[J]for P,N,U,J,mid in vals(i)]).reshape(-1,3,3)
 if nm.startswith(('RLW_LampLens','RLW_IndicatorArrow')):targets[nm]=tri+(np.array([0,0,.003])if 'Arrow'in nm else 0)
 else:fixed.append(tri);names.extend([nm]*len(tri))
F=np.concatenate(fixed);names=np.array(names);O,F1,F2=F[:,0],F[:,1]-F[:,0],F[:,2]-F[:,0]
def blocked(a,b):
 r=b-a;p=np.cross(r,F2);d=np.einsum('ij,ij->i',F1,p);can=abs(d)>1e-8;d=np.where(can,d,1.);t=a-O;u=np.einsum('ij,ij->i',t,p)/d;q=np.cross(t,F1);v=(q@r)/d;x=np.einsum('ij,ij->i',F2,q)/d;i=np.flatnonzero(can&(u>=0)&(v>=0)&(u+v<=1)&(x>1e-7)&(x<.999975));return names[i].tolist()
res={}
for base,heading in [((-4.06,-27.31),1),((4.16,-32.5),-1)]:
 key=str(base);res[key]={}
 for dist in [1.,2.5,5.,8.,12.,20.]:
  sx=-base[0]*heading;angle=.38;c=math.cos(angle);t=math.sin(angle);viewer=np.array([c*sx-t*dist,1.605,t*sx+c*dist]);record={}
  for nm,arr in targets.items():
   # Choose the actual forward skin of the signal at several points, not hollow ring/side edges.
   cents=arr.mean(1);maxz=cents[:,2].max();pts=cents[cents[:,2]>(maxz-(.003 if 'Arrow'not in nm else .0001))];pts=pts[np.linspace(0,len(pts)-1,min(9,len(pts)),dtype=int)];obs=[blocked(viewer,p)for p in pts];record[nm]=[sum(not a for a in obs),len(pts),dict(collections.Counter(t for group in obs for t in group))]
  res[key][str(dist)]=record
print(json.dumps(res,indent=2))
