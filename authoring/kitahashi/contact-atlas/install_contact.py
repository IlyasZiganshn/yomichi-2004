"""Strict independent contact atlas installer. Verifies actual raw sources,
actual native job outputs, final FP16 interpolation and per-chart gates."""
from pathlib import Path
import argparse,json,gzip,shutil
from collections import defaultdict
import numpy as np
import chart_common as C
from chart_bake import verify_source,footprint,ys,MED,P90,MIN_HOLD,L,sha
from geometry_lock import optical_lock
def require(D,cap,P,O):
 lay=json.loads((P/'chart-layout.json').read_text());lock,r,_=verify_source(D,P,cap,lay)
 m=json.loads((O/'contact-atlas.json').read_text());report=json.loads((O/'guard-report.json').read_text());ev=json.loads((O/'holdout-evidence.json').read_text())
 assert m['canonicalGeometry']==report['canonicalGeometry']==lock['canonicalGeometry'] and m['inputDigest']==report['inputDigest']==r['geometryDigest']
 assert m['entries']==lay['entries'] and m['chartReceiptSHA256']==report['chartReceiptSHA256']==sha(P/'chart-layout.json')
 assert m['guardReceiptSHA256']==sha(O/'guard-report.json') and report['evidenceSHA256']==sha(O/'holdout-evidence.json')
 assert report['thresholds']=={'median':MED,'p90':P90,'min':MIN_HOLD} and report['samplesPerTexel']>=64 and report['independentHoldoutSpp']>=192
 for f,h in report['nativeSHA256'].items():assert sha(O/f)==h
 raw=gzip.decompress((O/m['bin']).read_bytes());assert sha(O/m['bin'])==m['sha256'] and C.SHA(raw)==m['rawHash']
 W,H=m['width'],m['height'];assert (W,H)==(lay['width'],lay['height']) and len(raw)==W*H*16<=32*1024*1024
 A=np.frombuffer(raw,'<f2').reshape(2,H,W,4);assert np.isfinite(A).all() and (A>=0).all() and np.isin(A[...,3],[0,1]).all() and np.all(A[A[...,3]==0]==0)
 good=A[...,3]==1;assert good.sum()==m['validTexels']==report['validTexels']>0
 tex=np.fromfile(P/'texel-map.bin','<i4').reshape(2,H,W);active=np.fromfile(O/'active.ids','<i4');jobs=np.fromfile(P/'texel-jobs.bin',C.JOB)
 primary=np.fromfile(O/'primary.raw','<f4').reshape(-1,4);assert len(active)==len(primary) and np.array_equal(np.unique(active),active) and active.min()>=0 and active.max()<len(jobs)
 assert (O/'primary.jobs').read_bytes()==jobs[active].tobytes()
 full=np.zeros((len(jobs),4),'<f2');full[active]=primary.astype('<f2');assert np.all(tex[good]>=0) and np.array_equal(A[good],full[tex[good]])
 by={tuple(q['group']):q for q in report['coverage']};groups={tuple(q['group'])for q in ev['finalGroups']};assert groups
 visibility=np.fromfile(O/'visibility.raw','u1');visBy={}
 for g in lay['visibilityGroups']:visBy[(g['chart'],g['side'])]=int(visibility[g['offset']:g['offset']+g['count']].sum())
 coverage=np.zeros_like(good)
 for q in lay['charts']:
  y,x=ys(q)
  for side in q['sides']:
   key=(q['id'],side);assert key in by;ct=int(good[side,y,x].sum());assert ct==by[key]['acceptedCenters'];assert (ct==0) if key not in groups else visBy[key]>0
   coverage[side,y,x]=True
 assert not np.any(good&~coverage)
 native=np.fromfile(O/'holdout-3.raw','<f4').reshape(-1,4);holdjobs=np.fromfile(O/'holdout-3.jobs',C.JOB);assert len(native)==len(holdjobs)
 values=defaultdict(list);picked=set()
 for x in ev['finalSamples']:
  key=(x['chart'],x['side']);assert key in groups
  i=x['rawIndex'];assert i not in picked;picked.add(i);assert 0<=i<len(native)
  j=holdjobs[i];want=np.array([(x['p'],x['ng'],x['ns'],x['face'])],C.JOB)[0];assert j.tobytes()==want.tobytes()
  f=footprint(lay['charts'][key[0]],key[1],x['p'],tex);ids,w,loc=f
  assert np.array_equal(loc,np.array(x['texels'])) and np.max(abs(w-x['weights']))<1e-10 and np.array_equal(ids,np.array(x['ids']))
  pred=np.asarray(w)@A[tuple(loc.T)].astype(float);assert abs(pred[3]-1)<1e-7
  actual=native[i,:3].astype(float);assert np.max(abs(actual-x['measuredRGB']))<1e-7
  rel=float(abs((pred[:3]-actual)@L)/max(.025,abs(actual@L)));assert abs(rel-x['relativeLumaError'])<1e-7
  values[key].append(rel)
 assert set(values)==groups
 for k,v in values.items():assert len(v)>=MIN_HOLD and np.median(v)<=MED and np.quantile(v,.9)<=P90
 for e in ev['seamAfter']['checks']:
  a,b=e['charts'];p=e['p'];side=e['side'];f=footprint(lay['charts'][a],side,p,tex);g=footprint(lay['charts'][b],side,p,tex)
  u=f[1]@A[tuple(f[2].T)].astype(float);v=g[1]@A[tuple(g[2].T)].astype(float);assert np.max(abs(u-v))<=1e-7
 flat=sum(values.values(),[]);assert len(flat)==report['finalSamples'] and abs(np.median(flat)-report['median'])<1e-7 and abs(np.quantile(flat,.9)-report['p90'])<1e-7
 return m,lock,{'validTexels':int(good.sum()),'acceptedChartSides':len(values),'heldouts':len(flat),'median':float(np.median(flat)),'p90':float(np.quantile(flat,.9)),'nativeInputDigest':m['inputDigest']}
def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('capture',type=Path);p.add_argument('charts',type=Path);p.add_argument('baked',type=Path);p.add_argument('stage',type=Path);p.add_argument('--install',action='store_true');a=p.parse_args()
 D,cap,P,O,S=[x.resolve()for x in (a.authored,a.capture,a.charts,a.baked,a.stage)];m,lock,r=require(D,cap,P,O)
 if optical_lock(S)['canonicalGeometry']!=lock['canonicalGeometry']:
  from verify_cook import check
  check(D,S,lock)
 doc=json.loads((S/'imports/placements.json').read_text());rows={x['id']:x for x in doc['models']}
 for e in m['entries']:
  row=rows[e['modelId']];assert (row.get('adaptedSourceSha256')or row.get('sourceSha256')or sha(S/'imports'/row['url']))==e['adaptedSourceSha256']
 assert json.loads((S/'imports/irradiance.json').read_text())['inputDigest']==m['inputDigest'],'Install current core field before contact atlas'
 print('Independent actual contact gate PASS',r)
 if a.install:
  assert S!=D and 'v5-'not in S.name and 'surfaceGI'not in doc,'frozen/source stage forbidden'
  for n in [m['bin'],'contact-atlas.json']:
   dest=S/'imports'/n;t=dest.with_suffix(dest.suffix+'.tmp');shutil.copyfile(O/n,t);t.replace(dest)
  doc['contactAtlas']={'url':'contact-atlas.json','sha256':sha(O/'contact-atlas.json')};d=S/'imports/placements.json';t=d.with_suffix('.json.tmp');t.write_bytes(C.enc(doc));t.replace(d)
  print('Staged actual source-matched contact field on',S)
if __name__=='__main__':main()
