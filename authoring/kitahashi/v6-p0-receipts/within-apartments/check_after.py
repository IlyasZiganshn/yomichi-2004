"""Independent exact transformed GLB after audit, QA BVH positive-area pair enumeration in both world placements."""
from pathlib import Path
import sys,json,subprocess,collections,hashlib,math
import numpy as np
from scipy.spatial.transform import Rotation
from modelio import GLB
P=Path(__file__).resolve().parents[1];R=P.parent;D=R/'qa-v6/final-geometry-audit';doc=json.loads((D/'extraction.json').read_text());T=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);a=GLB(P/'pack/architecture/apartments.glb');rec=json.loads((P/'QA/source-repair-receipt.json').read_text());B=[];M=[];F=[];sourcebase=lambda m:{10:1,11:4,12:5,13:6,14:0,15:7}.get(m,m)
for p,q in zip(a.j['meshes'][0]['primitives'],rec['newDrawSourceFaceMapping']):
 x=a.attr(p['attributes']['POSITION'])[a.attr(p['indices']).reshape(-1,3)];B.extend(x);M.extend([p['material']]*len(x));F.extend(q['sourceFaces'])
B=np.asarray(B,'f8');M=np.array(M);F=np.array(F);Dbl=np.array([a.j['materials'][m].get('doubleSided',False) for m in M]);res=[];group_res=[];exe=P/'QA/overlap-detail'
for own in (2817,2823):
 o=doc['owners'][own]['placement'];mat=Rotation.from_rotvec([0,o['yaw'],0]).as_matrix()@np.diag(o['scale']);xyz=B@mat.T+np.array(o['position']);A=np.empty(len(B),T);A['xyz']=xyz;A['material']=M;A['face']=F;A['owner']=own;A['flags']=Dbl.astype('u4')*4
 fn=P/'QA'/f'after-{own}.tri.bin';A.tofile(fn);d=P/'QA'/f'after-{own}.pairs.tsv';g=P/'QA'/f'after-{own}.groups.tsv';log=subprocess.run([str(exe),str(fn),str(g),str(len(A)),str(d)],capture_output=True,text=True,check=True).stderr;groups=collections.defaultdict(lambda:dict(pairs=0,sumExactAreaM2=0.,maxExactAreaM2=0.,maxPlaneSeparationM=0.))
 for line in d.read_text().splitlines():
  v=list(map(float,line.split()));i,k=map(int,v[:2]);p,q=M[i],M[k];x,y=sorted([sourcebase(p),sourcebase(q)]);opp=v[4]<0;bothSingle=not Dbl[i]and not Dbl[k];key=(int(x),int(y));target=key in[(0,7),(0,6),(1,6)];r=groups[(key,opp,bothSingle,target)];r['pairs']+=1;r['sumExactAreaM2']+=v[2];r['maxExactAreaM2']=max(r['maxExactAreaM2'],v[2]);r['maxPlaneSeparationM']=max(r['maxPlaneSeparationM'],max(abs(np.array(v[5:7]))))
  if target and (not opp or not bothSingle):
   res.append(dict(owner=own,afterFaceIds=[i,k],originalFaceIds=[int(F[i]),int(F[k])],materials=[int(p),int(q)],sameFacing=not opp,bothSingleSided=bothSingle,exactAreaM2=v[2],nearAreaM2=v[3],planeSepM=v[5:7]))
 rr=[dict(materials=list(key),oppositeFacing=opp,bothSingleSided=ss,target=target,**v)for(key,opp,ss,target),v in groups.items()];group_res.append(dict(owner=own,groups=rr,qaLog=log));print('OWNER',own,'target conflicts',[(x['materials'],x['pairs'],x['maxExactAreaM2'],x['oppositeFacing'],x['bothSingleSided'])for x in rr if x['target']and(not x['oppositeFacing']or not x['bothSingleSided'])],flush=True)
(P/'QA/after-exact-pair-proof.json').write_text(json.dumps({'inputSHA256':rec['inputSHA256'],'outputSHA256':rec['outputSHA256'],'placementsWorldSHA256':doc['placementsSha256'],'geometricOppositePairBilateralSingleSideIsExclusivePhysicalVisibility':True,'worldResults':group_res,'remainingTargetBandPairsNotYetCulled':res},indent=2));print('remaining',len(res),'max area',max((x['exactAreaM2']for x in res),default=0))
