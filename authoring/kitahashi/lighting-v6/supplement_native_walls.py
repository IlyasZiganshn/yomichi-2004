#!/usr/bin/env python3
"""Targeted extra physical native-wall measurements on exact already-passed day BVH.
No geometry/material/runtime shader replacement. Only accepted group chart interiors and
padding change. Original accepted + unrelated coarse charts byte-identical. Native trace
and independent FP16 heldouts are mandatory; original and supplemental receipts distinct.
"""
import argparse,math,sys,struct,gzip,json,hashlib,shutil
from pathlib import Path
import numpy as np
import refine_native_walls as F
SHA=F.sha;load=F.load;enc=F.enc
PRIMARY_SPP=512;HOLDOUT_SPP=1024;PRIMARY_PHASE=823457;HOLDOUT_PHASE=1597531;HOLDOUT_SEED=436819

def basis(raw,cap,legacy,fine):
 l=load(cap/'optical-lock.json');r=load(cap/'capture-report.json');f=load(fine/'native-wall-report.json');b=load(fine/'independent-receipt.json');q=load(fine/'layout.json');assert l['canonicalGeometry']==r['canonicalGeometry']==f['canonicalGeometry']==q['canonicalGeometry'];assert r['geometryDigest']==f['inputDigest']==b['inputDigest']==q['inputDigest'];assert SHA(raw/'scene.bin.gz')==f['sourceSceneSHA256']==q['geometrySHA256'];assert SHA(legacy/'surface-field.bin.gz')==f['coarseFieldSHA256']==q['baseFieldSHA256'];assert f['fieldSHA256']==b['fineFieldSHA256']==SHA(fine/'shipping-legacy/surface-field.bin.gz') and b['status']=='PASS';assert SHA(fine/'visibility.raw')==f['nativeJobsSHA256']['visibility.raw'];return l,r,f,b,q

def make_jobs(V,g,seedOffset=0):
 S=g['size'];iy,ix,u,v=F.grid(S);P=[];H=[];work=[]
 for row,old,mixed in zip(g['rows'],g['triIds'],g['mixedIds']):
  rng=np.random.default_rng(old+HOLDOUT_SEED+seedOffset);a=rng.random((160,2));flip=a.sum(1)>1;a[flip]=1-a[flip];t=(np.arange(9)+.5)/9;hu=np.r_[a[:,0],t,np.zeros(len(t)),t];hv=np.r_[a[:,1],np.zeros(len(t)),t,1-t];p=F.job(mixed,u,v);h=F.job(mixed,hu,hv);work.append({'row':row,'old':old,'mixed':mixed,'size':S,'primaryOffset':sum(map(len,P)),'primaryCount':len(p),'holdOffset':sum(map(len,H)),'holdCount':len(h)});P.append(p);H.append(h)
 return np.concatenate(P),np.concatenate(H),work

def prepare(raw,cap,legacy,fine,out,groups,primarySPP=PRIMARY_SPP,holdoutSPP=HOLDOUT_SPP,phaseOffset=0):
 _,r,f,b,q=basis(raw,cap,legacy,fine);V=F.geom(raw);oldToMixed=np.cumsum(V['flag'][:,0]!=-1)-1;visibility=np.fromfile(fine/'visibility.raw','u1');Vids,A,S,C=F.coarse(legacy/'surface-field.bin.gz',V);out.mkdir(exist_ok=False);gg=[]
 for n in groups:
  g=next(x for x in q['groups']if x['id']==n);assert n not in f['acceptedGroups'] and g['anchors'] and any('Hoshino' in x for x in g['anchors']);assert visibility[g['visOffset']:g['visOffset']+g['visCount']].any();assert all(oldToMixed[old]==mixed and Vids[row]==old and V['flag'][old,0]==0 for row,old,mixed in zip(g['rows'],g['triIds'],g['mixedIds']));P,H,w=make_jobs(V,g,phaseOffset);assert len(P)==g['primaryJobs'];d=out/f'group-{n}';d.mkdir();P.tofile(d/'primary.jobs');H.tofile(d/'holdout.jobs');gg.append({'group':n,'triIds':g['triIds'],'work':w,'size':g['size'],'metricPitchM':g['metricPitchMeters'],'primaryJobs':len(P),'holdoutJobs':len(H),'primarySPP':primarySPP,'holdoutSPP':holdoutSPP,'primaryPhase':PRIMARY_PHASE+n*101+phaseOffset,'holdoutPhase':HOLDOUT_PHASE+n*103+phaseOffset,'holdoutSeedOffset':phaseOffset,'jobsSHA256':{f:SHA(d/f)for f in ['primary.jobs','holdout.jobs']}})
 rec={'status':'JOBS_READY','inputDigest':r['geometryDigest'],'canonicalGeometry':r['canonicalGeometry'],'oldFineSHA256':f['fieldSHA256'],'baseCoarseSHA256':f['coarseFieldSHA256'],'oldFineReceiptSHA256':SHA(fine/'independent-receipt.json'),'nativeBinarySHA256':f['nativeBinarySHA256'],'groups':gg};(out/'jobs.json').write_text(enc(rec));print('Targeted source groups',[(g['group'],g['triIds'],g['primaryJobs']*primarySPP,g['holdoutJobs']*holdoutSPP)for g in gg]);return rec

