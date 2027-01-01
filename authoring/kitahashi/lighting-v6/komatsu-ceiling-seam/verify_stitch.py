"""Independent source/atlas/real-T-junction/holdout/ordinary-photo audit."""
from pathlib import Path
import argparse,gzip,json,sys,hashlib
from collections import defaultdict
import numpy as np
p=argparse.ArgumentParser()
for k in ['source','authored','capture','charts','base','strict','stitched','witness','qa_proof','out']:p.add_argument(k,type=Path)
a=p.parse_args();sys.path[:0]=[str(a.source.resolve()/'authoring/kitahashi/contact-atlas'),str(a.source.resolve()/'authoring/kitahashi/native')]
import chart_common as C
from chart_bake import sha,footprint,L,MED,P90,MIN_HOLD
from install_contact import require
assert not a.out.exists()
bm,_,br=require(a.authored,a.capture,a.charts,a.base);sm,_,sr=require(a.authored,a.capture,a.charts,a.strict)
m=json.loads((a.stitched/'contact-atlas.json').read_text());r=json.loads((a.stitched/'seam-report.json').read_text());ev=json.loads((a.stitched/'seam-evidence.json').read_text());assert r['status']=='PASS' and m['inputDigest']==bm['inputDigest']==sm['inputDigest']==r['inputDigest']
assert m['entries']==bm['entries']==sm['entries'] and m['chartReceiptSHA256']==bm['chartReceiptSHA256']==sm['chartReceiptSHA256']
assert sha(a.stitched/'seam-report.json')==m['guardReceiptSHA256']==m['coplanarSeamReceiptSHA256'] and sha(a.stitched/'seam-evidence.json')==r['evidenceSHA256'] and r['strictIntermediateGuardSHA256']==sha(a.strict/'guard-report.json')
assert r['originalR8MetaSHA256']==sha(a.base/'contact-atlas.json') and r['originalR8RawHash']==bm['rawHash'] and r['strictIntermediateRawHash']==sm['rawHash']
assert r['strictIntermediateMetaSHA256']==sha(a.strict/'contact-atlas.json') and r['strictIntermediateResult']==sr
for n,h in r['nativeSHA256'].items():assert sha(a.stitched/n)==h
lay=json.loads((a.charts/'chart-layout.json').read_text());tex=np.fromfile(a.charts/'texel-map.bin','<i4').reshape(2,m['height'],m['width']);jobs=np.fromfile(a.charts/'texel-jobs.bin',C.JOB)
def readAtlas(path,meta):
 b=path/meta['bin'];raw=gzip.decompress(b.read_bytes());assert sha(b)==meta['sha256'] and C.SHA(raw)==meta['rawHash']
 return np.frombuffer(raw,'<f2').reshape(*tex.shape,4)
B=readAtlas(a.base,bm);S=readAtlas(a.strict,sm);A=readAtlas(a.stitched,m)
assert np.isfinite(A).all() and (A>=0).all() and np.isin(A[...,3],[0,1]).all() and np.all(A[A[...,3]==0]==0) and int((A[...,3]==1).sum())==m['validTexels']
# Independently derive metric grid of actual original physical receiver jobs.
coords={};chartRegion={};mask=np.zeros(tex.shape,bool)
for q in lay['charts'][42:46]:
 ox,oy=q['offset'];gx,gy=q['origin'];w,h=q['size'];i=q['id'];chartRegion[i]=(ox,oy,gx,gy,w,h)
 assert not np.any(mask[0,oy:oy+h,ox:ox+w]);mask[0,oy:oy+h,ox:ox+w]=True
 for y,x in zip(*np.where(tex[0,oy:oy+h,ox:ox+w]>=0)):
  loc=(0,oy+int(y),ox+int(x));key=(gx+int(x),gy+int(y));idx=int(tex[loc]);assert key not in coords
  P=jobs[idx]['p'];assert np.array_equal(P,np.array([.1*(key[1]+.5),2.9799997806549072,-.1*(key[0]+.5)],dtype='<f4'))
  assert np.array_equal(jobs[idx]['ng'],[0,-1,0]) and np.array_equal(jobs[idx]['ns'],[0,-1,0]);coords[key]=(loc,idx,i)
