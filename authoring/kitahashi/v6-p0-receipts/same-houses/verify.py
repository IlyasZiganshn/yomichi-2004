"""Actual five world placements, exact QA pair BVH and all 14 original direct witnesses, source-specific repair scope."""
from pathlib import Path
import json,struct,math,subprocess,collections
import numpy as np
from scipy.spatial.transform import Rotation
from modelio import GLB
P=Path(__file__).resolve().parents[1];Q=P/'QA';R=json.loads((Q/'source-repair-receipt.json').read_text());C=json.loads((Q/'source-cases.json').read_text());K=json.loads((P/'policy.json').read_text());T=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);E=np.fromfile(Q/'walk-eyes.bin','<f4').reshape(-1,3).astype('f8');FO=1080/(2*math.tan(math.radians(48)/2));exe=Q/'overlap-detail';subprocess.run(['g++','-O3','-std=c++17',str(P/'authoring/overlap_detail.cpp'),'-o',str(exe)],check=True);results=[];witness=[];allres=[]
def bary(p,t):
 a=t[1]-t[0];b=t[2]-t[0];c=p-t[0];aa=a@a;ab=a@b;bb=b@b;ac=a@c;bc=b@c;d=aa*bb-ab*ab
 if d<1e-24:return None
 u=(bb*ac-ab*bc)/d;v=(aa*bc-ab*ac)/d;return np.array([1-u-v,u,v])
