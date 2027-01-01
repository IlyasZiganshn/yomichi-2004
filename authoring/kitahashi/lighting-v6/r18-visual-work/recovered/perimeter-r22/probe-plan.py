"""Source-grounded additional actual probe sites for newly admitted district.
No stale R21 data applied to new area."""
import json,math,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
P=np.load('perimeter-r22/navigation-source.npz');Q=np.load('perimeter-r22/height-graph.npz');lo=P['lo'];pitch=float(P['pitch']);h=P['height'];reach=Q['reach'];cl=P['clearance'];old=json.load(open('r21-curb/imports/irradiance.json'))['positions'];assert len(old)==160
ij=np.argwhere(reach);coords=np.column_stack([lo[0]+(ij[:,1]+.5)*pitch,lo[1]+(ij[:,0]+.5)*pitch]);eligible=cl[ij[:,0],ij[:,1]]>.38
# Use actual body-clear ground candidates, preserve ordered old records.
target=coords[eligible];ti=ij[eligible];d,_=cKDTree(np.array(old)[:,[0,2]]).query(coords);out=[];used=set()
for n in range(72):
 i=int(np.argmax(d[eligible]));gap=float(d[eligible][i])
 if gap<=4.2:break
 # Nearest source-clear candidate to the most poorly represented reachable
 # physical location; evaluate actual current solver visibility separately.
 k=i;q=target[k];k0=tuple(ti[k]);assert k0 not in used,(k0,gap);used.add(k0)
 y=float(h[k0])+1.48;out.append([round(float(q[0]),3),round(y,3),round(float(q[1]),3)])
 d=np.minimum(d,np.linalg.norm(coords-q,axis=1))
# Additional actual outdoor elevated positions near west/south lanes: preserve
# layer separation for roofs and facade reflections; physical scout validates.
upper=[]
for q in [[-41.15,30],[-39,42],[-33,56.2],[-20,45],[-17,30],[-6,44.6],[1.1,48.5],[6.9,32.5],[-30,19.6]]:
 i=int(np.linalg.norm(target-np.array(q),axis=1).argmin());z,x=ti[i];p=target[i];upper.append([round(float(p[0]),3),round(float(h[z,x])+4.14,3),round(float(p[1]),3)])
pts=old+out+upper;assert len(pts)<=252
j={'positions':pts,'source':'160 ordered R21 actual prior sites plus source-ground/farthest coverage sites in physically reachable R22 south; shared day/eve/night must pass physical visibility scout. No old radiance assigned.','oldCount':len(old),'additionalStreetCount':len(out),'additionalUpperCount':len(upper),'reachAreaM2':len(coords)*pitch*pitch,'maxNearestXZGapM':float(d.max()),'p95NearestXZGapM':float(np.percentile(d,95)),'meanNearestXZGapM':float(d.mean()),'sourceGraphSHA256':__import__('hashlib').sha256(Path('perimeter-r22/height-graph-receipt.json').read_bytes()).hexdigest()}
Path('perimeter-r22/probe-plan.json').write_text(json.dumps(j,indent=2));print({k:v for k,v in j.items()if k!='positions'},'total',len(pts))