assert len(coords)==r['uniquePhysicalGridCenters']==3220
assert np.array_equal(A[~mask].view('u2'),B[~mask].view('u2')) and int((~mask).sum())==r['allNonTargetTexelsBitExact']
assert np.array_equal(A[B[...,3]==1].view('u2'),B[B[...,3]==1].view('u2')) and int((B[...,3]==1).sum())==r['oldValidTexelsBitExact']
aliases={}
for x in ev['aliasCopies']:
 loc=tuple(x['dest']);src=tuple(x['source']);key=tuple(x['worldGrid']);i=x['chart'];ox,oy,gx,gy,w,h=chartRegion[i]
 assert loc not in aliases and coords[key]==(src,x['sourceJob'],x['donorChart']) and tex[loc]<0 and i!=x['donorChart']
 assert (0,oy+key[1]-gy,ox+key[0]-gx)==loc and S[src][3]==1 and np.array_equal(A[loc].view('u2'),S[src].view('u2'))
 aliases[loc]=src
assert len(aliases)==r['physicalAliasCopies']
expected=set()
for i,(ox,oy,gx,gy,w,h)in chartRegion.items():
 for y in range(h):
  for x in range(w):
   loc=(0,oy+y,ox+x);key=(gx+x,gy+y);donor=coords.get(key)
   if donor is None:assert not A[loc].any();continue
   src,idx,owner=donor
   assert np.array_equal(A[loc].view('u2'),S[src].view('u2'))
   if loc!=src and S[src][3]==1:expected.add(loc)
assert set(aliases)==expected and len(expected)==int(np.any(A.view('u2')!=S.view('u2'),axis=3).sum())
def value(X,i,P):
 f=footprint(lay['charts'][i],0,P,tex);return f[1]@X[tuple(f[2].T)].astype(float)
def atEdge(i,P):
 for t in lay['charts'][i]['triangles']:
  v=np.asarray(t['P'])
  for p,q in zip(v,v[[1,2,0]]):
   d=q-p;u=np.clip((P-p)@d/(d@d),0,1)
   if np.linalg.norm(P-p-d*u)<5e-5:return True
 return False
for s in ev['segments']:
 i,j=s['charts'];p=np.array(s['a']);q=np.array(s['b']);assert all(atEdge(x,v)for x in [i,j]for v in [p,q,(p+q)/2])
for q in ev['seamChecks']:
 i,j=q['charts'];P=np.asarray(q['p']);assert atEdge(i,P) and atEdge(j,P)
 v=value(A,i,P);w=value(A,j,P);assert np.max(abs(v-w))<1e-7 and np.max(abs(v-w))==q['afterMaxRGBAError']
 assert abs(float(np.max(abs(value(B,i,P)-value(B,j,P))))-q['beforeMaxRGBAError'])<1e-9
assert len(ev['seamChecks'])==r['seamChecks']==219
raw=np.fromfile(a.stitched/'seam-holdout.raw','<f4').reshape(-1,4);jj=np.fromfile(a.stitched/'seam-holdout.jobs',C.JOB)
assert len(raw)==len(jj)==len(ev['independentHoldouts'])==614 and np.isfinite(raw).all() and np.all(raw[:,3]==1)
by=defaultdict(list)
for j,(x,s)in enumerate(zip(ev['independentHoldouts'],raw)):
 i=x['chart'];P=np.asarray(x['p']);assert jj[j].tobytes()==np.array([(x['p'],x['ng'],x['ns'],x['face'])],C.JOB)[0].tobytes()
 seg=ev['segments'][x['segment']];assert i in seg['charts'];p=np.array(seg['a']);d=np.array(seg['b'])-p;delta=P-p;t=delta@d/(d@d);dist=np.linalg.norm(delta-t*d)
 assert abs(dist-x['offsetM'])<1e-7 and 0<t<1
 tri=next(t for t in lay['charts'][i]['triangles']if t['face']==x['face']);v=np.asarray(tri['P']);e=v[1:]-v[0];uv=np.linalg.solve(e@e.T,e@(P-v[0]));assert uv.min()>0 and uv.sum()<1
 pred=value(A,i,P);assert abs(pred[3]-1)<1e-7 and np.max(abs(pred-x['interpolatedRGBA']))<1e-8 and np.max(abs(s[:3]-x['measuredRGB']))<1e-8
 error=float(abs((pred[:3]-s[:3])@L)/max(.025,abs(s[:3]@L)));assert abs(error-x['relativeLumaError'])<1e-8;by[i].append(error)
