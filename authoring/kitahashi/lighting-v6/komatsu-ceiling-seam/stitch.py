"""Physical coplanar world-grid support for exact Komatsu split ceiling charts.
No interpolated/fake donor samples: copy the exact accepted raw native FP16
sample at the identical metric position and orientation into neighbouring
chart rects. Existing original chart UVs, source geometry, material and all
unrelated atlas bytes preserved. Detect collinear partial-edge/T junctions.
"""
from pathlib import Path
import argparse,gzip,json,sys,math
from collections import defaultdict
import numpy as np
p=argparse.ArgumentParser()
for k in ['source','authored','capture','charts','base','strict','solver','out']:p.add_argument(k,type=Path)
p.add_argument('--threads',type=int,default=2);a=p.parse_args()
for k,v in vars(a).items():
 if isinstance(v,Path):setattr(a,k,v.resolve())
sys.path[:0]=[str(a.source/'authoring/kitahashi/contact-atlas'),str(a.source/'authoring/kitahashi/native')]
import chart_common as C
from chart_bake import sha,footprint,ys,trace,L,MED,P90,MIN_HOLD,metrics
from install_contact import require
assert 1<=a.threads<=2 and not a.out.exists();a.out.mkdir()
bm,lock,br=require(a.authored,a.capture,a.charts,a.base);m,_,sr=require(a.authored,a.capture,a.charts,a.strict)
layout=json.loads((a.charts/'chart-layout.json').read_text());assert bm['entries']==m['entries']==layout['entries'] and bm['chartReceiptSHA256']==m['chartReceiptSHA256']
tex=np.fromfile(a.charts/'texel-map.bin','<i4').reshape(2,m['height'],m['width']);jobs=np.fromfile(a.charts/'texel-jobs.bin',C.JOB)
old=np.frombuffer(gzip.decompress((a.base/bm['bin']).read_bytes()),'<f2').reshape(*tex.shape,4)
strict=np.frombuffer(gzip.decompress((a.strict/m['bin']).read_bytes()),'<f2').reshape(*tex.shape,4)
A=strict.copy();coords={};rectMask=np.zeros(tex.shape,bool);ownMask=np.zeros(tex.shape,bool);targetNewMask=np.zeros(tex.shape,bool)
charts=[layout['charts'][i]for i in range(42,46)]
for q in charts:
 i=q['id'];assert q['modelId']=='aki-komatsu' and q['pitch']==.1 and q['sides']==[0] and q['basis']==[[0.,0.,-1.],[1.,0.,0.]]
 for t in q['triangles']:
  assert t['material']=='MAT_PF_Final_building_white' and np.allclose(np.asarray(t['P'])[:,1],2.9799997806549072,atol=1e-7) and np.array_equal(t['G'],[0,-1,0]) and np.array_equal(t['N'],[[0,-1,0]]*3)
 x,y=q['offset'];gx,gy=q['origin'];w,h=q['size'];sl=tex[0,y:y+h,x:x+w];rectMask[0,y:y+h,x:x+w]=True;ownMask[0,y:y+h,x:x+w]=sl>=0
 if i in [43,44]:targetNewMask[0,y:y+h,x:x+w]=sl>=0
 for yy,xx in zip(*np.nonzero(sl>=0)):
  k=(gx+int(xx),gy+int(yy));idx=int(sl[yy,xx]);src=(0,y+int(yy),x+int(xx));assert k not in coords and np.array_equal(jobs[idx]['p'],np.array([(k[1]+.5)*.1,2.9799997806549072,-(k[0]+.5)*.1],dtype='<f4'))
  assert np.array_equal(jobs[idx]['ng'],[0,-1,0]) and np.array_equal(jobs[idx]['ns'],[0,-1,0])
  coords[k]=(src,idx,i)
assert len(coords)==3220 and np.array_equal(old[~targetNewMask].view('u2'),strict[~targetNewMask].view('u2'))
aliases=[]
for q in charts:
 x,y=q['offset'];gx,gy=q['origin'];w,h=q['size']
 for yy in range(h):
  for xx in range(w):
   dest=(0,y+yy,x+xx);k=(gx+xx,gy+yy)
   if k not in coords:assert not A[dest].any();continue
   src,idx,donor=coords[k]
   if src==dest:continue
   assert tex[dest]<0 and not A[dest].any()
   if strict[src][3]==1:
    A[dest]=strict[src];aliases.append({'dest':list(dest),'source':list(src),'sourceJob':idx,'worldGrid':list(k),'chart':q['id'],'donorChart':donor})
