"""R7 only: physically upgrade previously accepted Moriyama native group10
using exact metric source positions, 1024 spp and two independent 1024 spp
holdout rotations, requiring strict improvement versus actual installed
supplemented YFS3. No other chart changes, no denoise or fake light."""
from pathlib import Path
import numpy as np,json,struct,gzip,hashlib,argparse
import refine_native_walls as F
import supplement_native_walls as S
p=argparse.ArgumentParser();p.add_argument('cmd',choices=['prepare','pack','verify']);p.add_argument('raw',type=Path);p.add_argument('cap',type=Path);p.add_argument('legacy',type=Path);p.add_argument('fine',type=Path);p.add_argument('prior',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
raw,cap,legacy,fine,prior,out=map(Path.resolve,[a.raw,a.cap,a.legacy,a.fine,a.prior,a.out])
l,r,f,b,layout=S.basis(raw,cap,legacy,fine);digest=r['geometryDigest'];assert digest=='ea9afb33245f772fe9ec57d74860df0fbfdcd6fece4d4454e780b202f4c6e2a0'
ps=S.load(prior/'supplement-report.json');prev=prior/'surface-field.bin.gz';assert ps['status']=='PASS' and ps['inputDigest']==digest and ps['canonicalGeometry']==l['canonicalGeometry'] and ps['fineFieldSHA256']==S.SHA(prev) and ps['fineFieldSHA256']=='0d8a86527d2863b76c8bb3bfd16640b0946688f13ab38f6711f159dc087db98e';assert ps['originalAcceptedGroupsUnchanged']
V=F.geom(raw);ids,CA,CS,CC=F.coarse(legacy/'surface-field.bin.gz',V);N,E,A=F.read_yfs3(prev);assert N==len(V) and np.array_equal(E[:,0],ids);before=[A[y:y+s,x:x+s].copy()for _,x,y,s in E];g=next(x for x in layout['groups']if x['id']==10)
assert g['id']in f['acceptedGroups'] and g['triIds']==[195125,195126] and g['size']==65 and any('Moriyama' in x for x in g['anchors'])
assert all(int(ids[row])==old and len(before[row])==65 for row,old in zip(g['rows'],g['triIds']))
oldToMixed=np.cumsum(V['flag'][:,0]!=-1)-1;assert all(int(oldToMixed[old])==mixed and V['flag'][old,0]==0 for old,mixed in zip(g['triIds'],g['mixedIds']))
visibility=np.fromfile(fine/'visibility.raw','u1');assert visibility[g['visOffset']:g['visOffset']+g['visCount']].any()
P,H,work=S.make_jobs(V,g,771829);assert len(P)==g['primaryJobs'];rec={'inputDigest':digest,'canonicalGeometry':l['canonicalGeometry'],'sourceSceneSHA256':S.SHA(raw/'scene.bin.gz'),'oldActualYFS3SHA256':S.SHA(prev),'oldSupplementReceiptSHA256':S.SHA(prior/'supplement-report.json'),'oldFineReceiptSHA256':S.SHA(fine/'independent-receipt.json'),'nativeBinarySHA256':f['nativeBinarySHA256'],'group':10,'triIds':g['triIds'],'size':g['size'],'work':work,'primary':{'samples':1024,'phase':827191,'jobs':len(P)},'holdout':{'samplesPerPhase':1024,'phases':[1409201,1627711],'jobs':len(H)},'scope':'Exact retained native Moriyama group10 only; current prior YFS3 incl accepted Hoshino supplement preserved. Independent points and angular phases, no smoothing.'}
if a.cmd=='prepare':
 out.mkdir(exist_ok=False);P.tofile(out/'primary.jobs');H.tofile(out/'holdout.jobs');rec['jobSHA256']={x:S.SHA(out/x)for x in ('primary.jobs','holdout.jobs')};(out/'jobs.json').write_text(S.enc(rec));print('prepared',len(P),len(H),rec['primary'],rec['holdout']);raise SystemExit
oldrec=S.load(out/'jobs.json');rec['jobSHA256']={x:S.SHA(out/x)for x in ('primary.jobs','holdout.jobs')};assert rec==oldrec
assert np.array_equal(P,np.fromfile(out/'primary.jobs',F.JOB)) and np.array_equal(H,np.fromfile(out/'holdout.jobs',F.JOB))
R=np.fromfile(out/'primary.raw','<f4').reshape(-1,4);T0=np.fromfile(out/'holdout-a.raw','<f4').reshape(-1,4);T1=np.fromfile(out/'holdout-b.raw','<f4').reshape(-1,4);assert len(R)==len(P) and len(T0)==len(T1)==len(H) and all(np.isfinite(q).all() and (q>=0).all()for q in (R,T0,T1));T=(T0+T1)*.5
s=g['size'];iy,ix,u,v=F.grid(s);n=len(u);physical=[];samples=[];rr=[]
for w in work:
 row,old,mixed=w['row'],w['old'],w['mixed'];offset=w['primaryOffset'];P0=V['p'][old].astype(float);assert w['primaryCount']==n;physical.append(np.rint((P0[0]+u[:,None]*(P0[1]-P0[0])+v[:,None]*(P0[2]-P0[0]))/.00005).astype('i8'));samples.append(R[offset:offset+n,:3]);rr.append(row)
pp=np.concatenate(physical);m=np.concatenate(samples).astype(float);_,inv,cnt=np.unique(pp,axis=0,return_inverse=True,return_counts=True);sums=np.zeros((len(cnt),3));np.add.at(sums,inv,m);m=(sums/cnt[:,None])[inv];after=[x.copy()for x in before];newcharts={row:F.chart_from_samples(s,m[i*n:(i+1)*n])for i,row in enumerate(rr)}
err0=[];err1=[];abs0=[];abs1=[];pherr=[]
for w in work:
 row=w['row'];off=w['holdOffset'];k=w['holdCount'];hu,hv=H['u'][off:off+k],H['v'][off:off+k];act=T[off:off+k,:3];old=F.interp(before[row],hu,hv);new=F.interp(newcharts[row],hu,hv);err0.extend(F.metric(old,act)[2]);err1.extend(F.metric(new,act)[2]);abs0.extend(np.abs((old-act)@F.LUMA));abs1.extend(np.abs((new-act)@F.LUMA));pherr.extend(F.metric(T0[off:off+k,:3],T1[off:off+k,:3])[2])
m0,p0=float(np.median(err0)),float(np.quantile(err0,.9));m1,p1=float(np.median(err1)),float(np.quantile(err1,.9));seam,checks=F.seam_error(V,work,newcharts);passed=seam<=.003 and m1<=.18 and p1<=.45 and m1<=m0+.01 and p1<=p0+.02 and (m1<=m0*.9 or p1<=p0*.9)
proof={**rec,'status':'PASS'if passed else'REJECT_KEEP_PREVIOUS','holdouts':len(err1),'primaryPaths':len(P)*1024,'holdoutPaths':len(H)*2048,'previousMedian':m0,'previousP90':p0,'newMedian':m1,'newP90':p1,'previousAbsMedian':float(np.median(abs0)),'previousAbsP90':float(np.quantile(abs0,.9)),'newAbsMedian':float(np.median(abs1)),'newAbsP90':float(np.quantile(abs1,.9)),'independentHoldoutInterphaseMedian':float(np.median(pherr)),'independentHoldoutInterphaseP90':float(np.quantile(pherr,.9)),'weldedPoints':int((cnt>1).sum()),'seamRelativeMax':seam,'seamSamples':checks,'thresholds':{'median':.18,'p90':.45,'seam':.003,'relativeDenominatorFloor':.025,'mustImproveEither10percent':True},'rawSHA256':{z:S.SHA(out/z)for z in ('primary.raw','holdout-a.raw','holdout-b.raw')}}
fout=out/'surface-field.bin.gz'
if passed:
 for row,q in newcharts.items():after[row]=q
 EN,AT=F.pack_atlas(ids,after);payload=gzip.compress(struct.pack('<5I',F.MAGIC3,N,len(ids),AT.shape[1],AT.shape[0])+EN.tobytes()+AT.tobytes(),compresslevel=6,mtime=0)
 if a.cmd=='pack':fout.write_bytes(payload)
 assert fout.read_bytes()==payload;NN,EE,AA=F.read_yfs3(fout);assert NN==N and np.array_equal(EE[:,0],ids);changed=[]
 for i,(_,x,y,z) in enumerate(EE):
  got=AA[y:y+z,x:x+z];assert np.array_equal(got,after[i])
  if not np.array_equal(got,before[i]):changed.append(int(ids[i]))
 assert changed==g['triIds'];proof.update(fineFieldSHA256=S.SHA(fout),changedTriangleIds=changed,unchangedChartInteriors=len(ids)-2,preservedOtherCharts=True)
dest=out/'moriyama-refinement-report.json'
if a.cmd=='pack':dest.write_text(S.enc(proof))
else:assert proof==S.load(dest)
print(json.dumps({k:v for k,v in proof.items()if k not in ('work','rawSHA256','jobSHA256')},indent=2))