for model in R:
 name=model['model'].replace('arch-','');a=GLB(P/'pack/architecture'/(name+'.glb'));xyz=[];uv=[];mat=[];faces=[]
 for q,m in zip(a.j['meshes'][0]['primitives'],model['newDrawSourceFaceMapping']):
  v=a.attr(q['attributes']['POSITION']);u=a.attr(q['attributes']['TEXCOORD_0']);i=a.attr(q['indices']).reshape(-1,3);xyz.extend(v[i]);uv.extend(u[i]);mat.extend([q['material']]*len(i));faces.extend(m['sourceFaces'])
 xyz=np.asarray(xyz,'f8');uv=np.asarray(uv,'f8');mat=np.asarray(mat);faces=np.asarray(faces);policy=K[name]['pairs'];lookup={tuple(sorted((i,k))):q for q in policy for i in q['a']for k in q['b']};dbl=np.array([a.j['materials'][k].get('doubleSided',False)for k in mat]);
 for o in [x for x in C['owners']if x['model']==model['model']]:
  own=o['ownerIndex'];p=o['placement'];M=Rotation.from_rotvec([0,p['yaw'],0]).as_matrix()@np.diag(p['scale']);A=np.empty(len(xyz),T);A['xyz']=xyz@M.T+np.array(p['position']);A['owner']=own;A['material']=mat;A['face']=faces;A['flags']=dbl.astype('u4')*4;pos=A['xyz'].astype('f8');norm=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-30);plane=(norm*pos[:,0]).sum(1)
  file=Q/f'after-{own}.tri.bin';A.tofile(file);g=Q/f'after-{own}.groups.tsv';d=Q/f'after-{own}.pairs.tsv';log=subprocess.run([str(exe),str(file),str(g),str(len(A)),str(d)],capture_output=True,text=True,check=True).stderr;count=0;res=[];frontRisk=[]
  for line in d.read_text().splitlines():
   v=list(map(float,line.split()));i,j=map(int,v[:2]);key=tuple(sorted((int(faces[i]),int(faces[j]))));q=lookup.get(key)
   if q is None:continue
   opp=v[4]<0;bothSingle=not dbl[i]and not dbl[j];ax,nn=map(int,v[7:9]);p2=np.array(v[9:]).reshape(nn,2);u,w=(ax+1)%3,(ax+2)%3;n=norm[i];p3=np.empty((nn,3));p3[:,u]=p2[:,0];p3[:,w]=p2[:,1];p3[:,ax]=(plane[i]-p3[:,u]*n[u]-p3[:,w]*n[w])/n[ax];center=p3.mean(0);rad=np.linalg.norm(p3-center,axis=1).max();dmin=max(.001,float(np.linalg.norm(E-center,axis=1).min())-rad);bound=v[2]*FO*FO/dmin**2
   record=dict(model=name,instance=o['instance'],originalSourceFaces=list(key),newFaceIds=[i,j],originalSourcePolicy=q['kind'],actualWorldSameFacing=not opp,bothSingleSided=bothSingle,exactWorldOverlapAreaM2=v[2],conservativePixelAreaBound1080FOV48=bound,minReachableEyeDistanceM=dmin)
   if q['kind']=='opp' and opp and bothSingle:
    count+=1;f=(E@norm[i]-plane[i]>-1e-6)&(E@norm[j]-plane[j]>-1e-6)
    if f.any():frontRisk.append({**record,'possibleBothFrontFacingEyeCount':int(f.sum())})
   else:res.append(record)
  direct=[r for r in C['actualDirectCases']if r['ownerA']['instance']==o['instance']]
  for r in direct:
   source=[r['sourceFaceA'],r['sourceFaceB']];point=np.array(r['pointXYZ']);eye=np.array(r['actualEyeXYZ']);rule=lookup[tuple(sorted(source))];hit=[]
   for i in np.flatnonzero(np.isin(faces,source)):
    t=pos[i];dist=float(norm[i]@(point-t[0]));proj=point-dist*norm[i];w=bary(proj,t)
    if w is None or abs(dist)>6e-5 or w.min()<-2e-5:continue
    single=not dbl[i];visible=not single or norm[i]@(eye-proj)>1e-9
    if visible:hit.append({'newFace':int(i),'originalFace':int(faces[i]),'material':int(mat[i]),'singleSided':single,'actualUVAtWitness':(w@uv[i]).tolist()})
   hitids=sorted(set(h['originalFace']for h in hit));expected=next(k for k in source if k in rule['a'])if rule['kind']=='same' else None;ok=len(hitids)==1 and (expected is None or hitids[0]==expected)
   witness.append(dict(model=name,instance=o['instance'],sourceFaces=source,originalAngularSr=r['angularAreaSr'],originalMedianColorDelta=r['baseColorDeltaMedian'],originalNormalDeltaDeg=r['normalAngleMedianDeg'],actualEyeXYZ=r['actualEyeXYZ'],pointXYZ=r['pointXYZ'],survivingVisibleSourceFaceIds=hitids,expectedFinishFaceId=expected,passed=ok,visibleFragments=hit));assert ok,(name,o['instance'],source,hitids,expected)
  results.append(dict(model=name,instance=o['instance'],owner=own,actualPairedOppositeFragmentChecks=count,possibleBothFrontFacingChecks=len(frontRisk),originalDirectWitnesses=len(direct),remainingSourceTargetPairCount=len(res),maxResidualPixelAreaBound=max((r['conservativePixelAreaBound1080FOV48']for r in res),default=0),actualScenePlacement=p,qaBVHLog=log));allres+=res;assert not frontRisk,(name,frontRisk);print(name,o['instance'],'direct',len(direct),'paired',count,'residual',len(res),'maxpx',results[-1]['maxResidualPixelAreaBound'],flush=True)
assert len(witness)==14;d={'inputScene':{k:C[k]for k in ['sceneSha256','worldSha256','placementsSha256','eyeSHA256']},'actualWorldPlacements':results,'actualOriginalDirectWitnesses':witness,'all14OriginalDirectWitnessesNowOnlyIntendedOneVisibleAtlasSurface':all(r['passed']for r in witness),'allActualPairedPhysicalSidesNoBothFrontFacingOnReachableEyes':True,'reachableEyeCount':len(E),'remainingResiduals':allres,'maxResidualPixelAreaBound1080FOV48':max((r['conservativePixelAreaBound1080FOV48']for r in allres),default=0)};(Q/'exact-after-proof.json').write_text(json.dumps(d,indent=2));print('FINAL',len(witness),sum(r['actualPairedOppositeFragmentChecks']for r in results),len(allres),d['maxResidualPixelAreaBound1080FOV48'])
