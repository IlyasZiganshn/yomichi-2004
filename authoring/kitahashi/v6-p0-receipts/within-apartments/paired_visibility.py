"""Both exact source sides are retained. Prove actual front-halfspace exclusivity on all ordinary eye samples.
No cull outside paired source patches, and no assumption of occlusion; both-sided possible risk bounded separately."""
from pathlib import Path
import json,math,numpy as np,collections
P=Path(__file__).resolve().parents[1];R=P.parent;D=R/'qa-v6/final-geometry-audit';T=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);e=np.fromfile(D/'walk-eyes.bin','<f4').reshape(-1,3).astype('f8');fo=1080/(2*math.tan(math.radians(48)/2));base=lambda m:{10:1,11:4,12:5,13:6,14:0,15:7}.get(m,m);out=[];risk=[]
for own in [2817,2823]:
 a=np.fromfile(P/'QA'/f'after-{own}.tri.bin',T);pos=a['xyz'].astype('f8');normal=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]);normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-30);pd=(normal*pos[:,0]).sum(1);same=collections.Counter();area=collections.defaultdict(float);both=0;maxarea=0.;examples=[]
 for l in (P/'QA'/f'after-{own}.pairs.tsv').read_text().splitlines():
  z=list(map(float,l.split()));i,j=map(int,z[:2]);m=tuple(sorted([base(int(a[i]['material'])),base(int(a[j]['material']))]));
  if m not in [(0,7),(0,6),(1,6)]or(z[4]>=0)or(a[i]['flags']&4)or(a[j]['flags']&4):continue
  same[m]+=1;area[m]+=z[2];
  # Actual eye front half-space of original physical planes, with conservative 1um outward tolerance for numerical interpolation.
  f=(e@normal[i]-pd[i]>-1e-6)&(e@normal[j]-pd[j]>-1e-6)
  if not f.any():continue
  n=normal[i];ax,nn=map(int,z[7:9]);u,v=(ax+1)%3,(ax+2)%3;P2=np.array(z[9:]).reshape(nn,2);xyz=np.empty((nn,3));xyz[:,u],xyz[:,v]=P2[:,0],P2[:,1];xyz[:,ax]=(pd[i]-xyz[:,u]*n[u]-xyz[:,v]*n[v])/n[ax];c=xyz.mean(0);r=np.linalg.norm(xyz-c,axis=1).max();dmin=max(.001,float(np.linalg.norm(e[f]-c,axis=1).min())-r);ub=z[2]*fo*fo/dmin**2;both+=1;maxarea=max(maxarea,ub);risk.append(dict(owner=own,sourceFaces=[int(a[i]['face']),int(a[j]['face'])],newFaceIds=[i,j],materials=list(m),bothFacingEyeSamples=int(f.sum()),minEyeDistanceBoundM=dmin,pixelAreaBound1080FOV48=ub,exactAreaM2=z[2],normalDot=float(normal[i]@normal[j])))
 out.append(dict(owner=own,pairedGroups=[{'materials':list(k),'pairs':v,'sumExactAreaM2':area[k]}for k,v in same.items()],bothPotentiallyFacingPairs=both,maximumPossibleBothFacingPixelArea1080FOV48=maxarea,actualReachableEyeSamples=len(e)))
 print(own,dict(same),'front overlap potential',both,'maxpx',maxarea,flush=True)
(P/'QA/paired-front-proof.json').write_text(json.dumps({'results':out,'possibleGrazingBothFacing':risk,'scope':'actual original and split source face windings in both real world placements; all actual ordinary reachable .5m standing and crouch eyes, 1um plane tolerance, no occlusion assumed for conservative actual front halfspace exclusivity'},indent=2));print('max',max((q['pixelAreaBound1080FOV48']for q in risk),default=0))
