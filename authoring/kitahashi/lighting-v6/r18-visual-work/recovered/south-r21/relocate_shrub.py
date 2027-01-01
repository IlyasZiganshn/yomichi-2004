import numpy as np,json,math
from pathlib import Path
from scipy.ndimage import distance_transform_edt
# Source exact height and occupancy functions, without calling mesh creation.
exec(Path('south-r20/grade_junction2.py').read_text().split('def densify')[0])
p=json.load(open('r20-visual/imports/placements.json'));q=p['instances'][46];ids=[i for i,v in enumerate(p['instances'])if v['model']==q['model']]
start=394442;count=17280//len(ids);assert count*len(ids)==17280
sl=slice(start+ids.index(46)*count,start+(ids.index(46)+1)*count)
s=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);shrub=np.array(s[sl,:9]).reshape(-1,3,3)
lo=shrub.min((0,1));hi=shrub.max((0,1));print('range',sl,lo,hi)
assert lo[0]<6.6853<hi[0] and lo[2]<32.3671<hi[2]
j=json.load(open('south-r20/junction2-grade-receipt.json'));tiles=np.concatenate([np.array(v['surfaceGrid']).reshape(-1,3) for v in j.values()])
# Require actual soil or native substrate, obstacle clearance, and no near road ribbon, including old road raster.
from scipy.spatial import cKDTree
kd=cKDTree(tiles[:,[0,2]]);rad=max(np.linalg.norm((shrub[:,:,[0,2]]-np.array(q['position'])[[0,2]]).reshape(-1,2),axis=1))
dr=distance_transform_edt(~R['road'])*pitch
candidates=[]
for x in np.arange(3.6,9.3,.15):
 for z in np.arange(29.5,35.8,.15):
  a=np.array([x,z]);ix,iz=np.floor((a-origin)/pitch).astype(int);d=kd.query(a)[0];c=clearance(a)
  if min(d,c,dr[iz,ix])<rad+.22:continue
  h,o=height(x,z)
  if h is None or abs(h-q['position'][1])>.04:continue
  off=math.hypot(x-q['position'][0],z-q['position'][2])
  if 'road'in str(o):continue
  candidates.append((off,-min(d,c,dr[iz,ix]),x,z,h,str(o)))
print('radius',rad,'candidate',len(candidates));print(sorted(candidates)[:12])
# Highest actual native source triangle and its physical tile; reject road/concrete.
import gzip
raw=gzip.decompress(Path('r20-visual/scene.bin.gz').read_bytes());D=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);T=np.frombuffer(raw,D).reshape(-1,3)
mask=T['flag'][:,0]!=-1;M=json.load(open('r20-visual/kosen-static-mask.json'));mask[M['ids'] if 'ids'in M else M['faces']]=False
nativeids=np.where(mask)[0];P=T['p'][mask].astype(float);P0=P[:,0];U=P[:,1]-P0;V=P[:,2]-P0;D=U[:,0]*V[:,2]-U[:,2]*V[:,0];valid=abs(D)>1e-9
minp=P.min(1);maxp=P.max(1)
def sourcehit(x,z):
 k=np.flatnonzero(valid&(minp[:,0]<=x)&(maxp[:,0]>=x)&(minp[:,2]<=z)&(maxp[:,2]>=z));d=np.array([x,z])-P0[k][:,[0,2]]
 su=(d[:,0]*V[k,2]-d[:,1]*V[k,0])/D[k];sv=(U[k,0]*d[:,1]-U[k,2]*d[:,0])/D[k];take=(su>=-1e-7)&(sv>=-1e-7)&(su+sv<=1+1e-7);k=k[take];y=P0[k,1]+su[take]*U[k,1]+sv[take]*V[k,1]
 if not len(y):return None
 i=k[np.argmax(y)];return (int(nativeids[i]),int(T['tile'][nativeids[i],0]),float(max(y)))
for c in sorted(candidates)[:14]:
 _,_,x,z,h,o=c
 print('tile',round(x,2),round(z,2),sourcehit(x,z))
print('world materials',[(i,m) for i,m in enumerate(json.load(open('r20-visual/world.json'))['materials'])][:24])
# Pick nearest robust 0.70m clearance site, in same bounded garden bed.
good=[c for c in candidates if -c[1]>=.70 and sourcehit(c[2],c[3]) and sourcehit(c[2],c[3])[1]==6]
c=min(good);_,clear,x,z,y,o=c;x,z=round(float(x),2),round(float(z),2)
new=[x,y-.0002,z];old=q['position'];delta=np.array(new)-old
sampled=[sourcehit(x+u,z+v)for u in [-.15,0,.15]for v in [-.24,0,.24]]
assert all(t and t[1]==6 and abs(t[2]-y)<.002 for t in sampled)
out={'instanceIndex':46,'model':q['model'],'landmark':q['landmark'],'priorPlacement':q,'proposedPosition':new,'delta':delta.tolist(),'sourceTriangleRange':[sl.start,sl.stop],'sourceBoundMetres':[lo.tolist(),hi.tolist()],'newBoundMetres':[(lo+delta).tolist(),(hi+delta).tolist()],'sourceSoilTile':6,'soilSamples':sampled,'minimumCenterClearanceM':-clear,'modelRadiusM':rad,'validation':'candidate soil and placement source proof only; recheck relocated shrub against full physical scene and actual in-game views'}
Path('south-r20/shrub-relocation.json').write_text(json.dumps(out,indent=2));print(out)
