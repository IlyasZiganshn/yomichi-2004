"""Retest exactly the nine independent actual clear-ray witnesses, both material
same-facing removal and physically-sided opposite sheets, actual opaque hits."""
from pathlib import Path
import numpy as np,json,sys
D=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')])
p=Path(sys.argv[1]);old=np.fromfile(p/'old-world.bin',D);new=np.fromfile(p/'new-world.bin',D);q=json.load(open('qa-v6/final-within-visibility/visibility-detailed.json'));matches=[]
def hits(a,eye,target):
 eye=np.array(eye,'f8');tar=np.array(target,'f8');delta=tar-eye;length=np.linalg.norm(delta);direction=delta/length
 keep=((a['flags']&3)==0)&np.all(a['xyz'].min(1)<=np.maximum(eye,tar)+.001,axis=1)&np.all(a['xyz'].max(1)>=np.minimum(eye,tar)-.001,axis=1)
 a=a[keep];w=a['xyz'].astype('f8');e1=w[:,1]-w[:,0];e2=w[:,2]-w[:,0];N=np.cross(e1,e2);det=-N@direction;c=((det>1e-14)|(((a['flags']&4)>0)&(abs(det)>1e-14)));a=a[c];w=w[c];e1=e1[c];e2=e2[c];det=det[c]
 hi=np.cross(direction,e2);src=eye-w[:,0];u=np.sum(hi*src,axis=1)/det;q=np.cross(src,e1);v=q@direction/det;t=np.sum(q*e2,axis=1)/det
 ok=(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>0)
 idx=np.flatnonzero(ok&(abs(t-length)<=.001))
 return sorted([{'material':int(a['material'][i]),'face':int(a['face'][i]),'side':('double'if a['flags'][i]&4 else'front'),'offsetM':float(t[i]-length)}for i in idx],key=lambda z:z['offsetM'])
maps={i:i for i in range(19)};maps.update(dict(zip(range(19,27),[0,1,4,5,6,9,10,11])))
for g in q['groups']:
 if g.get('sourceA',{}).get('model')!='arch-chuo' or g['classification']!='EXPOSED':continue
 w=g['actualClearRayWitness'];eye=w['ordinaryReachableEyeXYZ'];point0=np.array(w['sharedProjectedPatchPointXYZ'],'f8')
 # QA serializes witness at ~5 significant digits; at grazing rays this
 # magnifies .036mm plane rounding to .354mm radial error. Restore its
 # exact actual paired plane coordinate, leaving tangential point unchanged.
 A=np.array(w['triangleA']['verticesWorldXYZ'],'f8');B=np.array(w['triangleB']['verticesWorldXYZ'],'f8');n0=np.cross(A[1]-A[0],A[2]-A[0]);n0/=np.linalg.norm(n0);point=(point0+n0*((n0@A[0]+n0@B[0])*.5-n0@point0)).tolist();pair={g['materialA']['index'],g['materialB']['index']};o=hits(old,eye,point);n=hits(new,eye,point)
 rd=np.array(point)-eye;length=np.linalg.norm(rd);rd/=length
 def plane_hit(T):
  nn=np.cross(T[1]-T[0],T[2]-T[0]);return float(nn@(T[0]-eye)/(nn@rd)-length)
 # Accept hits on either actual source plane, not unrelated third physical
 # surfaces merely within 0.2mm of a grazing target. The latter remain
 # reported, e.g. near timber face at -0.132mm in the 0/1 witness.
 tt=[plane_hit(A),plane_hit(B)];on=lambda x:min(abs(x['offsetM']-u)for u in tt)<2e-5
 om={x['material']for x in o if x['material'] in pair and on(x)};nm={maps[x['material']]for x in n if maps[x['material']]in pair and on(x)};r=dict(pair=sorted(pair),eye=eye,point=point,originalRoundedPoint=point0.tolist(),actualSourcePlaneOffsetsM=tt,oldNearHits=o,newNearHits=n,oldOriginalPairedHits=len(om),newOriginalPairedHits=len(nm),witnessResolved=len(om)==2 and len(nm)==1);matches.append(r);print('pair',r['pair'],'old',sorted(om),'new',sorted(nm),'resolved',r['witnessResolved'])
(p/'witness-rays.json').write_text(json.dumps({'scope':'Independent exact double ray against isolated owner, actual original eye and patch points rounded in QA detail; Actual source-pair plane distances ±20µm (not unrelated nearer third surfaces) both original and new hit count; all real geometry, cull tested; other owners not retested.', 'matches':matches,'resolved':sum(x['witnessResolved']for x in matches)},indent=2))
