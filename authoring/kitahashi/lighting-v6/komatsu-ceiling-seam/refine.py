"""High-SPP physical contact supplement for exactly R7 Komatsu charts 43/44.
Original guard API retained, minimum sample budgets explicit, selective field replacement only.
"""
from pathlib import Path
import argparse,json,sys,shutil,gzip,time
from collections import defaultdict
import numpy as np
p=argparse.ArgumentParser()
for k in ['source','authored','capture','charts','base','solver','work','out']:p.add_argument(k,type=Path)
p.add_argument('--threads',type=int,default=2)
a=p.parse_args()
for k,v in vars(a).items():
 if isinstance(v,Path):setattr(a,k,v.resolve())
sys.path[:0]=[str(a.source/'authoring/kitahashi/contact-atlas'),str(a.source/'authoring/kitahashi/native')]
import chart_common as C
from chart_bake import (verify_source,sha,ys,group_ids,samples,trace,assess,metrics,seam_audit,MED,P90,MIN_HOLD,L)
from install_contact import require
assert 1<=a.threads<=2 and not a.out.exists()
m,lock,baseResult=require(a.authored,a.capture,a.charts,a.base)
pre=json.loads((a.work/'preflight.json').read_text());assert pre['inputDigest']==baseResult['nativeInputDigest'] and pre['baseMetaSHA256']==sha(a.base/'contact-atlas.json') and pre['baseGuardSHA256']==sha(a.base/'guard-report.json') and pre['layoutSHA256']==sha(a.charts/'chart-layout.json') and pre['nativeSolverSHA256']==sha(a.solver) and pre['primaryJobsSHA256']==sha(a.work/'primary.jobs')
lay=json.loads((a.charts/'chart-layout.json').read_text());charts=lay['charts'];tex=np.fromfile(a.charts/'texel-map.bin','<i4').reshape(2,lay['height'],lay['width']);jobs=np.fromfile(a.charts/'texel-jobs.bin',C.JOB)
ids=np.fromfile(a.work/'target.ids','<i4');targetMask=np.isin(tex,ids);assert len(ids)==903 and len(jobs[ids])==targetMask.sum() and jobs[ids].tobytes()==(a.work/'primary.jobs').read_bytes()
for i in [43,44]:
 q=charts[i];assert q['modelId']=='aki-komatsu' and q['pitch']==.1 and q['sides']==[0] and np.all(np.isin(group_ids(tex,q,0),ids))
A=np.frombuffer(gzip.decompress((a.base/m['bin']).read_bytes()),'<f2').reshape(*tex.shape,4).copy();before=A.copy();assert not A[targetMask].any()
baseReport=json.loads((a.base/'guard-report.json').read_text());baseEv=json.loads((a.base/'holdout-evidence.json').read_text())
active=np.fromfile(a.base/'active.ids','<i4')
basePrimary=np.fromfile(a.base/'primary.raw','<f4').reshape(-1,4)
assert np.all(np.isin(ids,active))
high=np.fromfile(a.work/'primary-a.raw','<f4').reshape(-1,4);assert high.shape==(len(ids),4) and np.isfinite(high).all() and (high>=0).all() and np.all(high[:,3]==1)
full=np.zeros((len(jobs),4),'<f2');full[active]=basePrimary.astype('<f2');full[ids]=high.astype('<f2')
valid=np.zeros(len(jobs),bool);valid[tex[A[...,3]==1]]=True;valid[ids]=True
groups={(43,0),(44,0)}
# Local screen uses exact same metric as original guard, 1024 independent rays/site
local=[]
for i,s in sorted(groups):local+=samples(charts[i],s,tex,valid,max(96,int(np.ceil(charts[i]['area']/.16))),362717+131*i)
y=trace(a.solver,a.capture,a.work,'target-local',local,1024,a.threads,839311);locEv=assess(local,y,full,valid)
for row in locEv:
 if row['relativeLumaError']>P90:valid[np.array(row['ids'])]=False
