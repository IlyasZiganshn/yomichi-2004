from pathlib import Path
import json,hashlib,sys,numpy as np,math
D=Path(__file__).resolve().parent;R=D.parents[2];Q=R/'qa-v6/merged-provisional-audit';sys.path.insert(0,str(R/'architecture-v6/authoring'));from modelio import GLB,Rotation
ex=json.loads((Q/'extraction.json').read_text());mids=['aki-hoshino','aki-tada','aki-weaver'];witnesses=[]
for x in json.loads((Q/'same-recent-models/substantial-direct.json').read_text())['allSubstantial']:
 mid=x['ownerA'].get('model')
 if mid in mids:witnesses.append(dict(model=mid,labels=[x['material']['label']],owner=x['ownerA'],eye=x['actualEyeXYZ'],target=x['pointXYZ'],sourceFaces=[x['sourceFaceA'],x['sourceFaceB']]))
for x in json.loads((Q/'visibility-detailed.json').read_text())['groups']:
 if x['classification']=='EXPOSED' and x['sourceA'].get('model')=='aki-hoshino':
  z=x['actualClearRayWitness'];q=np.array(z['sharedProjectedPatchPointXYZ']);p=np.array(z['triangleA']['verticesWorldXYZ']);n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n);ax=abs(n).argmax();q[ax]=(n@p[0]-np.delete(n,ax)@np.delete(q,ax))/n[ax];witnesses.append(dict(model='aki-hoshino',labels=[x['materialA']['label'],x['materialB']['label']],owner=x['sourceA'],eye=z['ordinaryReachableEyeXYZ'],target=q.tolist(),reportedRoundedPoint=z['sharedProjectedPatchPointXYZ'],sourceFaces=[z['triangleA']['sourceFaceIndex'],z['triangleB']['sourceFaceIndex']]))
res=[];logical=lambda s:s.split(' | actual paired physical side')[0]
def read(mid,p,labels):
 g=GLB(p);own=next(x for x in ex['owners']if x.get('model')==mid);t=own['placement'];yaw=t.get('yaw',0)/2;rot=Rotation.from_quat(t.get('quaternion',[0,math.sin(yaw),0,math.cos(yaw)])).as_matrix();sc=t.get('scale',1);M=rot@np.diag([sc]*3 if np.isscalar(sc)else sc);translation=np.array(t['position']);tri=[];normal=[];sides=[];mat=[];src=[];o=0;deg=0
 for ms in g.meshes():
  name=g.j['materials'][ms['m']]['name'];part=(ms['P'].astype('f8')@M.T+translation)[ms['I']].astype('f4');n=np.cross(part[:,1]-part[:,0],part[:,2]-part[:,0]);deg+=int(sum(np.linalg.norm(n,axis=1)<=2e-11))
  if logical(name) in labels:
   tri.append(part);normal.append(n);sides.extend([g.j['materials'][ms['m']].get('doubleSided',False)]*len(part));mat.extend([name]*len(part));src.extend(range(o,o+len(part)))
  o+=len(part)
 return np.concatenate(tri).astype('f8'),np.concatenate(normal).astype('f8'),np.asarray(sides,bool),mat,src,deg
def trace(data,eye,target):
 T,N,S,M,src,deg=data;e=np.array(eye,'f8');d=np.array(target,'f8')-e;dist=np.linalg.norm(d);d/=dist
 # Test actual witness ray with exact same finite projection; near coplanarity
 # tolerance is actual QA 150µm, no other distant geometry counted.
 a=T[:,0];u=T[:,1]-a;v=T[:,2]-a;h=np.cross(d,v);den=np.einsum('ij,ij->i',u,h);good=abs(den)>1e-13;inv=np.zeros(len(den));inv[good]=1/den[good]
 z=e-a;b=inv*np.einsum('ij,ij->i',z,h);q=np.cross(z,u);c=inv*(q@d);dd=inv*np.einsum('ij,ij->i',v,q)
 mask=good&(b>=-1e-6)&(c>=-1e-6)&(b+c<=1+1e-6)&(abs(dd-dist)<=.00015)&(S|(N@d<0))
 return [dict(face=src[i],material=M[i],distance=float(dd[i]),doubleSided=bool(S[i]))for i in np.flatnonzero(mask)]
for mid in mids:
 ww=[x for x in witnesses if x['model']==mid];labels=set(y for x in ww for y in x['labels']);before=read(mid,R/'v6-merged-provisional/imports/architecture'/f'{mid}.glb',labels);after=read(mid,R/'architecture-v6/pack/last-source/architecture'/f'{mid}.glb',labels)
 for x in ww:
  bb=[y for y in trace(before,x['eye'],x['target'])if logical(y['material'])in x['labels']];aa=[y for y in trace(after,x['eye'],x['target'])if logical(y['material'])in x['labels']]
  print(mid,x['sourceFaces'],len(bb),'->',len(aa),x['labels'],flush=True);res.append(dict(**x,before=bb,after=aa))
 print('world-float32 degenerate totals',mid,before[-1],after[-1])
(D/'witness-proof.json').write_text(json.dumps(dict(scope='Exact current ordinary reachable eye and QA witness point, same source material group, glTF winding/double-sided respected at exact shared hit distance. Not a full current renderer rerun.',witnesses=res,beforeMultiple=sum(len(x['before'])>=2 for x in res),afterMultiple=sum(len(x['after'])>=2 for x in res),afterNoHit=sum(not x['after']for x in res)),indent=2))
assert all(len(x['before'])>=2 and len(x['after'])==1 for x in res)
