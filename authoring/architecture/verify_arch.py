from pathlib import Path
from collections import Counter,deque
from math import floor,ceil
import hashlib,json,struct,numpy as np
r=Path(__file__).resolve().parent;s=json.loads((r/'street.json').read_text());base=json.load(__import__('gzip').open(r.parents[1]/'sources/r21-scene.json.gz','rt'));solids=[c for c in base['cut'] if c[6] not in s['removeObjects']]+s['cut']
# Conservative seat-height capsule expanded over static solids and seven rooted trees from the host.
rad=.215;step=.125
def valid(x,z):
 return all(not (abs(x-X)<w/2+rad and abs(z-Z)<d/2+rad and h>.22 and y<1.72) for X,Z,w,d,h,y,n in solids)
seed=(-2,113);q=deque([seed]);reached={seed};bounds=(-88,88,-200,119)
while q:
 ix,iz=q.popleft()
 for dx,dz in [(1,0),(-1,0),(0,-1),(0,1)]:
  a,b=ix+dx,iz+dz
  if (a,b) in reached or not(bounds[0]<=a<=bounds[1]and bounds[2]<=b<=bounds[3]):continue
  if valid(a*step,b*step):q.append((a,b));reached.add((a,b))
inter={}
for label,pos in [('E1 photo public area',(4.64,8.50)),('W2 ramen public area',(-4.32,-.35)),('E3 laundromat public area',(4.33,-6.86))]:
 n=(round(pos[0]/step),round(pos[1]/step));inter[label]={'point_xz':pos,'reachable':n in reached}
act={}
for a in s['acts']:
 x,_,z=a['pos'];near=[(np.hypot(ix*step-x,iz*step-z),ix*step,iz*step) for ix,iz in reached if (ix*step-x)*a['front'][0]+(iz*step-z)*a['front'][2]>=0]
 d=min(near);act[a['label']]={'range':a['range'],'nearestAccessibleMetres':round(float(d[0]),3),'accessible':bool(d[0]<=a['range'])}
stats=Counter();maxError=0;minDot=1;aream=0
for i,(p,n,c,l,t,m) in enumerate(s['geo']):
 p=np.array(p);n=np.array(n);d=np.cross(p[1]-p[0],p[2]-p[0]);A=np.linalg.norm(d)
 if A<1.e-8:stats['degenerate']+=1;continue
 ndot=np.dot(d/A,n);minDot=min(minDot,ndot);maxError=max(maxError,abs(np.linalg.norm(n)-1))
 if ndot<.98:stats['windingMismatch']+=1
 aream+=A/2;stats['quad'if np.any(p[2]!=p[3])else'triangle']+=1
doc={'sourceSHA':hashlib.sha256((r/'street.json').read_bytes()).hexdigest(),'simulatedWalkingNotLive':True,'3dGeometry':dict(stats),'minimumWindingDot':round(float(minDot),6),'maxUnitNormalError':round(float(maxError),6),'shopAccessFromStart':inter,'allActionReach':act,'cameraHeightM':1.6,'radiusM':rad,'gridMetres':step,'notProven':'This is an offline collision-space gate. Real rendered walk and actual interaction dispatch must be tested separately.'}
print(json.dumps(doc,indent=2,ensure_ascii=False));(r/'qa'/'geometry-reach.json').write_text(json.dumps(doc,indent=2,ensure_ascii=False))
