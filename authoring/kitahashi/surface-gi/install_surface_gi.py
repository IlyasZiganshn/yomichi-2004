"""Stage the vertex-GI optional field after exact authored source and GPU cook validation.
Never changes topology or probe layout. --check-only has no writes.
"""
from pathlib import Path
import argparse,json,hashlib,gzip,shutil
import numpy as np
import surface_receivers as S
from geometry_lock import optical_lock,data
from verify_cook import check

def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_guarded(src,j,entries,tex,end):
 """Verify actual ray receipt and physical ID validity, not just an asserted PASS."""
 mr=j['maskReceipt'];p=src/mr['file'];assert h(p)==mr['sha256'];r=json.loads(p.read_text());assert r['canonicalGeometry']==j['canonicalGeometry']and r['inputDigest']==j['inputDigest'] and r['thresholds']=={'median':.18,'P90':.45};assert r['sourceFailedFieldSha256']==j['originalUnmaskedSha256'];
 for f,k in [('vertex-sites.bin','vertexSitesSHA256'),('edge-pairs.json','edgePairsSHA256'),('per-draw-holdout-samples.json','sampleReceiptSHA256')]:assert h(src/f)==mr[k]
 for f,key in r['actualNativeRawSHA256'].items():assert h(src/f)==key,('Missing actual native ray receipt',f)
 ids=np.fromfile(src/'vertex-sites.bin','<i4');assert len(ids)==end;good=ids>=0;v=tex[:end];valid=(v[:,3]==1);assert not np.any(valid&~good) and np.all(v[~valid]==0) and int(valid.sum())==j['validAtlasTexels'];N=j['uniqueReceivers'];assert np.all(ids[good]<N);first=np.full(N,-1,np.int64);np.maximum.at(first,ids[good],np.flatnonzero(good));assert np.all(first>=0);assert np.array_equal(v[good],v[first[ids[good]]]);actual=v[first,3]==1;assert int(actual.sum())==j['validUniqueReceivers']==r['validUnique'];edges=np.asarray(json.loads((src/'edge-pairs.json').read_text()),dtype='i8');assert np.array_equal(v[edges[:,0]],v[edges[:,1]]) and len(edges)==r['edgeSeamEqualPairs'];
 accepted={tuple(x['key']):x for x in r['finalGroups']};cov={tuple(x['key']):x for x in r['coverage']};assert len(accepted)==j['coverage']['passedDrawSides'];seen=set()
 for e in entries:
  k=(e['modelId'],e['instanceIndex'],e['nodeIndex'],e['meshIndex'],e['primitiveIndex']);base=e['baseTexel'];size=e['vertexCount'];
  for side in [0,1]:
   key=(*k,side);row=v[base+side:base+2*size:2];seen.add(key)
   if key not in accepted:assert np.all(row==0),('Rejected primitive side leaking vertex GI',key)
   else:assert cov[key]['passedGroup'] and np.any(row[:,3]==1)
 assert all(k in seen for k in accepted);assert all(q['n']>=12 and q['median']<=.18 and q['p90']<=.45 for q in accepted.values());
 # Rebuild every independent world-address/optical sample file exactly and compare
 # raw RGB to actual executable outputs. Then recompute fully valid final metrics
 # from the *shipped half* values, not from pre-quantization or asserted stats.
 samples=json.loads((src/'per-draw-holdout-samples.json').read_text());stages=sorted({z['stage']for z in samples});assert len(stages)==3;final=[];finalKeys=set();l=np.array([.2126,.7152,.0722]);
 for s in stages:
  rows=[z for z in samples if z['stage']==s];coords=np.concatenate([np.asarray(z['worldPositionNormals'],'<f4')for z in rows]);measured=np.concatenate([np.asarray(z['measuredRGB'],'<f4')for z in rows]);assert coords.tobytes()==(src/('holdout-'+str(s)+'.jobs')).read_bytes();rr=np.fromfile(src/('holdout-'+str(s)+'.raw'),'<f4').reshape(-1,4);assert np.array_equal(rr[:,:3],measured)
  if s!=stages[-1]:continue
  for z in rows:
   k=tuple(z['key']);
   if k not in accepted:continue
   ix=np.asarray(z['vertexSideIDs'],'i8');B=np.asarray(z['barycentric'],'f8');assert len(ix)>=12 and np.all(actual[ix]);P=np.einsum('nij,ni->nj',v[first[ix],:3].astype('f8'),B);truth=np.asarray(z['measuredRGB'],'f8');err=np.abs((P-truth)@l)/np.maximum(.025,truth@l);assert np.median(err)<=.18 and np.quantile(err,.9)<=.45,('Half-float heldout failed',k);final.extend(err.tolist());finalKeys.add(k)
 assert finalKeys==set(accepted) and len(final)==sum(q['n']for q in accepted.values())==j['heldoutQA']['samples'];assert np.median(final)<=.18 and np.quantile(final,.9)<=.45;print('Strict guarded receipt PASS on actual shipped half data:',len(accepted),'draw sides,',int(actual.sum()),'physical sides,',len(final),'new true holdouts, median',float(np.median(final)),'P90',float(np.quantile(final,.9)))
 return {'median':float(np.median(final)),'P90':float(np.quantile(final,.9)),'N':len(final)}