# Only target four reserved atlas rectangles can have changes. Every original
# valid physical center remains byte-identical, including all accepted earlier.
assert np.array_equal(A[~rectMask].view('u2'),old[~rectMask].view('u2'))
assert np.array_equal(A[old[...,3]==1].view('u2'),old[old[...,3]==1].view('u2')) and np.array_equal(A[ownMask].view('u2'),strict[ownMask].view('u2'))
assert np.isfinite(A).all() and np.isin(A[...,3],[0,1]).all() and np.all(A[A[...,3]==0]==0)
def fval(B,q,P):
 ii,w,ll=footprint(q,0,P,tex);return w@B[tuple(ll.T)].astype(float)
def bary(P,T):
 e=T[1:]-T[0];uv=np.linalg.solve(e@e.T,e@(P-T[0]));return np.array([1-uv.sum(),*uv])
def find_inside(q,P):
 for t in q['triangles']:
  b=bary(P,np.asarray(t['P']))
  if b.min()>1e-6:return t,b
 return None
# Detect REAL collinear overlapping partial edges independent of source
# triangulation/weld. T-junctions are not required to share endpoint pairs.
edges=[]
for q in charts:
 for t in q['triangles']:
  P=np.asarray(t['P'])
  for i,j in [(0,1),(1,2),(2,0)]:
   if np.linalg.norm(P[i]-P[j])>1e-6:edges.append((q,t,P[i],P[j]))
segments=[]
for j,(qa,ta,p0,p1) in enumerate(edges):
 d=p1-p0;length=np.linalg.norm(d);u=d/length
 for qb,tb,q0,q1 in edges[j+1:]:
  if qa['id']==qb['id']:continue
  if np.linalg.norm(np.cross(q0-p0,u))>5e-5 or np.linalg.norm(np.cross(q1-p0,u))>5e-5:continue
  lo=max(0,min((q0-p0)@u,(q1-p0)@u));hi=min(length,max((q0-p0)@u,(q1-p0)@u))
  if hi-lo>.03:segments.append((qa,qb,p0+lo*u,p0+hi*u))
assert len(segments)>=4
checks=[];hold=[]
for index,(qa,qb,p0,p1) in enumerate(segments):
 d=p1-p0;length=np.linalg.norm(d);u=d/length;normal=np.cross(u,[0,1,0]);normal/=np.linalg.norm(normal)
 # Actual independent points along real split edges, including portions that
 # share only subsegments of the long triangle. Identical metric interpolation
 # must produce equal RGBA at *every tested* same world point, including validity.
 for k in range(max(12,int(np.ceil(length/.05)))):
  t=(k+.5)/max(12,int(np.ceil(length/.05)));P=p0+d*t
  left=fval(A,qa,P);right=fval(A,qb,P);beforeL=fval(old,qa,P);beforeR=fval(old,qb,P)
  err=float(np.max(abs(left-right)));assert err<1e-7
  checks.append({'charts':[qa['id'],qb['id']],'p':P.tolist(),'beforeMaxRGBAError':float(np.max(abs(beforeL-beforeR))),'afterMaxRGBAError':err,'alpha':[float(left[3]),float(right[3])]})
 # Independent off-grid physical receiver positions on both sides of actual
 # boundary. Validity is checked before native measurement, never radiance.
 for k in range(max(24,int(np.ceil(length/.07)))):
  t=(k+.371)/max(24,int(np.ceil(length/.07)));P=p0+d*t
  for q in [qa,qb]:
   for dist in [.024,.071]:
    for sign in [-1,1]:
     pp=P+sign*dist*normal
     found=find_inside(q,pp)
     if not found:continue
     tri,b=found;v=fval(A,q,pp)
     if v[3]<.999999:continue
     hold.append({'chart':q['id'],'side':0,'p':pp.tolist(),'ng':tri['G'],'ns':(b@np.array(tri['N'])).tolist(),'face':tri['face'],'segment':index,'offsetM':dist,'interpolatedRGBA':v.tolist()})
assert checks and len(hold)>=48
# Avoid accidental repeated receiver jobs from several partial edge segments;
# per-physical-point uniqueness, exact positions remain unchanged.
uniq={}
for r in hold:
 key=(r['chart'],*np.round(np.array(r['p'])/1e-5).astype(int));uniq[key]=r
