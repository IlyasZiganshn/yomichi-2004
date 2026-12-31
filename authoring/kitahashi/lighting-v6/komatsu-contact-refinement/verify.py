"""Independent exact combined atlas check, with actual previously measured photo witness."""
from pathlib import Path
import argparse,gzip,json,sys
import numpy as np
p=argparse.ArgumentParser()
for k in ['source','authored','capture','charts','base','work','combined','witness','out']:p.add_argument(k,type=Path)
a=p.parse_args()
sys.path[:0]=[str(a.source.resolve()/'authoring/kitahashi/contact-atlas'),str(a.source.resolve()/'authoring/kitahashi/native')]
import chart_common as C
from chart_bake import sha,footprint,L,ys
from install_contact import require
assert not a.out.exists()
bm,_,br=require(a.authored,a.capture,a.charts,a.base)
m,_,r=require(a.authored,a.capture,a.charts,a.combined)
pre=json.loads((a.work/'preflight.json').read_text());s=json.loads((a.work/'supplement-report.json').read_text())
assert s['status']=='PASS' and s['acceptedGroups']==[[42,0],[45,0]] and s['primarySpp']==s['holdoutSpp']==1024
assert pre['baseMetaSHA256']==sha(a.base/'contact-atlas.json') and pre['baseRawHash']==bm['rawHash'] and pre['baseGuardSHA256']==sha(a.base/'guard-report.json') and pre['nativeSolverSHA256']==sha(a.base/'chart-samples')
assert pre['nativeSourceSHA256']==sha(a.source/'authoring/kitahashi/contact-atlas/chart_samples.cpp')
assert pre['layoutSHA256']==sha(a.charts/'chart-layout.json') and pre['inputDigest']==r['nativeInputDigest']==br['nativeInputDigest']==s['inputDigest']
for n,h in s['nativeSHA256'].items():assert sha(a.work/n)==h
assert sha(a.work/'supplement-evidence.json')==s['evidenceSHA256']
layout=json.loads((a.charts/'chart-layout.json').read_text());tex=np.fromfile(a.charts/'texel-map.bin','<i4').reshape(2,m['height'],m['width']);jobs=np.fromfile(a.charts/'texel-jobs.bin',C.JOB)
ids=np.fromfile(a.work/'target.ids','<i4');mask=np.isin(tex,ids)
want=np.zeros_like(mask)
for i in [42,45]:
 q=layout['charts'][i];yy,xx=ys(q);want[0,yy,xx]=tex[0,yy,xx]>=0
assert np.array_equal(mask,want) and np.array_equal(np.unique(tex[mask]),ids) and mask.sum()==2317 and jobs[ids].tobytes()==(a.work/'primary.jobs').read_bytes()
old=np.frombuffer(gzip.decompress((a.base/bm['bin']).read_bytes()),'<f2').reshape(*tex.shape,4)
new=np.frombuffer(gzip.decompress((a.combined/m['bin']).read_bytes()),'<f2').reshape(*tex.shape,4)
assert np.array_equal(old[~mask].view('u2'),new[~mask].view('u2')) and not old[mask].any()
oldActive=np.fromfile(a.base/'active.ids','<i4');assert (a.base/'active.ids').read_bytes()==(a.combined/'active.ids').read_bytes()
high=np.fromfile(a.work/'primary-a.raw','<f4').reshape(-1,4)
basePrimary=np.fromfile(a.base/'primary.raw','<f4').reshape(-1,4)
mergedPrimary=np.fromfile(a.combined/'primary.raw','<f4').reshape(-1,4)
isin=np.isin(oldActive,ids);assert np.array_equal(basePrimary[~isin].view('u4'),mergedPrimary[~isin].view('u4')) and np.array_equal(mergedPrimary[isin].view('u4'),high.view('u4'))
good=mask&(new[...,3]==1);assert np.array_equal(new[good].view('u2'),high[np.searchsorted(ids,tex[good])].astype('<f2').view('u2'))
for ext in ['.jobs','.raw']:assert (a.combined/('holdout-3'+ext)).read_bytes()==(a.base/('holdout-3'+ext)).read_bytes()+(a.work/('target-holdout-3'+ext)).read_bytes()
assert m['entries']==bm['entries'] and m['chartReceiptSHA256']==bm['chartReceiptSHA256']
# Compare the already-measured ordinary photograph positions; these positions
# were never used for selection or acceptance. Source no normal-map deviation.
w=json.loads(a.witness.read_text());assert w['inputDigest']==r['nativeInputDigest']
faces={t['face']:q for q in layout['charts'] if q['id'] in [42,45] for t in q['triangles']}
rows=[]
for z in w['points']:
 if z.get('mixedFace') not in faces:continue
 assert z['contactAlpha']==0 and z['normalTextureIndex']==-1 and z['actualSunDiskVisibilityA']==z['actualSunDiskVisibilityB']==0
 q=faces[z['mixedFace']];f=footprint(q,0,z['p'],tex)
 assert f is not None;ii,ww,ll=f
 rgbA=ww@new[tuple(ll.T)].astype(float);alpha=float(rgbA[3]);physical=z['actualMeanEoverPiLuma'];fallback=z['fieldLuma'];pred=(1-alpha)*fallback+float(rgbA[:3]@L)
 rows.append({'pixel':z['pixel'],'chart':q['id'],'face':z['mixedFace'],'alpha':alpha,'oldEoverPi':fallback,'newEoverPi':pred,'independentMeanEoverPi':physical,'oldRelativeError':abs(fallback-physical)/max(.025,physical),'newRelativeError':abs(pred-physical)/max(.025,physical)})
assert len(rows)==16
def stats(k):return [float(np.median([x[k]for x in rows])),float(np.quantile([x[k]for x in rows],.9))]
result={'status':'PASS','inputDigest':r['nativeInputDigest'],'baseContact':br,'combinedContact':r,'sourceNativeSolverSHA256':pre['nativeSolverSHA256'],'baseRawHash':bm['rawHash'],'newRawHash':m['rawHash'],'supplementReceiptSHA256':sha(a.work/'supplement-report.json'),'combinedGuardSHA256':sha(a.combined/'guard-report.json'),'allNonTargetTexelsBitExact':int((~mask).sum()),'actualNewTexels':int(good.sum()),'eachNewValueActualNativeFP16':True,'sourceChartEntriesAndLayoutUnchanged':True,'originalNonTargetPrimaryBitExact':True,'oldFinalHoldoutBytesPreserved':True,'witness':{'scope':'16 exact ordinary photo receiver locations, prior independent phase mean; physical irradiance estimate, not rendered RGB or visual acceptance', 'sourceSHA256':sha(a.witness),'fullMeasuredAlpha':sum(x['alpha']>.99999 for x in rows),'oldErrorMedianP90':stats('oldRelativeError'),'newErrorMedianP90':stats('newRelativeError'),'points':rows}}
a.out.write_bytes(C.enc(result));print(json.dumps({k:v for k,v in result.items() if k!='witness'}));print({k:v for k,v in result['witness'].items() if k!='points'})