def measure(V,ids,coarseA,Cs,Cc,g,work,P,H,R,T):
 s=g['size'];iy,ix,u,v=F.grid(s);n=len(u);phys=[];meas=[];rr=[];err0=[];err1=[];abs0=[];abs1=[]
 for w in work:
  row,old,mixed=w['row'],w['old'],w['mixed'];assert ids[row]==old and w['size']==s and w['primaryCount']==n and w['holdCount']>=160 and V['flag'][old,0]==0; a=w['primaryOffset'];b=w['holdOffset'];h=w['holdCount'];assert P[a:a+n].tobytes()==F.job(mixed,u,v).tobytes();assert np.all(H['id'][b:b+h]==mixed)and np.all(H['side'][b:b+h]==1)and np.all(H['u'][b:b+h]>=0)and np.all(H['v'][b:b+h]>=0)and np.all(H['u'][b:b+h]+H['v'][b:b+h]<=1.000001);p=V['p'][old].astype(float);phys.append(np.rint((p[0]+u[:,None]*(p[1]-p[0])+v[:,None]*(p[2]-p[0]))/.00005).astype('i8'));meas.append(R[a:a+n,:3]);rr.append(row)
 pp=np.concatenate(phys);m=np.concatenate(meas).astype(float);_,inv,cnt=np.unique(pp,axis=0,return_inverse=True,return_counts=True);sums=np.zeros((len(cnt),3));np.add.at(sums,inv,m);m=(sums/cnt[:,None])[inv];atlas={row:F.chart_from_samples(s,m[i*n:(i+1)*n])for i,row in enumerate(rr)}
 for w in work:
  row=w['row'];b=w['holdOffset'];h=w['holdCount'];hu,hv=H['u'][b:b+h],H['v'][b:b+h];actual=T[b:b+h,:3];old=F.interp(F.oldchart(coarseA,row,Cs,Cc),hu,hv);new=F.interp(atlas[row],hu,hv);err0.extend(F.metric(old,actual)[2]);err1.extend(F.metric(new,actual)[2]);abs0.extend(np.abs((old-actual)@F.LUMA));abs1.extend(np.abs((new-actual)@F.LUMA))
 m0,p0=float(np.median(err0)),float(np.quantile(err0,.9));m1,p1=float(np.median(err1)),float(np.quantile(err1,.9));seam,checks=F.seam_error(V,work,atlas);passed=seam<=.003 and m1<=.18 and p1<=.45 and m1<=m0+.01 and p1<=p0+.02 and (m1<=m0*.9 or p1<=p0*.9)
 proof={'group':g['group'],'triIds':g['triIds'],'size':s,'metricPitchM':g['metricPitchM'],'primarySPP':g['primarySPP'],'holdoutSPP':g['holdoutSPP'],'primaryPaths':len(P)*g['primarySPP'],'holdoutPaths':len(H)*g['holdoutSPP'],'holdouts':len(err1),'oldMedian':m0,'oldP90':p0,'newMedian':m1,'newP90':p1,'oldAbsoluteMedian':float(np.median(abs0)),'newAbsoluteMedian':float(np.median(abs1)),'oldAbsoluteP90':float(np.quantile(abs0,.9)),'newAbsoluteP90':float(np.quantile(abs1,.9)),'sameWorldWeldedPoints':int((cnt>1).sum()),'seamRelativeMax':seam,'seamSamples':checks,'accepted':bool(passed)}
 return atlas,proof