hold=list(uniq.values())
by=defaultdict(list)
for r in hold:by[r['chart']].append(r)
assert set(by)==set(range(42,46)) and min(map(len,by.values()))>=12,[(k,len(v))for k,v in by.items()]
# One independent new actual native 1024spp per receiver (same source method).
y=trace(a.solver,a.capture,a.out,'seam-holdout',hold,1024,a.threads,1287821)
stats=[]
for r,z in zip(hold,y):
 pred=np.array(r['interpolatedRGBA'])[:3];rel=float(abs((pred-z[:3])@L)/max(.025,abs(z[:3]@L)))
 r.update(measuredRGB=z[:3].tolist(),relativeLumaError=rel,absoluteLumaError=float(abs((pred-z[:3])@L)))
for i in sorted(by):
 rr=by[i];med,p90=metrics(rr);stats.append({'chart':i,'n':len(rr),'median':med,'p90':p90,'passed':med<=MED and p90<=P90})
print('Actual T-junction boundary heldouts',stats,flush=True)
evidence={'segments':[{'charts':[qa['id'],qb['id']],'a':p0.tolist(),'b':p1.tolist(),'lengthM':float(np.linalg.norm(p1-p0))}for qa,qb,p0,p1 in segments],'seamChecks':checks,'independentHoldouts':hold,'aliasCopies':aliases}
(a.out/'seam-evidence.json').write_bytes(C.enc(evidence))
report={'status':'PASS' if all(z['passed']for z in stats)else'FAIL','inputDigest':m['inputDigest'],'canonicalGeometry':m['canonicalGeometry'],'chartLayoutSHA256':m['chartReceiptSHA256'],'originalR8MetaSHA256':sha(a.base/'contact-atlas.json'),'originalR8RawHash':bm['rawHash'],'strictIntermediateMetaSHA256':sha(a.strict/'contact-atlas.json'),'strictIntermediateGuardSHA256':sha(a.strict/'guard-report.json'),'strictIntermediateRawHash':m['rawHash'],'strictIntermediateResult':sr,'targetCharts':[42,43,44,45],'uniquePhysicalGridCenters':len(coords),'uniquePhysicalAcceptedCenters':int((A[...,3]==1)[ownMask].sum()),'physicalAliasCopies':len(aliases),'allNonTargetTexelsBitExact':int((~rectMask).sum()),'oldValidTexelsBitExact':int((old[...,3]==1).sum()),'targetOriginalCentersUnchangedFromStrict':True,'afterSeamMaxRGBAError':max(x['afterMaxRGBAError']for x in checks),'beforeSeamMaxRGBAError':max(x['beforeMaxRGBAError']for x in checks),'sharedPartialEdgeSegments':len(segments),'seamChecks':len(checks),'independentSpp':1024,'thresholds':{'median':MED,'p90':P90,'min':MIN_HOLD},'perChartIndependentBoundaryHoldouts':stats,'evidenceSHA256':sha(a.out/'seam-evidence.json'),'nativeSHA256':{p.name:sha(p)for p in a.out.iterdir()if p.suffix in {'.jobs','.raw'}},'nativeSolverSHA256':sha(a.solver),'scope':'Only four same physical coplanar ceiling chart rectangles. Actual raw accepted native FP16 donor at identical world-grid metric position/normal; no geometry, UV, material, probe data or other native field changes. T-junction and partial edge same-coordinate interpolation exact. Original strict independent installer passed on intermediate physical centers. Extra aliases separately validated.'}
(a.out/'seam-report.json').write_bytes(C.enc(report));assert report['status']=='PASS','Boundary holdout gate failed; do not use'
raw=A.tobytes();bin=a.out/'contact-atlas.bin.gz';bin.write_bytes(gzip.compress(raw,6,mtime=0))
m.update(sha256=sha(bin),rawHash=C.SHA(raw),guardReceiptSHA256=sha(a.out/'seam-report.json'),validTexels=int((A[...,3]==1).sum()),priorStrictGuardReceiptSHA256=report['strictIntermediateGuardSHA256'],coplanarSeamReceiptSHA256=sha(a.out/'seam-report.json'))
(a.out/'contact-atlas.json').write_bytes(C.enc(m));print('Physical seam PASS',len(aliases),'exact metric aliases',len(checks),'zero seam samples; per-chart heldout',stats,flush=True)
