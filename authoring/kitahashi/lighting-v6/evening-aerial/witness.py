"""Source-locked camera rays and local clear-medium term comparison for actual
ordinary evening photos. Native center/disk visibility is ground truth for
static geometry; GPU depth-map approximation and rendered RGB still need QA."""
from pathlib import Path
import argparse,hashlib,json,math,subprocess
import numpy as np
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('runtime',type=Path);p.add_argument('native',type=Path);p.add_argument('qa',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
O=a.out;assert not O.exists();O.mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
profile=load(a.runtime/'lighting-profile.json');capture=load(a.native/'capture-report.json');meta=load(a.native/'capture-input.json')
assert profile['kind']=='evening' and sha(a.runtime/'lighting-profile.json')=='42f4b040aab6ffb125fbcafba2f50e54dd32bcad717988eb2f908294c0b0fae0'
assert capture['geometryDigest']==meta['inputDigest']==load(a.runtime/'imports/irradiance.json')['inputDigest']
solar=np.array(profile['solarDirection']);solarRGB=np.array(profile['solarEoverPi']);assert np.linalg.norm(solar)-1<1e-6
def norm(v):return v/np.linalg.norm(v)
jobs=[];rows=[]
views=[('evening-open-sky-r7','01-actual-west-horizon.png',[120,220,280,330,370,410,455,520,610],[310,350,375,400,430,470,520]),('evening-live-r7','06-alley-reverse.png',[38,80,120,160,195,230,270,310,350],[320,365,405,450,495,540,590,650,710])]
for q,filename,xs,ys in views:
 report=load(a.qa/q/'report.json');photo=next(z for z in report['photos'] if z['file']==filename)
 assert sha(a.qa/q/filename)==photo['sha256']
 im=np.asarray(Image.open(a.qa/q/filename).convert('RGB'));H,W=im.shape[:2];assert [W,H]==photo['size']
 pose=photo.get('actual')or photo['actualBefore'];eye=np.asarray(pose.get('eye')or [pose['p'][k]for k in 'xyz']);fw=norm(np.asarray(pose['forward']));right=norm(np.cross(fw,[0,1,0]));up=np.cross(right,fw);tf=math.tan(math.radians(33))
 for x in xs:
  for y in ys:
   d=norm(fw+right*((2*(x+.5)/W-1)*tf*W/H)+up*((1-2*(y+.5)/H)*tf));jobs.append((eye,d));rows.append({'view':filename,'pixel':[x,y],'RGB':im[y,x].tolist(),'eye':eye.tolist(),'ray':d.tolist(),'photoSHA256':photo['sha256']})
J=np.asarray(jobs,dtype='<f4');assert J.shape==(len(rows),2,3);J.tofile(O/'camera.jobs')
source=Path(__file__).resolve().with_name('aerial_probe.cpp');exe=O/'aerial-probe'
subprocess.run(['c++','-std=c++17','-O2','-pthread','-I',str(a.source/'native'),'-I',str(a.source/'authoring/kitahashi/native'),str(source),'-o',str(exe)],check=True)
subprocess.run([str(exe),str(a.native),str(O/'camera.jobs'),str(O/'camera.raw')],check=True)
dtype=np.dtype([('hit','<i4'),('mat','<i4'),('first','<i4'),('firstMat','<i4'),('skipped','<i4'),('dist','<f4'),('sky0','<f4',3),('center3','<f4',3),('center48','<f4',48),('disk48','<f4',48)])
A=np.fromfile(O/'camera.raw',dtype);assert len(A)==len(rows);assert np.isfinite(A['sky0']).all() and np.isfinite(A['dist']).all() and np.isin(A['hit']>=0,[True,False]).all()
names=meta['materialNames'];ranges=[];off=0
for k,n in meta['byModel'].items():ranges.append((off,off+n,k));off+=n
model=lambda i:next(k for b,e,k in ranges if b<=i<e)
L=np.array([.2126,.7152,.0722]);g=.8
for z,r in zip(rows,A):
 if r['hit']<0:z['opaqueHit']=False;continue
 d=np.asarray(z['ray']);o=np.asarray(z['eye']);dist=float(r['dist']);P=o+d*dist
 alt=max(0,.0005*(o[1]+P[1]));rhoR=np.exp(-alt/8);rhoM=np.exp(-alt/1.2)
 betaR=np.array([.005802,.013558,.0331])*.001*rhoR;betaMSca=.003996*.001*rhoM;beta=betaR+.00444*.001*rhoM;mu=np.clip(d@solar,-1,1)
 phaseR=3/(16*np.pi)*(1+mu*mu);phaseM=(1-g*g)/(4*np.pi*(1+g*g-2*g*mu)**1.5);source=np.pi*solarRGB*(betaR*phaseR+betaMSca*phaseM)
 def intscatter(vis):
  K=len(vis);h=dist/K;t=np.exp(-beta*h);weights=(1-t)[None,:]*t[None,:]**np.arange(K)[:,None]
  return source/beta*(np.asarray(vis)@weights)
 v3=r['center3'];v48=r['center48'];vd=r['disk48'];assert all(np.all((v>=0)&(v<=1)) for v in [v3,v48,vd])
 old=(1-np.exp(-.00085*dist))*r['sky0'];uu=intscatter(np.ones(3));new=intscatter(v3);ref=intscatter(vd)
 z.update(opaqueHit=True,mixedFace=int(r['hit']),model=model(int(r['hit'])),material=names[int(r['mat'])],firstFace=int(r['first']),firstMaterial=names[int(r['firstMat'])],transparentSkipped=int(r['skipped']),distanceM=dist,point=P.tolist(),sunAngleDegrees=float(np.degrees(np.arccos(mu))),oldSkyAngularLOD0RGB=r['sky0'].tolist(),oldArtificialInScatterRGB=old.tolist(),physicalUnoccludedInScatterRGB=uu.tolist(),physical3ActualCenterVisibilityRGB=new.tolist(),physical48ActualFiniteDiskRGB=ref.tolist(),oldTransmittance=float(np.exp(-.00085*dist)),physicalTransmittanceRGB=np.exp(-beta*dist).tolist(),center3Visibility=v3.tolist(),center48Mean=float(v48.mean()),finiteDisk48Mean=float(vd.mean()),oldInscatterLuma=float(old@L),physicalUnoccludedLuma=float(uu@L),physical3Luma=float(new@L),physical48Luma=float(ref@L))
 # Independent mathematical all-lit segment consistency and no energy injection.
 assert np.max(abs(uu-source/beta*(1-np.exp(-beta*dist))))<1e-12 and np.all(new<=uu+1e-12) and np.all(ref<=uu+1e-12)
groups=[]
for filename in sorted(set(z['view'] for z in rows)):
 rr=[z for z in rows if z['view']==filename and z['opaqueHit']];near=[z for z in rr if z['oldInscatterLuma']>.002 and z['sunAngleDegrees']<35]
 def med(key):return float(np.median([q[key]for q in near])) if near else None
 groups.append({'view':filename,'totalCameraRays':sum(z['view']==filename for z in rows),'opaqueHits':len(rr),'selectedNearSunOldInscatterAbove002':len(near),'distanceMMedian':med('distanceM'),'oldInscatterLumaMedian':med('oldInscatterLuma'),'physicalUnoccludedLumaMedian':med('physicalUnoccludedLuma'),'physical3ActualCenterLumaMedian':med('physical3Luma'),'physical48FiniteDiskLumaMedian':med('physical48Luma'),'fullyOccludedFiniteDiskPaths':sum(z['finiteDisk48Mean']<.00001 for z in near),'medianPhysicalOverOld':float(np.median([q['physical48Luma']/q['oldInscatterLuma']for q in near])) if near else None,'maxPhysical3AbsErrorVs48':max((abs(q['physical3Luma']-q['physical48Luma']) for q in near),default=0)})
r={'status':'ACTUAL_SOURCE_RAY_WITNESS','scope':'Independent real static BVH rays from exact recorded ordinary evening camera pose/default 66 degree FOV; original directional sky LOD0 term approximation (not full raster or screenshot RGB reconstruction); actual native geometric solar transmission along finite camera segment. 3 center samples vs 48×16 finite-disk actual rays; GPU shadow map implementation remains approximate and visual QA required.','inputDigest':capture['geometryDigest'],'profileSHA256':sha(a.runtime/'lighting-profile.json'),'solverSourceSHA256':sha(a.source/'native/transport.cpp'),'mixedSolverSourceSHA256':sha(a.source/'authoring/kitahashi/native/mixed_bsdf.inc'),'cameraJobsSHA256':sha(O/'camera.jobs'),'cameraRawSHA256':sha(O/'camera.raw'),'nativeProbeSHA256':sha(exe),'groups':groups,'rows':rows}
(O/'actual-aerial-witness.json').write_text(json.dumps(r,indent=1)+'\n');print(json.dumps(groups,indent=2))
