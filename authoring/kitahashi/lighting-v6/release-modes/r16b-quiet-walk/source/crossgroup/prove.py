import sys,json,math
from pathlib import Path
import numpy as np
sys.path.insert(0,'legacy-r16/deps');sys.path.insert(0,'r16-kyoto')
from shapely.geometry import Polygon,LineString,Point
from build import *
from build_horizon import rect
near=json.load(open('r16-kyoto/out/near-receipt.json'));hor=json.load(open('r16-kyoto/out/horizon-receipt.json'))
def find(name):
 for x in near+hor:
  for j,h in enumerate(x['houses']):
   if h['name']==name:return x,j,h
 raise KeyError(name)
def generate(name):
 x,j,h=find(name);w=Writer();far=x['modelId'].startswith('horizon')
 if far:seed=int(name.split('__')[-1])+j*71
 else:
  q=next(l for l in LAY if l[-1]==name);seed=q[1]*1000+q[2]
 house(w,name,h['width'],h['depth'],h['height'],h['elevation'],h['centerLocal'],h['yaw'],h['brief'],seed,far=far)
 T=np.array(w.owners[name],dtype='f4').astype(float)
 # Prove regenerated source triangle positions physically present in exact emitted group.
 _,d,a=read(Path('r16-kyoto/out')/x['file']);alltris=collections.Counter()
 for p in d['meshes'][0]['primitives']:
  ix=a(p['indices']).reshape(-1,3);ps=a(p['attributes']['POSITION'])[ix]
  alltris.update(q.tobytes() for q in ps)
 for t in T:
  k=t.astype('f4').tobytes();assert alltris[k]>0,(name,t);alltris[k]-=1
 T+=np.asarray(x['placement']['position'])
 return x,h,T
NA=sys.argv[1] if len(sys.argv)>1 else 'Southern timber duplex';NB=sys.argv[2] if len(sys.argv)>2 else 'kyoh_data_data79__108';a,ah,A=generate(NA);b,bh,B=generate(NB)
def footprint(x,h):
 c=np.array(h['centerLocal'])+np.array(x['placement']['position'])[[0,2]];return Polygon(rect(c,np.array([h['width'],h['depth']]),h['yaw']))
I=footprint(a,ah).intersection(footprint(b,bh));print('intersect projected area',I.area)
def union_coords(g):
 if g.is_empty:return []
 if hasattr(g,'geoms'):return [q for h in g.geoms for q in union_coords(h)]
 if g.geom_type=='Polygon':return list(g.exterior.coords)
 return list(g.coords)
def height_range(T):
 out=[];count=0;low=np.asarray(I.bounds[:2]);high=np.asarray(I.bounds[2:])
 for q in T:
  p=q[:,[0,2]];lo=p.min(0);hi=p.max(0)
  if np.any(lo>high)or np.any(hi<low):continue
  poly=Polygon(p);n=np.cross(q[1]-q[0],q[2]-q[0])
  if poly.area<1e-9:
   vals=[]
   for j in range(3):
    k=(j+1)%3;v=p[k]-p[j];l2=float(v@v)
    if l2<1e-12:
     if I.distance(Point(p[j]))<1e-9:vals.extend([q[j,1],q[k,1]])
     continue
    g=LineString([p[j],p[k]]).intersection(I)
    for x in union_coords(g):
     s=float((np.asarray(x)-p[j])@v/l2);vals.append(float(q[j,1]+s*(q[k,1]-q[j,1])))
   if not vals:continue
  else:
   g=poly.intersection(I)
   if g.is_empty:continue
   coords=np.asarray(union_coords(g))
   if abs(n[1])<1e-10:vals=q[:,1]
   else:vals=q[0,1]-((coords[:,0]-q[0,0])*n[0]+(coords[:,1]-q[0,2])*n[2])/n[1]
  out.extend(list(vals));count+=1
 return min(out),max(out),count
ra=height_range(A);rb=height_range(B);r={'near':NA,'horizon':NB,'roofProjectionIntersectionM2':I.area,'nearTriangleYRangeOnCommonProjection':list(ra[:2]),'farTriangleYRangeOnCommonProjection':list(rb[:2]),'nearTrianglesInProjection':ra[2],'farTrianglesInProjection':rb[2],'verticalClearanceM':max(rb[0]-ra[1],ra[0]-rb[1]),'regeneratedPositionTrianglesVerifiedAgainstBothExactGLBs':True,'noIntersection':bool(rb[0]>ra[1] or ra[0]>rb[1])}
print(r)
Path('r16-crossfix/out/'+(sys.argv[3] if len(sys.argv)>3 else 'southeast-clearance-proof.json')).write_text(json.dumps(r,indent=2,default=lambda x:x.item()))