assert np.array_equal(valid[tex[before[...,3]==1]],np.ones(int((before[...,3]==1).sum()),bool))
stages=[];finalEv=[]
for stage in (1,2,3):
 held=[];candidate=set()
 for i,s in sorted(groups):
  ss=samples(charts[i],s,tex,valid,96,541731+104729*stage+971*i+17*s)
  if len(ss)<MIN_HOLD:valid[group_ids(tex,charts[i],s)]=False;continue
  candidate.add((i,s));held+=ss
 groups=candidate
 y=trace(a.solver,a.capture,a.work,'target-holdout-'+str(stage),held,1024,a.threads,942149+10007*stage)
 ev=assess(held,y,full,valid);passed=set();records=[]
 for key in sorted(groups):
  rows=[q for q in ev if (q['chart'],q['side'])==key and np.all(valid[np.array(q['ids'])])]
  med,p90=metrics(rows) if len(rows)>=MIN_HOLD else (999.,999.)
  ok=med<=MED and p90<=P90;records.append({'group':list(key),'n':len(rows),'median':med,'p90':p90,'passed':ok})
  if ok:passed.add(key)
  else:valid[group_ids(tex,charts[key[0]],key[1])]=False
 groups=passed;stages.append({'stage':stage,'groups':records,'samples':len(ev)})
 print('target holdout',stage,records,flush=True)
 if stage==3:finalEv=ev
 if not groups:break
result={'status':'FAIL','inputDigest':pre['inputDigest'],'preflight':pre,'selectionSamples':len(locEv),'selectionSpp':1024,'primarySpp':1024,'holdoutSpp':1024,'stages':stages}
(a.work/'supplement-evidence.json').write_bytes(C.enc({'localEvidence':locEv,'stages':stages,'finalEvidence':finalEv}))
if not groups:
 (a.work/'supplement-report.json').write_bytes(C.enc(result));sys.exit('No target passed; retain exact original fallback.')
seams=seam_audit(charts,tex,full,valid,False);assert seams['maxPremultRGBAError']<=1e-7,'shared chart seam regression, reject target supplement';assert len(seams['checks'])==len(baseEv['seamAfter']['checks'])
finalKept=[q for q in finalEv if (q['chart'],q['side'])in groups and np.all(valid[np.array(q['ids'])])]
good=targetMask&(tex>=0)&valid[np.maximum(tex,0)];A[good]=full[tex[good]]
assert np.array_equal(A[~targetMask],before[~targetMask]) and np.array_equal(A[before[...,3]==1],before[before[...,3]==1])
assert np.isfinite(A).all() and (A>=0).all() and np.isin(A[...,3],[0,1]).all() and np.all(A[A[...,3]==0]==0)
coverage=[]
for i,s in sorted(groups):
 q=charts[i];yy,xx=ys(q);ct=int(good[s,yy,xx].sum());rows=[x for x in finalKept if (x['chart'],x['side'])==(i,s)];med,p90=metrics(rows)
 coverage.append({'group':[i,s],'acceptedCenters':ct,'sourceCenters':int((tex[s,yy,xx]>=0).sum()),'median':med,'p90':p90,'n':len(rows)})
result.update(status='PASS',acceptedGroups=[list(k) for k in sorted(groups)],coverage=coverage,selectionRejectedTexels=int(len(ids)-good.sum()),seamChecks=len(seams['checks']),maxPremultRGBAError=seams['maxPremultRGBAError'],oldValidTexels=int((before[...,3]==1).sum()),newValidTexels=int((A[...,3]==1).sum()),unchangedUntargetedTexels=int((~targetMask).sum()),primaryPaths=len(ids)*1024,selectionPaths=len(locEv)*1024,holdoutPaths=sum(x['samples'] for x in stages)*1024,evidenceSHA256=sha(a.work/'supplement-evidence.json'))
result['nativeSHA256']={p.name:sha(p) for p in a.work.iterdir() if p.suffix in {'.jobs','.raw','.ids'}}
(a.work/'supplement-report.json').write_bytes(C.enc(result))
# Compose strict original ABI guard. Existing untouched primary job values, prior
# native raw holdouts and all atlas data for non-target chart IDs preserved.
a.out.mkdir()
for f in a.base.iterdir():
 if f.suffix in {'.jobs','.raw','.ids'}:shutil.copyfile(f,a.out/f.name)
