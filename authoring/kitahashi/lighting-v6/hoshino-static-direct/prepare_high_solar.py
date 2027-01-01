"""Direct-only high resolution physical solar chart jobs, 257² triangular domains, plus independently randomized edge and site holdouts."""
from pathlib import Path
import json,numpy as np,hashlib
P=Path(__file__).resolve().parents[1];R=P.parent;Q=P/'QA';old=json.loads((Q/'solar-chart-source-proof.json').read_text());S=R/'v6-r7-wall-supplement/group-0';T=json.loads((R/'transport-v6/r7-room-audit/independent-physical-report.json').read_text());dt=np.dtype([('id','<i4'),('side','<i4'),('u','<f4'),('v','<f4')]);n=257;y,x=np.where(np.indices((n,n)).sum(0)<=n-1);u=x/(n-1);v=y/(n-1);p=[]
def job(fi,u,v):
 a=np.zeros(len(u),dt);a['id']=fi;a['side']=1;a['u']=u;a['v']=v;return a
for fi in [4408,4409]:p.append(job(fi,u,v))
G=np.concatenate(p);H0=np.fromfile(S/'holdout.jobs',dt);H=[];H.extend(H0.tolist());names=['originalNativeHoldout']*len(H0)
for a in T['points']:
 if 'Hoshino' in a['view'] and a['oldTri']in[13690,13691]:H.append((a['mixedFace'],1,*a['bary']));names.append('actualLivePhotoWitness')
# Independent stratified within the two whole triangle domains, not selected because of desired outcome.
rng=np.random.default_rng(897341)
for fi in [4408,4409]:
 uv=rng.random((1100,2));flip=uv.sum(1)>1;uv[flip]=1-uv[flip];H.extend(job(fi,*uv.T).tolist());names.extend(['independentWholeFace']*len(uv))
# Dense independent boundary holdouts around known original physical sunlight transitions, no reliance on old shader.
oldP=np.fromfile(S/'primary.jobs',dt);oldV=np.fromfile(S/'primary.raw','<f4').reshape(-1,4)[:,3];forows=[]
for fi in [4408,4409]:
 uv=np.column_stack([oldP['u'][oldP['id']==fi],oldP['v'][oldP['id']==fi]]);a=oldV[oldP['id']==fi];z=uv[a>0];dark=uv[a==0]
 # Physical transition cell boundary: actual positive source solar sample adjacent to zero grid neighbor.
 edge=np.array([q for q in z if np.min(np.linalg.norm(dark-q,axis=1))<=2/66]);
 for k in range(350):
  q=edge[rng.integers(len(edge))]+rng.uniform(-1/66,1/66,2)
  if min(q)>=0 and q.sum()<=1:forows.append((fi,1,*q))
H.extend(forows);names.extend(['denseBoundaryHoldout']*len(forows));H=np.array(H,dt);assert np.all(H['u']>=0)and np.all(H['v']>=0)and np.all(H['u']+H['v']<=1.000001);J=np.concatenate([G,H,H]);(Q/'high-static-solar.jobs').write_bytes(J.tobytes());(Q/'high-static-solar-holdout-metadata.json').write_text(json.dumps({'resolution':n,'gridJobs':len(G),'holdoutJobsPerIndependentPhase':len(H),'actualPhotoWitnessCount':names.count('actualLivePhotoWitness'),'nativeSourceInputDigest':old['sourceBakeInputDigest'],'sourceFaces':[13690,13691],'mixedFaces':[4408,4409],'sourceGridPitchM':old['metricChartPitchM']*66/256,'jobSHA256':hashlib.sha256(J.tobytes()).hexdigest(),'phases':[847293,967039,967039+17329],'spp':128,'holdoutCategories':names},indent=2));print(len(G),len(H),len(J))
