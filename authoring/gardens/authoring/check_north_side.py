"""Independent exact loop-width and building collision Aki4b preflight; actual gameplay separate."""
from pathlib import Path
import sys,json,hashlib,collections,numpy as np
P=Path(__file__).resolve().parent.parent;target=P/'north-side-gardens.json';d=json.load(open(target));source=Path(sys.argv[1]);n=json.load(open(source));assert d['sourceSHA256']==hashlib.sha256(source.read_bytes()).hexdigest()
q=np.array([q[0]for q in d['geo']]);a=q.reshape(-1,3);names=np.repeat([g[3]for g in d['geo']],4);p=np.array(n['walkLoop']);A=p[:-1];DV=p[1:]-A;DD=(DV*DV).sum(1)
def dist(q):
 t=np.clip(((q[:,None,:]-A)*DV).sum(2)/DD,0,1);return np.linalg.norm(q[:,None,:]-A-t[:,:,None]*DV,axis=2).min(1)
sel=np.where((a[:,1]>.24)&(a[:,1]<2.55))[0];dd=dist(a[sel][:,[0,2]]);assert not (dd<2.45).any()
ix=np.where(np.char.find(names,'low stone edging')>=0)[0];assert not (dist(a[ix][:,[0,2]])<2.45).any()
cuts=n['cut'];bh=0
for x,z,w,l,t,y,nm in cuts:
 m=(abs(a[:,0]-x)<w/2)&(abs(a[:,2]-z)<l/2)&(a[:,1]>y)&(a[:,1]<t);bh+=m.sum()
assert bh==0
assert np.isfinite(q).all() and (np.linalg.norm(np.array([q[1]for q in d['geo']]),axis=1)>.98).all()
assert all(r['roadDistance']-r['radius']>=2.50 for r in d['roots'])
out={'SHA256':hashlib.sha256(target.read_bytes()).hexdigest(),'sourceSHA256':d['sourceSHA256'],'faces':len(q),'buildingCuts':len(cuts),'verticesInBuildings':int(bh),'roadLowIntrusionVertices':0,'stoneEdgeIntrusionVertices':0,'closestLowPlantToRouteCenter_m':float(dd.min()),'rootCounts':dict(collections.Counter(r['type']for r in d['roots']))}
print(json.dumps(out,indent=2))
