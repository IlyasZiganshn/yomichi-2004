"""Height-aware reachability and exact runtime support wire. No collision-only
rectangular domain is used: graph uses visible physical source flood only."""
from pathlib import Path
from collections import deque
import json,numpy as np,struct,hashlib,math
from scipy.spatial import cKDTree
P=np.load('perimeter-r22/navigation-source.npz');lo=P['lo'];pitch=float(P['pitch']);h=P['height'];free=P['free'];old=P['old'];pre=P['reachable'];H,W=h.shape
step=.16
allowed=free&~old
seeds=[[-41,26],[-24,55.5],[-18.8,28.85],[0,28.85],[10.5,28.9],[1.0,48.7]]
def cell(p):
 x,z=np.floor((np.array(p)-lo)/pitch).astype(int);return int(z),int(x)
def center(i,j):return [float(lo[0]+(j+.5)*pitch),float(lo[1]+(i+.5)*pitch)]
a=cell(seeds[0]);assert allowed[a];reach=np.zeros((H,W),bool);reach[a]=True;q=deque([a]);maxstep=0
while q:
 i,j=q.popleft()
 for k,l in [(i-1,j),(i+1,j),(i,j-1),(i,j+1)]:
  if not(0<=k<H and 0<=l<W)or reach[k,l]or not allowed[k,l]:continue
  d=abs(float(h[i,j]-h[k,l]))
  if d>step:continue
  maxstep=max(maxstep,d);reach[k,l]=True;q.append((k,l))
assert all(reach[cell(s)]for s in seeds);assert not (reach&~P['interior']&~old).any()
# Actual two old edges that previously stopped forward motion. A reachable
# interface must have a legal physical step and source collision clearance.
w=[]
for x,z,name in [(.75,25.75,'central former invisible z=25.75'),(10.55,25.75,'market former invisible z=25.75'),(-16,18.2,'west old core interface')]:
 c=cell([x,z]);near=[]
 for i in range(max(0,c[0]-5),min(H,c[0]+6)):
  for j in range(max(0,c[1]-5),min(W,c[1]+6)):
   if not reach[i,j]:continue
   for k,l in [(i-1,j),(i+1,j),(i,j-1),(i,j+1)]:
    if 0<=k<H and 0<=l<W and old[k,l] and free[k,l] and abs(float(h[i,j]-h[k,l]))<=step:
     near.append((math.dist(center(i,j),[x,z]),center(i,j),center(k,l),float(h[i,j]),float(h[k,l])))
 assert near,name
 e=min(near);w.append({'name':name,'newReachableApproach':e[1],'oldReachableApproach':e[2],'newGroundY':e[3],'oldSourceGroundY':e[4],'distanceToExpectedStopM':e[0],'interfaceStepM':abs(e[3]-e[4])})
# Physically modeled new top ribbon proximity for audio/diagnostics, plus old
# active paved lane traces; old road surface map supplements grass/soil.
J=json.load(open('south-r20/junction8-grade-receipt.json'));p=np.concatenate([np.array(q['surfaceGrid']).reshape(-1,3)[:,[0,2]] for q in J.values()])
tree=cKDTree(p);cx=lo[0]+(np.arange(W)+.5)*pitch;cz=lo[1]+(np.arange(H)+.5)*pitch;xx,zz=np.meshgrid(cx,cz)
road=tree.query(np.stack([xx,zz],-1),k=1)[0]<=.12
for r in json.load(open('r20-visual/edge-layout.json'))['roads']:
 if r['name'] in ('Rear merchant residential lane',):continue
 pts=r['points']
 if r['name']=='Machiya west byway':pts=[[-17,18],[-24.8,18],[-26,18.2]]
 for a,b in zip(pts,pts[1:]):
  a,b=np.array(a),np.array(b);d=b-a;t=np.clip(((xx-a[0])*d[0]+(zz-a[1])*d[1])/(d@d),0,1);road|=(xx-a[0]-t*d[0])**2+(zz-a[1]-t*d[1])**2<(r['width']/2)**2
flags=(reach.astype(np.uint8)|P['ground'].astype(np.uint8)*2|free.astype(np.uint8)*4|old.astype(np.uint8)*8|road.astype(np.uint8)*16)
heights=np.full(h.shape,-32768,dtype='<i2');valid=np.isfinite(h);heights[valid]=np.clip(np.rint(h[valid]*1000),-32767,32767).astype('<i2')
data=struct.pack('<4sIIfff',b'YWN1',W,H,pitch,float(lo[0]),float(lo[1]))+heights.tobytes()+flags.tobytes()
out=Path('perimeter-r22/walk-support-r22.bin');out.write_bytes(data)
receipt={'wireSHA256':hashlib.sha256(data).hexdigest(),'wireBytes':len(data),'grid':{'width':W,'height':H,'pitch':pitch,'originXZ':lo.tolist(),'heightEncoding':'signed int16 mm','flagBits':{'1':'physically reachable new area','2':'source ground valid','4':'body-radius source clearance','8':'legacy allowed interface','16':'new ribbon / old road path for audio (old material approximation)'}},'physicsRadiusM':.21,'maxStepM':step,'maxAcceptedGraphStepM':maxstep,'heightGraphCells':int(reach.sum()),'unconstrainedPhysicalCells':int(pre.sum()),'heightRejectedCells':int((pre&~reach).sum()),'exteriorLeakCells':int((reach&~P['interior']&~old).sum()),'allSourceSeedsConnected':True,'seedPoints':seeds,'interfaces':w,'scope':'offline body-clear projected physical source grid and height-aware adjacency; legitimate fences/ground define reachable component. Actual normal keyboard and visible scene required.'}
Path('perimeter-r22/height-graph-receipt.json').write_text(json.dumps(receipt,indent=2));np.savez_compressed('perimeter-r22/height-graph.npz',reach=reach,road=road)
print(receipt)