def evaluate(raw,cap,legacy,fine,out,writing):
 _,r,f,b,layout=basis(raw,cap,legacy,fine);V=F.geom(raw);ids,coarseA,CS,CC=F.coarse(legacy/'surface-field.bin.gz',V);N,E,A=F.read_yfs3(fine/'shipping-legacy/surface-field.bin.gz');assert N==len(V) and np.array_equal(E[:,0],ids);before=[A[y:y+s,x:x+s].copy()for _,x,y,s in E];after=[x.copy()for x in before];J=load(out/'jobs.json');assert J['inputDigest']==r['geometryDigest'] and J['oldFineSHA256']==f['fieldSHA256'];cov=[];accepted=[];hashes={}
 for g in J['groups']:
  n=g['group'];d=out/f'group-{n}';lg=next(x for x in layout['groups']if x['id']==n);seedOffset=g.get('holdoutSeedOffset',0);wantP,wantH,work=make_jobs(V,lg,seedOffset);assert work==g['work'] and lg['triIds']==g['triIds'] and lg['size']==g['size'] and lg['metricPitchMeters']==g['metricPitchM'];assert g['primarySPP'] in (512,1024) and g['holdoutSPP']==1024 and isinstance(seedOffset,int) and 0<=seedOffset<10000000 and g['primaryPhase']==PRIMARY_PHASE+n*101+seedOffset and g['holdoutPhase']==HOLDOUT_PHASE+n*103+seedOffset
  for name,h in g['jobsSHA256'].items():assert SHA(d/name)==h
  P=np.fromfile(d/'primary.jobs',F.JOB);H=np.fromfile(d/'holdout.jobs',F.JOB);R=np.fromfile(d/'primary.raw','<f4').reshape(-1,4);T=np.fromfile(d/'holdout.raw','<f4').reshape(-1,4);assert np.array_equal(P,wantP)and np.array_equal(H,wantH)and len(P)==len(R)and len(H)==len(T) and np.isfinite(R).all()and np.isfinite(T).all()and (R>=0).all()and (T>=0).all();atlas,proof=measure(V,ids,coarseA,CS,CC,g,work,P,H,R,T);proof['rawSHA256']={name:SHA(d/name)for name in ['primary.raw','holdout.raw']};hashes[str(n)]=proof['rawSHA256'];cov.append(proof)
  if proof['accepted']:
   for row,a in atlas.items():assert len(before[row])==14;after[row]=a
   accepted.append(n)
 report={'status':'PASS' if accepted else 'REJECT_ALL','inputDigest':r['geometryDigest'],'canonicalGeometry':r['canonicalGeometry'],'sourceSceneSHA256':SHA(raw/'scene.bin.gz'),'oldFineSHA256':f['fieldSHA256'],'oldFineReceiptSHA256':SHA(fine/'independent-receipt.json'),'jobsReceiptSHA256':SHA(out/'jobs.json'),'nativeBinarySHA256':J['nativeBinarySHA256'],'oldAcceptedGroups':f['acceptedGroups'],'supplementAcceptedGroups':accepted,'coverage':cov,'thresholds':{'median':.18,'p90':.45,'seamMax':.003,'relativeDenominatorFloor':.025}}
 print('Measured targeted groups',json.dumps(cov,indent=1),flush=True)
 if accepted:
  EN,AT=F.pack_atlas(ids,after);result=out/'surface-field.bin.gz'
  if writing:result.write_bytes(gzip.compress(struct.pack('<5I',F.MAGIC3,N,len(ids),AT.shape[1],AT.shape[0])+EN.tobytes()+AT.tobytes(),compresslevel=6,mtime=0))
  NN,EE,AA=F.read_yfs3(result);assert NN==N and np.array_equal(EE[:,0],ids)
  changed=set();exact=0
  for i,(_,x,y,s)in enumerate(EE):
   got=AA[y:y+s,x:x+s];assert np.array_equal(got,after[i]);
   if not np.array_equal(got,before[i]):changed.add(int(ids[i]))
   else:exact+=1
  expected={t for q in cov if q['accepted']for t in q['triIds']};assert changed==expected and exact==len(ids)-len(expected);report.update({'fineFieldSHA256':SHA(result),'atlasWidth':AT.shape[1],'atlasHeight':AT.shape[0],'changedTriangleIds':sorted(changed),'unchangedChartInteriors':exact,'originalAcceptedGroupsUnchanged':True})
 dest=out/'supplement-report.json'
 if writing:dest.write_text(enc(report))
 else:assert report==load(dest),'independent exact report mismatch'
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('cmd',choices=['prepare','pack','verify']);p.add_argument('raw',type=Path);p.add_argument('cap',type=Path);p.add_argument('legacy',type=Path);p.add_argument('fine',type=Path);p.add_argument('out',type=Path);p.add_argument('--groups',default='1,2');p.add_argument('--old-triangle-groups',help='Exact retained IDs, e.g. 13700,13701;13754,13755;13690,13691; derive current layout group ids');p.add_argument('--primary-spp',type=int,choices=[512,1024],default=512);p.add_argument('--phase-offset',type=int,default=0,help='Use new deterministic angular scramble and independent holdout positions when escalating SPP');a=p.parse_args()
 if a.cmd=='prepare':
  groups=list(map(int,a.groups.split(',')));assert 0<=a.phase_offset<10000000
  if a.old_triangle_groups:
   expected=[set(map(int,x.split(',')))for x in a.old_triangle_groups.split(';')];L=load(a.fine/'layout.json')['groups'];groups=[]
   for target in expected:
    matches=[g['id']for g in L if set(g['triIds'])==target];assert len(matches)==1,('requested exact source wall ids absent/ambiguous in current fine layout',target);groups.append(matches[0])
  prepare(a.raw,a.cap,a.legacy,a.fine,a.out,groups,a.primary_spp,HOLDOUT_SPP,a.phase_offset)
 else:evaluate(a.raw,a.cap,a.legacy,a.fine,a.out,a.cmd=='pack')
