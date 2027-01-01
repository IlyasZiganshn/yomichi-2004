import json,numpy as np,struct,math,gzip,collections,bisect,pathlib
from pathlib import Path
# Actual scene graph TRS / accessors and exact triangle-vs-triangle contact routines.
exec(Path('south-r18/audit_full.py').read_text().split('def trs(')[1].split('models={')[0].join(['def trs(', '']))
exec(Path('garden-r21/source_exact_cross.py').read_text().split("p=Path('garden-r21/")[0])
p=json.load(open('r22-south/imports/placements.json'));models={q['id']:q for q in p['models']}
r=json.load(open('gardens-r23/soil-plan.json'));sites=json.load(open('gardens-r23/tree-canopy-plan.json'))['sites']+r['sites']
S=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);raw=np.array(S[:,:9]).reshape(-1,3,3);mn=raw.min(1);mx=raw.max(1)
# Keep exact old source and R22 physical road / boundary geometry separate.
def worldglb(path):
 return glb(Path(path))
added=np.concatenate([worldglb('perimeter-r22/residential-parcel-edges.glb.gz'),worldglb('garden-r21/west-private-frontage.glb.gz'),worldglb('south-r20/junction8-street-links.glb.gz')]);al=added.min(1);ah=added.max(1)
cache={};accepted=[];rejected=[];transformed=[]
for q in sites:
 model=q['model'];m=models[model]
 if model not in cache:cache[model]=glb(Path('r22-south/imports')/m['url'].split('?')[0])
 t=q['yaw'];M=trs(q['position'],[0,math.sin(t/2),0,math.cos(t/2)],q['scale']);A=cache[model]@M[:3,:3].T+M[:3,3];lo=A.min((0,1))-.001;hi=A.max((0,1))+.001
 k=np.flatnonzero(((mn<=hi)&(mx>=lo)).all(1));B=raw[k].astype(float);src=[int(i)for i in k]
 nk=np.flatnonzero(((al<=hi)&(ah>=lo)).all(1))
 if len(nk):B=np.concatenate([B,added[nk]]);src.extend([-1-int(i)for i in nk])
 for j,T in enumerate(transformed):
  if ((T.min((0,1))<=hi)&(T.max((0,1))>=lo)).all():B=np.concatenate([B,T]);src.extend([-1000000-j]*len(T))
 bmn=B.min(1)if len(B)else np.zeros((0,3));bmx=B.max(1)if len(B)else np.zeros((0,3));out=[]
 for i,a in enumerate(A):
  l=np.flatnonzero(((bmn<=a.max(0))&(bmx>=a.min(0))).all(1))
  if not len(l):continue
  by={}
  for j2,v in segment_triangles(a,B[l])+segment_triangles_reverse(a,B[l]):by.setdefault(j2,[]).append(v)
  for j2,v in by.items():
   if len(v)<2:continue
   T=np.array(v);L=float(np.linalg.norm(T[:,None]-T[None,:],axis=2).max())
   if L<.0005:continue
   q2=B[l[j2]];n=np.cross(q2[1]-q2[0],q2[2]-q2[0]);up=abs(n[1])/max(1e-10,np.linalg.norm(n));out.append({'plantTri':i,'sourceIndex':src[l[j2]],'sourceUpNormal':float(up),'point':T.mean(0).tolist(),'lengthM':L})
 # Only ground-level roots touching source (not new fence/road/other plant)
 # are approved. No branch-through-wall or duplicate canopy geometry.
 bad=[t for t in out if t['sourceIndex']<0 or t['sourceUpNormal']<.7 or abs(t['point'][1]-q['position'][1])>.025]
 rec=dict(q,sourceModelSHA256=m['sourceSha256'],candidateSourceTriCount=len(B),actualPlantTriangles=len(A),actualBounds=[A.min((0,1)).tolist(),A.max((0,1)).tolist()],strictContacts=out,unclassified=bad)
 if bad:rejected.append(rec)
 else:accepted.append(rec);transformed.append(A)
 print(model,q['position'],'tri',len(A),'contacts',len(out),'unclassified',len(bad),flush=True)
Path('gardens-r23/exact-final-receipt.json').write_text(json.dumps({'accepted':accepted,'rejected':rejected,'scope':'actual source/route/parcel mesh and other plant intersections; allow only intended near-root horizontal source ground contacts; no placement into live candidate yet.'},indent=2));print('ACCEPT',len(accepted),'REJECT',len(rejected))
