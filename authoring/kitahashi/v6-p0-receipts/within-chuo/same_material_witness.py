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

q=json.load(open('qa-v6/same-material-audit/substantial-direct.json'))
out=[]
for g in q['allSubstantial']:
 if g.get('material',{}).get('model')!='arch-chuo':continue
 eye=g['actualEyeXYZ'];point=g['pointXYZ'];om=hits(old,eye,point);nm=hits(new,eye,point)
 ids=[g['sourceFaceA'],g['sourceFaceB']]
 a,b=(old[x]['xyz'].astype('f8')for x in ids)
 rd=np.asarray(point)-eye;length=np.linalg.norm(rd);rd/=length
 def plane_hit(T):
  nn=np.cross(T[1]-T[0],T[2]-T[0]);return float(nn@(T[0]-eye)/(nn@rd)-length)
 tt=[plane_hit(a),plane_hit(b)];on=lambda x:min(abs(x['offsetM']-u)for u in tt)<2e-5
 oh=[x for x in om if x['material']==0 and on(x)];nh=[x for x in nm if x['material'] in (0,19) and on(x)]
 row=dict(sourceFaces=ids,eye=eye,point=point,oldPlaneHits=oh,newPlaneHits=nh,actualSourcePlaneOffsetsM=tt,remaining=len(nh)>1,originalAreaM2=g['exactAreaM2'],uvDifference=g['repeatUvModDelta'])
 out.append(row);print(row)
(p/'same-material-witness.json').write_text(json.dumps(out,indent=2))