mergedPrimary=basePrimary.copy();ix=np.searchsorted(active,ids);assert np.array_equal(active[ix],ids);mergedPrimary[ix]=high
mergedPrimary.tofile(a.out/'primary.raw')
oldHoldCount=(a.out/'holdout-3.raw').stat().st_size//16
for ext in ['.jobs','.raw']:
 with (a.out/('holdout-3'+ext)).open('ab') as f:f.write((a.work/('target-holdout-3'+ext)).read_bytes())
for x in finalKept:
 x['rawIndex']+=oldHoldCount
baseEv['finalSamples']+=finalKept
baseEv['finalGroups'] += [{'group':q['group'],'n':q['n'],'median':q['median'],'p90':q['p90']} for q in coverage]
baseEv['seamAfter']=seams
baseEv['priorSupplementStages']=baseEv.get('supplementStages',[]);baseEv['supplementStages']=stages
baseEv['supplementReceiptSHA256']=sha(a.work/'supplement-report.json')
(a.out/'holdout-evidence.json').write_bytes(C.enc(baseEv))
for q in baseReport['coverage']:
 k=tuple(q['group'])
 if k in groups:
  c=next(c for c in coverage if tuple(c['group'])==k);q['acceptedCenters']=c['acceptedCenters'];q['passed']=True
 
baseReport['primaryPaths']+=result['primaryPaths'];baseReport['validTexels']=result['newValidTexels']
baseReport['finalSamples']=len(baseEv['finalSamples']);baseReport['median'],baseReport['p90']=metrics(baseEv['finalSamples']);baseReport['evidenceSHA256']=sha(a.out/'holdout-evidence.json')
baseReport['nativeSHA256']={f.name:sha(f)for f in a.out.iterdir()if f.suffix in {'.jobs','.raw','.ids'}}
baseReport['priorSupplementReceiptSHA256']=baseReport.get('supplementReceiptSHA256');baseReport['supplementReceiptSHA256']=sha(a.work/'supplement-report.json');baseReport['baseGuardReceiptSHA256']=pre['baseGuardSHA256'];baseReport['minimumBaseSamplesPerTexel']=baseReport['samplesPerTexel'];baseReport['minimumBaseHoldoutSpp']=baseReport['independentHoldoutSpp'];baseReport['supplementPrimarySpp']=1024;baseReport['supplementHoldoutSpp']=1024;baseReport['supplementAcceptedGroups']=result['acceptedGroups'];baseReport['method']+=' Two isolated ceiling charts independently retraced at 1024 spp; raw-only replacement, all other atlas bytes preserved.'
(a.out/'guard-report.json').write_bytes(C.enc(baseReport))
raw=A.tobytes();f=a.out/'contact-atlas.bin.gz';f.write_bytes(gzip.compress(raw,6,mtime=0))
m.update(sha256=sha(f),rawHash=C.SHA(raw),guardReceiptSHA256=sha(a.out/'guard-report.json'),validTexels=result['newValidTexels']);(a.out/'contact-atlas.json').write_bytes(C.enc(m))
_,_,r=require(a.authored,a.capture,a.charts,a.out)
print('Combined independent original contact guard PASS',r,'target',coverage,flush=True)
(a.out/'independent-contact-receipt.json').write_bytes(C.enc(dict(status='PASS',**r)))