for i,v in by.items():assert len(v)>=MIN_HOLD and np.median(v)<=MED and np.quantile(v,.9)<=P90
# Cross-check independently attributed ordinary P pixel rays from QA.
q=json.loads(a.qa_proof.read_text());w=json.loads((a.witness/'receiver-witness.json').read_text());assert q['photoSHA256']==w['photoSHA256']
info=json.loads((a.capture/'capture-input.json').read_text());off=0
for key,count in info['byModel'].items():
 if key=='aki-komatsu':break
 off+=count
faces={t['face']:i for i in range(42,46) for t in lay['charts'][i]['triangles']}
qaRows=[]
for q0 in q['samples']:
 for x in q0['nearestOpaqueSource']:
  if x['model']!='aki-komatsu' or x['sourceFace']+off not in faces:continue
  i=faces[x['sourceFace']+off];assert x['material']=='MAT_PF_Final_building_white' and np.array_equal(x['geometryNormal'],[0,-1,0])
  P=np.asarray(x['hitXYZ']);old=value(B,i,P);new=value(A,i,P)
  qaRows.append({'pixel':q0['pixel'],'chart':i,'sourceFace':x['sourceFace'],'oldAlpha':float(old[3]),'newAlpha':float(new[3]),'actualRGB':q0['actualRGB']})
assert len(qaRows)>=100
# Independent first visible exact BVH witness, actual photo-derived source rays.
vi=np.fromfile(a.witness/'visibility.raw','u1');meas=np.fromfile(a.witness/'witness.raw','<f4').reshape(-1,4);assert len(vi)==len(meas)==len(w['rows'])
rr=[]
for k,z in enumerate(w['rows']):
 if not vi[k]:continue
 i=z['chart'];P=np.asarray(z['p']);before=value(B,i,P);after=value(A,i,P);assert abs(before[3]-z['oldContactAlpha'])<1e-8
 e=float(abs((after[:3]-meas[k,:3])@L)/max(.025,float(meas[k,:3]@L))) if after[3]>.999999 else None
 rr.append({'pair':z['pair'],'pixel':z['pixel'],'chart':i,'oldAlpha':float(before[3]),'newAlpha':float(after[3]),'newMeasuredLuma':float(after[:3]@L),'actualNativeLuma':float(meas[k,:3]@L),'relativeErrorIfFull':e})
groups=defaultdict(list)
for z in rr:groups[z['pair']].append(z)
pairs=[v for v in groups.values()if len(v)==2]
qaBy={}
for i in sorted(set(x['chart']for x in qaRows)):
 zz=[x for x in qaRows if x['chart']==i];qaBy[str(i)]={'rays':len(zz),'oldFull':sum(x['oldAlpha']>.999999 for x in zz),'newFull':sum(x['newAlpha']>.999999 for x in zz)}
result={'status':'PASS','inputDigest':m['inputDigest'],'sourceLayoutSHA256':m['chartReceiptSHA256'],'strictIntermediate':sr,'newRawHash':m['rawHash'],'seamReportSHA256':sha(a.stitched/'seam-report.json'),'exactPhysicalAliases':len(expected),'allNonTargetAtlasTexelsBitExact':int((~mask).sum()),'originalR8ValidTexelsBitExact':int((B[...,3]==1).sum()),'partialEdgeChecks':len(ev['seamChecks']),'maxSeamRGBAError':max(x['afterMaxRGBAError'] for x in ev['seamChecks']),'boundaryHoldouts':{str(i):{'n':len(v),'median':float(np.median(v)),'p90':float(np.quantile(v,.9))}for i,v in by.items()},'qaIndependentSourceRayReceiptSHA256':sha(a.qa_proof),'qaIndependentSourceRaysByChart':qaBy,'actualPhotoVisibilityWitness':{'nativeVisible':int(vi.sum()),'total':len(vi),'visiblePairs':len(pairs),'oldPairAlphaJumpMedian':float(np.median([abs(v[0]['oldAlpha']-v[1]['oldAlpha'])for v in pairs])),'newPairAlphaJumpMedian':float(np.median([abs(v[0]['newAlpha']-v[1]['newAlpha'])for v in pairs])),'fullMeasuredCount':sum(z['newAlpha']>.999999 for z in rr),'sourcePhotoSHA256':w['photoSHA256'],'nativeVisibilitySHA256':sha(a.witness/'visibility.raw'),'nativeWitnessSHA256':sha(a.witness/'witness.raw'),'rows':rr}}
a.out.write_bytes(C.enc(result))
print(json.dumps({k:v for k,v in result.items() if k!='actualPhotoVisibilityWitness'},indent=1));print({k:v for k,v in result['actualPhotoVisibilityWitness'].items()if k!='rows'})