def main():
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);p.add_argument('capture',type=Path);p.add_argument('surface',type=Path);p.add_argument('--authored-dist',type=Path);p.add_argument('--check-only',action='store_true');a=p.parse_args();dst,cap,src=[x.resolve()for x in (a.dist,a.capture,a.surface)];meta=src/'surface-gi.json';j=json.loads(meta.read_text());lock=json.loads((cap/'optical-lock.json').read_text());report=json.loads((cap/'capture-report.json').read_text());field=json.loads((dst/'imports/irradiance.json').read_text());docp=dst/'imports/placements.json';doc=json.loads(docp.read_text());assert j['version']==1 and j['texelsPerVertex']==2 and j['encoding']=='rgba16f-linear-irradiance-valid' and j['bin']=='surface-gi.bin.gz';assert j['canonicalGeometry']==lock['canonicalGeometry'] and j['inputDigest']==report['geometryDigest']==field['inputDigest'];auth=(a.authored_dist or dst).resolve();xx=optical_lock(dst);assert optical_lock(auth)['canonicalGeometry']==lock['canonicalGeometry'];
 if xx['canonicalGeometry']!=lock['canonicalGeometry']:assert a.authored_dist,'GPU-cooked release requires original authored stage';print('Cook proof',check(auth,dst,lock))
 orig=json.loads((auth/'imports/placements.json').read_text());paths={r['id']:r['url']for r in orig['models']};actual={e['id']:e for e in doc['models']};cache={};entries=j['entries'];end=0;seen=set();assert 1<=j['width']<=2048 and 1<=j['height']<=4096;raw=gzip.decompress((src/j['bin']).read_bytes());assert h(src/j['bin'])==j['sha256']and hashlib.sha256(raw).hexdigest()==j['rawHash'] and len(raw)==j['width']*j['height']*8;tex=np.frombuffer(raw,'<f2').reshape(-1,4);assert np.isfinite(tex).all() and tex.min()>=0 and np.all((tex[:,3]==0)|(tex[:,3]==1))
 for e in entries:
  ii=e['instanceIndex'];model=e['modelId'];assert orig['instances'][ii]['model']==model and doc['instances'][ii]['model']==model;key=(ii,model,e['nodeIndex'],e['meshIndex'],e['primitiveIndex']);assert key not in seen;seen.add(key)
  if model not in cache:
   xx=auth/'imports'/paths[model];bb=data(xx);cache[model]=(hashlib.sha256(bb).hexdigest(),S.decode(xx)[0])
  digest,dd=cache[model];assert e['adaptedSourceSha256']==digest;ship=actual[model];assert ship.get('adaptedSourceSha256',ship.get('sourceSha256',digest))==digest;n=dd['nodes'][e['nodeIndex']];assert n['mesh']==e['meshIndex'];m=dd['meshes'][e['meshIndex']]['primitives'][e['primitiveIndex']];assert dd['accessors'][m['attributes']['POSITION']]['count']==e['vertexCount'] and e['baseTexel']==end;end+=e['vertexCount']*2
 assert end<=len(tex) and np.all(tex[end:]==0);assert j['maxSharedSeamHalfFloatError']==0 and j['duplicateEdgeMaxInterpolationError']==0
 if j.get('fullFieldRejected'):validate_guarded(src,j,entries,tex,end)
 assert 'heldoutQA'in j,'Independent physical interpolation test missing'
 if 'heldoutQA'in j:
  hz=j['heldoutQA'];print('Independent heldout physical interpolation',hz)
  if hz['relativeLumaErrorMedian']>.18 or hz['relativeLumaErrorP90']>.45:raise RuntimeError('Target field spatial interpolation too coarse; refine/reselect then rebake')
 print('V4 vertex GI validated:',len(entries),'instance primitive offsets',end//2,'mapped vertices; actual evaluated field digest',j['inputDigest'])
 if a.check_only:return
 for name in [j['bin'],'surface-gi.json']:
  dest=dst/'imports'/name;t=dest.with_suffix(dest.suffix+'.tmp');shutil.copyfile(src/name,t);t.replace(dest)
 doc['surfaceGI']={'url':'surface-gi.json','sha256':h(meta)};t=docp.with_suffix('.tmp');t.write_text(json.dumps(doc,separators=(',',':'),ensure_ascii=False));t.replace(docp);print('Staged optional surfaceGI; regenerate manifest and ZIP before final ordinary HTTPS test.')
if __name__=='__main__':main()
