#!/usr/bin/env python3
"""Read-only independent final physical native-wall verification. Reconstruct actual shipped
FP16 texels from traced native jobs/raw results, independent measured holdout interpolation,
source plane/side/addressing, exact coarse fallback and chart bounds. Does not trust claimed pass.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,struct,sys
import numpy as np
import refine_native_walls as F

def check(raw,cap,legacy,out):
 raw,cap,legacy,out=map(Path,[raw,cap,legacy,out]);ship=out/'shipping-legacy';r=F.load(out/'native-wall-report.json');layout=F.load(out/'layout.json');l=F.load(cap/'optical-lock.json');c=F.load(cap/'capture-report.json');orig=F.load(legacy/'legacy-field-report.json');new=F.load(ship/'legacy-field-report.json')
 assert r['status']=='PASS' and r['canonicalGeometry']==layout['canonicalGeometry']==l['canonicalGeometry']==c['canonicalGeometry'] and r['inputDigest']==layout['inputDigest']==orig['inputDigest']==new['inputDigest']==c['geometryDigest']
 assert F.sha(raw/'scene.bin.gz')==r['sourceSceneSHA256']==layout['geometrySHA256'] and F.sha(legacy/'surface-field.bin.gz')==r['coarseFieldSHA256']==layout['baseFieldSHA256'] and F.sha(legacy/'legacy-field-report.json')==r['coarseReportSHA256']
 assert F.sha(ship/'surface-field.bin.gz')==r['fieldSHA256']==new['hashes']['surface-field.bin.gz'] and F.sha(out/'native-wall-report.json')==new['fineWallAtlas']['reportSHA256']==F.sha(ship/'native-wall-report.json')
 for n,h in r['nativeJobsSHA256'].items():assert F.sha(out/n)==h,n
 for n in ['light.bin.gz','leaf-back.bin.gz','receiver-seam-audit.json']:assert F.sha(legacy/n)==F.sha(ship/n),n
 V=F.geom(raw);ids,coarse,S,C=F.coarse(legacy/'surface-field.bin.gz',V);N,E,A=F.read_yfs3(ship/'surface-field.bin.gz');assert N==len(V) and np.array_equal(E[:,0],ids)
 prepared,visibilityJobs,_,_,_,_,_=F.prepare(raw,legacy/'surface-field.bin.gz');assert prepared['groups']==layout['groups'] and visibilityJobs.tobytes()==(out/'visibility.jobs').read_bytes()
 vis=np.fromfile(out/'visibility.raw','u1');assert len(vis)==len(visibilityJobs) and np.all(vis<=1)
 P=np.fromfile(out/'primary.jobs',F.JOB);H=np.fromfile(out/'holdout.jobs',F.JOB);R=np.fromfile(out/'primary.raw','<f4').reshape(-1,4);T=np.fromfile(out/'holdout.raw','<f4').reshape(-1,4);assert len(P)==len(R) and len(H)==len(T) and len(P)*r['primarySPP']==r['primaryPaths'] and len(H)*r['holdoutSPP']==r['holdoutPaths'] and r['primarySPP']>=96 and r['holdoutSPP']>=256
 assert np.isfinite(R).all() and np.isfinite(T).all() and (R>=0).all() and (T>=0).all();assert (P['side']==1).all() and (H['side']==1).all()
 by={g['id']:g for g in layout['groups']};work=r['work'];oldToMixed=np.cumsum(V['flag'][:,0]!=-1)-1;cov={z['group']:z for z in r['coverage']};accepted=set(r['acceptedGroups']);assert accepted and set(cov)==set(w['group']for w in work) and len(set(w['row']for w in work))==len(work)
 used=set();primaryRanges=[];holdRanges=[];allErrors=[]
 for g in accepted:
  q=by[g];ws=sorted([w for w in work if w['group']==g],key=lambda w:q['rows'].index(w['row']));s=q['size'];iy,ix,u,v=F.grid(s);n=len(u);phys=[];measure=[];atlas={};error0=[];error1=[];assert vis[q['visOffset']:q['visOffset']+q['visCount']].any()
  for w in ws:
   old,row,mixed=w['old'],w['row'],w['mixed'];assert ids[row]==old and oldToMixed[old]==mixed and V['flag'][old,0]==0 and w['S']==s and w['primaryCount']==n and w['holdCount']>=32
   p=V['p'][old].astype(float);assert np.max(np.linalg.norm(p-np.roll(p,1,axis=0),axis=1))/(s-1)<=.1000001
   a,b=w['primaryOffset'],w['holdOffset'];assert P[a:a+n].tobytes()==F.job(mixed,u,v).tobytes();phys.append(np.rint((p[0]+u[:,None]*(p[1]-p[0])+v[:,None]*(p[2]-p[0]))/.00005).astype('i8'));measure.append(R[a:a+n,:3]);primaryRanges.append((a,a+n));holdRanges.append((b,b+w['holdCount']));
   assert np.all(H['id'][b:b+w['holdCount']]==mixed) and np.all(H['u'][b:b+w['holdCount']]>=0) and np.all(H['v'][b:b+w['holdCount']]>=0) and np.all(H['u'][b:b+w['holdCount']]+H['v'][b:b+w['holdCount']]<=1.000001)
  pp=np.concatenate(phys);m=np.concatenate(measure).astype(float);_,inv,cnt=np.unique(pp,axis=0,return_inverse=True,return_counts=True);total=np.zeros((len(cnt),3));np.add.at(total,inv,m);m=(total/cnt[:,None])[inv]
  for k,w in enumerate(ws):
   row=w['row'];id,x,y,z=E[row];assert z==s and id==w['old'];atlas[row]=A[y:y+s,x:x+s];expected=F.chart_from_samples(s,m[k*n:(k+1)*n]);assert np.array_equal(atlas[row],expected),'shipped physical sample/padding mismatch';used.add(row)
   j=w['holdOffset'];h=w['holdCount'];hu,hv=H['u'][j:j+h],H['v'][j:j+h];truth=T[j:j+h,:3];old=F.interp(F.oldchart(coarse,row,S,C),hu,hv);new=F.interp(atlas[row],hu,hv);error0.extend(F.metric(old,truth)[2]);error1.extend(F.metric(new,truth)[2]);
  # Independent final exact fp16 proof, no pass solely from reported aggregate.
  m0,p0=float(np.median(error0)),float(np.quantile(error0,.9));m1,p1=float(np.median(error1)),float(np.quantile(error1,.9));seam,seam_n=F.seam_error(V,ws,atlas);q=cov[g]
  assert q['accepted'] and len(error1)==q['heldoutCount'] and max(abs(m0-q['oldMedian']),abs(p0-q['oldP90']),abs(m1-q['newMedian']),abs(p1-q['newP90']),abs(seam-q['seamRelativeMax']))<1e-8 and seam_n==q['seamSamples']
  assert m1<=.18 and p1<=.45 and m1<=m0+.01 and p1<=p0+.02 and (m1<=m0*.9 or p1<=p0*.9) and seam<=.003;allErrors.extend(error1)
 for i,(id,x,y,z) in enumerate(E):
  if i not in used:assert z==14 and np.array_equal(A[y:y+z,x:x+z],F.oldchart(coarse,i,S,C)),'coarse fallback altered'
 assert len(used)==r['acceptedTriangleCount'] and len(ids)-len(used)==r['exactCoarseFallbackCount'] and len(accepted)==len([z for z in cov.values() if z['accepted']])
 print('Independent actual fine-wall PASS',len(accepted),'groups,',len(used),'triangles,',len(allErrors),'holdouts, median',float(np.median(allErrors)),'P90',float(np.quantile(allErrors,.9)))
 return {'status':'PASS','inputDigest':r['inputDigest'],'fineFieldSHA256':r['fieldSHA256'],'acceptedGroups':len(accepted),'acceptedTriangles':len(used),'exactCoarseFallback':len(ids)-len(used),'heldouts':len(allErrors),'median':float(np.median(allErrors)),'p90':float(np.quantile(allErrors,.9))}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('cap',type=Path);p.add_argument('baseLegacy',type=Path);p.add_argument('fineWork',type=Path);p.add_argument('--receipt',type=Path);a=p.parse_args();r=check(a.raw,a.cap,a.baseLegacy,a.fineWork);ifout=a.receipt
 if ifout:assert not ifout.exists();ifout.write_text(F.enc(r))
