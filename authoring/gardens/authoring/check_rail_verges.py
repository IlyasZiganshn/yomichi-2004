"""Conservative sweep envelope clearance (triangle horizontal bounding-circle) and exact vertical root support."""
from pathlib import Path
import numpy as np,hashlib,json,collections,sys
from rail_verge_ground import hits,xz,pose,BR
P=Path(__file__).resolve().parent.parent;target=P/'rail-verges.json';d=json.load(open(target))
pts=np.array([r[0] for r in d['geo']]);N=np.array([r[1] for r in d['geo']])
assert np.isfinite(pts).all() and (np.linalg.norm(N,axis=1)>.98).all()
names=np.array([r[3] for r in d['geo']])
# Use whole source-curve. Segment spacing .5m, sagitta < 0.00021 m for R=150m.
track=np.array([pose(s)[0] for s in np.arange(-185,185.0001,.5)]);a=track[:-1];v=track[1:]-a;vv=(v*v).sum(1)
def sweep(xz):
    f=np.clip(((xz[:,None,:]-a)*v).sum(2)/vv,0,1)
    return np.linalg.norm(xz[:,None,:]-a-f[:,:,None]*v,axis=2).min(1)
lo=pts.min(1);hi=pts.max(1)
i=np.where((lo[:,1]<5.53)&(hi[:,1]>.14))[0];p=pts[i][:,:,[0,2]];mid=(p.max(1)+p.min(1))*.5
rad=np.linalg.norm(p-mid[:,None,:],axis=2).max(1);dists=np.concatenate([sweep(mid[k:k+256]) for k in range(0,len(mid),256)])
bound=dists-rad
assert (bound>=1.523+0.00021).all(),collections.Counter(names[i[bound<1.52321]])
maxerr=0.
for r in d['roots']:
 p=r['world'];h=hits([p[0],p[2]]);assert h and h[0][1]==r['source'],r
 assert h[0][1].startswith('Far land' if r['type']=='tree' else ('Far land','Higashi soil')),r
 if r['type']=='tree':assert h[0][2]>=.86
 maxerr=max(maxerr,abs(p[1]-h[0][0]))
assert maxerr<1e-5
for r in d['planters']:
 c=xz(r['s'],r['q']);_,f=pose(r['s']);e=np.array([-f[1],f[0]])
 for x in [-r['length']/2,0,r['length']/2]:
  for z in [-r['width']/2,0,r['width']/2]:
   h=hits(c+x*f+z*e);assert h[0][1].startswith(r['source']) and abs(h[0][0]-r['ground'])<.045,r
for k,h in d['sourceGeometrySHA256'].items():assert hashlib.sha256((BR/k).read_bytes()).hexdigest()==h
report={'geometrySHA256':hashlib.sha256(target.read_bytes()).hexdigest(),'sourceGeometrySHA256':d['sourceGeometrySHA256'],'faceCount':len(pts),'trianglesAtMost':2*len(pts),'plantTypes':dict(collections.Counter(r['type']for r in d['roots'])),'stationPlanters':len(d['planters']),'supportMaxError_m':maxerr,'railFacesInHeightEnvelope':int(len(i)),'minimumConservativeHorizontalDistance_m':float(bound.min()),'minimumBeyondFullTrainWidth_m':float(bound.min()-1.52321),'angle_rad':float(np.arctan2(v[-1,1],v[-1,0]))}
(P/'authoring'/'rail-verges-verified.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
