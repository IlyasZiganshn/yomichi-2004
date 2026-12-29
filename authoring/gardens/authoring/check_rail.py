"""Verify the actual rail and Aki5 walked loop metadata, not screenshots."""
from pathlib import Path
import json,numpy as np,hashlib,sys,collections
from PIL import Image
P=Path(__file__).resolve().parent.parent;dpath=Path(sys.argv[1]);d=json.load(open(dpath));cuts=[]
for fn in sys.argv[2:]:cuts+=json.load(open(fn))['cut']
qv=np.array([q[0]for q in d['geo']]);a=np.vstack(qv);names=np.repeat([q[3]for q in d['geo']],4);norm=np.array([q[1]for q in d['geo']]);assert np.isfinite(qv).all() and (np.linalg.norm(norm,axis=1)>.98).all()
report={'architectureCuts':len(cuts),'geometryFaces':len(d['geo']),'numberOfTrees':len(d['plantRoots']),'sha256':hashlib.sha256(dpath.read_bytes()).hexdigest()}
hits=[]
for x,z,w,l,t,y,k in cuts:
 hit=(abs(a[:,0]-x)<w/2)&(abs(a[:,2]-z)<l/2)&(a[:,1]>y)&(a[:,1]<t)
 if hit.any():hits.append((k,int(hit.sum())))
assert not hits,hits;report['verticesInArchitecture']=0
lo=qv.min(1);hi=qv.max(1);rr=(hi[:,2]>=-31.48)&(lo[:,2]<=-28.42)&(hi[:,1]>=.14)&(lo[:,1]<=5.53)
assert not rr.any(),[(d['geo'][i][3],lo[i],hi[i]) for i in np.where(rr)[0]]
report['railEnvelopeIntersectingFaceAABB']=0;report['railEnvelope_m']={'z':[-31.48,-28.42],'y':[.14,5.53]}
mask=np.array(Image.open(P/'materials/187-alpha.png'));base=np.array(Image.open(P/'materials/187-base.png').getchannel('A'));assert np.array_equal(mask,base);report['alphaExact']=True
if 'loop' in dpath.name:
 p=np.array(json.load(open(P/'authoring/northlane-layout.json'))['walkLoop']);a0=p[:-1];b=p[1:];v=b-a0;vd=(v*v).sum(1)
 def nearest(pts):
  t=np.clip(((pts[:,None,:]-a0)*v).sum(2)/vd,0,1);return np.linalg.norm(pts[:,None,:]-a0-t[:,:,None]*v,axis=2).min(1)
 rootClear=[float(nearest(np.array([[r[1],r[2]]]))[0])-r[4]*1.05 for r in d['plantRoots'] if r[2]<-38.]
 sel=np.where((a[:,2]<-36.4)&(a[:,1]>.24)&(a[:,1]<2.5))[0];hits=sel[nearest(a[sel][:,[0,2]])<2.45]
 assert not len(hits),collections.Counter(names[hits]);assert min(rootClear)>2.45
 report['minimumColliderDistanceToLaneCenter_m']=min(rootClear);report['laneIntrusionVerticesUnder2p5m']=0
print(json.dumps(report,indent=2))
