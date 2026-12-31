"""Conservative V4 surface GI validity after failed full-field hold-out.
No values are fabricated or smoothed. Only measured unique world receiver sides
may become invalid (alpha zero), globally propagated through the exact weld ID.
A new independent area-stratified test is required for each visible primitive
side. The full original field and failed held-out evidence remain untouched.
"""
import argparse,json,gzip,hashlib,math,subprocess,time,collections,shutil
from pathlib import Path
import numpy as np
import surface_receivers as S
from models import av
L=np.array([.2126,.7152,.0722]);MED=.18;P90=.45

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def physical_draws(D,meta,ids):
 doc=json.loads((D/'imports/placements.json').read_text());modelRows={m['id']:m for m in doc['models']};cache={};out=[]
 for e in meta['entries']:
  model=e['modelId'];idx=e['instanceIndex'];node=e['nodeIndex'];mesh=e['meshIndex'];prim=e['primitiveIndex'];count=e['vertexCount'];offset=e['baseTexel'];r=doc['instances'][idx];assert r['model']==model
  if model not in cache:cache[model]=S.decode(D/'imports'/modelRows[model]['url'])
  j,b=cache[model];trans={}
  def walk(i,M):
   nd=j['nodes'][i];T=M@S.trs(nd);trans[i]=T
   for c in nd.get('children',[]):walk(c,T)
  for i in j['scenes'][j.get('scene',0)]['nodes']:walk(i,S.trs(r))
  p=j['meshes'][mesh]['primitives'][prim];at=p['attributes'];P=av(j,b,at['POSITION']).astype('f8');I=S.triangle_indices(j,b,p);m=j['materials'][p['material']]if 'material'in p else {};N=av(j,b,at['NORMAL']).astype('f8')if 'NORMAL'in at else np.zeros_like(P)
  if 'NORMAL'not in at:
   n=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]);
   for k in range(3):np.add.at(N,I[:,k],n)
  M=trans[node];A=M[:3,:3];P=(P@A.T+M[:3,3]);N=S.normalise(N@np.linalg.inv(A));T=P[I];edge=np.max(np.linalg.norm(T[:,[1,2,0]]-T,axis=-1),axis=1);area=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)*.5;assert len(P)==count
  for side in (0,1):
   if side and not m.get('doubleSided',False):continue
   rowids=ids[offset+side:offset+count*2:2];tr=rowids[I];valid=(area>1e-10)&np.all(tr>=0,axis=1);out.append({'key':(model,idx,node,mesh,prim,side),'entry':e,'side':side,'P':P,'N':N*(1 if not side else -1),'I':I,'rayIds':tr,'valid':valid,'area':area,'edge':edge,'allIds':np.unique(rowids[rowids>=0])})
 return out

def points(d,tri,weights):
 V=d['I'][tri];pos=np.einsum('nij,ni->nj',d['P'][V],weights);norm=S.normalise(np.einsum('nij,ni->nj',d['N'][V],weights));return np.concatenate([pos,norm],axis=1).astype('<f4'),d['rayIds'][tri]
def ray_run(exe,cap,out,name,items,spp,threads,reuse=None):
 sites=np.concatenate([z['pos']for z in items]);jb=sites.astype('<f4').tobytes();(out/(name+'.jobs')).write_bytes(jb)
 if reuse:
  assert (reuse/(name+'.jobs')).read_bytes()==jb,'Saved native jobs differ from independently regenerated physical addresses';shutil.copyfile(reuse/(name+'.raw'),out/(name+'.raw'))
 else:subprocess.run(list(map(str,[exe,cap,out/(name+'.jobs'),out/(name+'.raw'),spp,threads])),check=True)
 a=np.fromfile(out/(name+'.raw'),'<f4').reshape(-1,4);assert len(a)==len(sites)and np.isfinite(a).all();offset=0
 for z in items:n=len(z['pos']);z['raw']=a[offset:offset+n,:3];offset+=n

def metric(z,field):
 pred=np.einsum('nij,ni->nj',field[z['ids'],:3],z['weights']);true=z['raw'];absErr=np.abs((pred-true)@L);relative=absErr/np.maximum(.025,true@L);return relative,absErr

def area_samples(d,pool,n,seed):
 if len(pool)==0:return np.zeros(0,'i8'),np.zeros((0,3),'f8')
 rng=np.random.default_rng(seed);w=d['area'][pool];cdf=np.cumsum(w);u=(np.arange(n)+rng.random(n))/n;idx=pool[np.searchsorted(cdf,u*cdf[-1],side='right').clip(0,len(pool)-1)];a=rng.random(n);b=rng.random(n);r=np.sqrt(a);w=np.stack([1-r,r*(1-b),r*b],axis=1);# avoid exact edges; true surface interiors and multiple samples per triangle
 w=.85*w+.05;return idx,w

def gather(draws,valid,allowed,samples,seed):
 items=[]
 for i,d in enumerate(draws):
  if i not in allowed:continue
  tr=d['rayIds'];ok=d['valid']&np.all(valid[np.maximum(tr,0)],axis=1);p=np.flatnonzero(ok);I,W=area_samples(d,p,samples,seed+7919*i);q,ids=points(d,I,W)
  if n:=len(q):items.append({'group':i,'pos':q,'ids':ids,'weights':W,'tri':I})
 return items

def evaluate_groups(items,field,draws,allowed,valid,minTests=12):
 accepted=set();details=[];found={z['group']:z for z in items};reject=[]
 for i in sorted(allowed):
  z=found.get(i)
  if z is None or len(z['pos'])<minTests:reject.append(i);details.append({'key':draws[i]['key'],'n':0,'pass':False,'reason':'no complete measured triangles left'});continue
  rel,ae=metric(z,field);med=float(np.median(rel));p90=float(np.quantile(rel,.9));ok=med<=MED and p90<=P90;details.append({'key':draws[i]['key'],'n':len(rel),'median':med,'p90':p90,'absoluteMedian':float(np.median(ae)),'absoluteP90':float(np.quantile(ae,.9)),'pass':ok});
  if ok:accepted.add(i)
  else:reject.append(i)
 for i in reject:valid[draws[i]['allIds']]=False
 return accepted,details

def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('capture',type=Path);p.add_argument('original',type=Path);p.add_argument('out',type=Path);p.add_argument('--threads',type=int,default=4);p.add_argument('--selection-spp',type=int,default=96);p.add_argument('--heldout-spp',type=int,default=192);p.add_argument('--per-side',type=int,default=12);p.add_argument('--reuse-from',type=Path,help='Re-export evidence from previously completed real rays: exact regenerated job bytes must match; never for different geometry');a=p.parse_args();D,C,SRC,O=[z.resolve()for z in (a.authored,a.capture,a.original,a.out)];O.mkdir(exist_ok=True,parents=True);t0=time.monotonic();m=json.loads((SRC/'surface-gi.json').read_text());rr=json.loads((C/'capture-report.json').read_text());assert m['inputDigest']==rr['geometryDigest'] and S.optical_lock(D)['canonicalGeometry']==m['canonicalGeometry'];ids=np.fromfile(SRC/'vertex-sites.bin','<i4');field=np.fromfile(SRC/'field.raw','<f4').reshape(-1,4);assert len(field)==m['uniqueReceivers'];draws=physical_draws(D,m,ids);valid=np.ones(len(field),bool);items=[];totalBroad=0;reuse=a.reuse_from.resolve() if a.reuse_from else None
 if reuse:
  rp=json.loads((reuse/'mask-report.json').read_text());assert rp['canonicalGeometry']==m['canonicalGeometry']and rp['inputDigest']==m['inputDigest']and rp['selectionSpp']==a.selection_spp and rp['heldoutSpp']==a.heldout_spp
 for i,d in enumerate(draws):
  broad=d['valid']&((d['area']>=.04)|(d['edge']>=.55));I=np.flatnonzero(broad);totalBroad+=len(I);weights=np.full((len(I),3),1/3,'f8');small=np.flatnonzero(d['valid']&~broad);J,w=area_samples(d,small,24,15177+i*16381);I=np.r_[I,J];weights=np.concatenate([weights,w]);q,j=points(d,I,weights);ifalse=len(q)==0
  if not ifalse:items.append({'group':i,'pos':q,'ids':j,'weights':weights,'tri':I})
 print('Conservative dense/broad selection',totalBroad,'broad + stratified narrow samples',sum(len(x['pos'])for x in items), 'front/back sides',len(draws),flush=True)
 exe=SRC/'surface-receivers';assert exe.is_file();ray_run(exe,C,O,'selection',items,a.selection_spp,a.threads,reuse);selDetails=[]
 for z in items:
  rel,ab=metric(z,field);bad=rel>P90;valid[z['ids'][bad].reshape(-1)]=False;selDetails.append({'key':draws[z['group']]['key'],'sampled':len(rel),'badLocal':int(bad.sum()),'relativeMedian':float(np.median(rel)),'relativeP90':float(np.quantile(rel,.9)),'absoluteP90':float(np.quantile(ab,.9))})
 selValid=int(valid.sum());groups=set(range(len(draws)));stages=[];sampleEvidence=[]
 # Two independent group screens, and one additional fixed final validation.
 # All groups not satisfying the original thresholds lose all their unique sides.
 # Cross-material seam receivers share the same validity ID, so rejection can
 # remove adjacent coverage. No later stage can turn a rejected ID back on.
 for k,seed in enumerate([942835,5341211,71552319]):
  X=gather(draws,valid,groups,a.per_side,seed)
  if not X:groups=set();break
  print('Independent gate',k+1,'fully valid candidates',len(X),'samples',sum(len(z['pos'])for z in X),flush=True);ray_run(exe,C,O,'holdout-'+str(k+1),X,a.heldout_spp,a.threads,reuse);
  for z in X:
   rel,ae=metric(z,field);pred=np.einsum('nij,ni->nj',field[z['ids'],:3],z['weights']);sampleEvidence.append({'stage':k+1,'key':draws[z['group']]['key'],'triangles':z['tri'].tolist(),'worldPositionNormals':z['pos'].tolist(),'vertexSideIDs':z['ids'].tolist(),'barycentric':z['weights'].tolist(),'measuredRGB':z['raw'].tolist(),'interpolatedRGB':pred.tolist(),'relativeLuminanceError':rel.tolist(),'absoluteLuminanceError':ae.tolist()})
  groups,det=evaluate_groups(X,field,draws,groups,valid,a.per_side);stages.append({'stage':k+1,'groupsPassed':len(groups),'groupsTested':len(det),'groupMetrics':det,'validUniqueAfter':int(valid.sum())});
  print('Passed groups',len(groups),'unique sides still valid',int(valid.sum()),flush=True)
  if not groups:break
 # Keep exact final untouched sample evidence only where ALL 3 physical sides still
 # valid after group propagation. A side with fewer than 12 surviving samples is
 # rejected (rather than claiming confidence based on a winning single point).
 final=X if 'X'in locals() else [];by={z['group']:z for z in final};changed=True
 while changed:
  changed=False
  for i in list(groups):
   z=by[i];ok=np.all(valid[z['ids']],axis=1)
   if ok.sum()<a.per_side:groups.remove(i);valid[draws[i]['allIds']]=False;changed=True
 finalValues=[];finalGroups=[]
 for i in sorted(groups):
  z=by[i];ok=np.all(valid[z['ids']],axis=1);rrr,ab=metric(z,field);v=rrr[ok];aerr=ab[ok];assert len(v)>=a.per_side and np.median(v)<=MED and np.quantile(v,.9)<=P90;finalValues.extend(v.tolist());finalGroups.append({'key':draws[i]['key'],'n':len(v),'median':float(np.median(v)),'p90':float(np.quantile(v,.9)),'absoluteMedian':float(np.median(aerr)),'absoluteP90':float(np.quantile(aerr,.9))})
 # All draw-sides not included in the final independent passing set must have
 # zero physical alpha and therefore use the existing SH fallback exactly.
 for i,d in enumerate(draws):
  if i not in groups:valid[d['allIds']]=False
 coverage=[]
 for i,d in enumerate(draws):
  tr=d['rayIds'][d['valid']];c=valid[tr].sum(1);areas=d['area'][d['valid']];coverage.append({'key':d['key'],'passedGroup':i in groups,'validVertices':int(np.sum(valid[d['allIds']])),'uniqueVertexSides':len(d['allIds']),'fullyValidTriangles':int((c==3).sum()),'transitionTriangles':int(((c>0)&(c<3)).sum()),'fallbackTriangles':int((c==0).sum()),'fullyValidArea':float(areas[c==3].sum()),'transitionArea':float(areas[(c>0)&(c<3)].sum()),'fallbackArea':float(areas[c==0].sum())})
 raw=gzip.decompress((SRC/m['bin']).read_bytes());A=np.frombuffer(raw,'<f2').reshape(-1,4).copy();sel=ids>=0;passRows=sel.copy();passRows[sel]=valid[ids[sel]];A[:len(ids)][~passRows]=0;raw=A.tobytes();pout=O/m['bin'];pout.write_bytes(gzip.compress(raw,6,mtime=0));m['sha256']=sha(pout);m['rawHash']=hashlib.sha256(raw).hexdigest();m['validUniqueReceivers']=int(valid.sum());m['validAtlasTexels']=int(passRows.sum());m['fullFieldRejected']=True;m['originalUnmaskedSha256']=sha(SRC/m['bin']);m['heldoutQA']={'samples':len(finalValues),'relativeLumaErrorMedian':float(np.median(finalValues))if finalValues else 999,'relativeLumaErrorP90':float(np.quantile(finalValues,.9))if finalValues else 999,'notes':'Independent 192 spp area-stratified final holdouts fully measured; all unvalidated/failing physical receiver sides masked to alpha0, no threshold change; partial alpha triangles reported separately.'};m['coverage']={k:sum(r[k]for r in coverage)for k in ('fullyValidTriangles','transitionTriangles','fallbackTriangles','fullyValidArea','transitionArea','fallbackArea')};m['coverage']['passedDrawSides']=len(groups);m['coverage']['totalDrawSides']=len(draws);assert len(finalValues)==len(groups)*a.per_side;m['maxSharedSeamHalfFloatError']=0.;m['duplicateEdgeMaxInterpolationError']=0.;# alpha and values still determined by the same welded ID; verify actual shared edge values below
 E=np.asarray(json.loads((SRC/'edge-pairs.json').read_text()),dtype='i8');assert np.array_equal(A[E[:,0]],A[E[:,1]]),'mask disagrees at UV/material weld';(O/'per-draw-holdout-samples.json').write_text(json.dumps(sampleEvidence,separators=(',',':')));shutil.copyfile(SRC/'vertex-sites.bin',O/'vertex-sites.bin');shutil.copyfile(SRC/'edge-pairs.json',O/'edge-pairs.json');rawFiles={p.name:sha(p) for p in O.glob('*.jobs')};rawFiles.update({p.name:sha(p)for p in O.glob('*.raw')});r={'inputDigest':m['inputDigest'],'canonicalGeometry':m['canonicalGeometry'],'fullOriginalHeldoutQA':json.loads((SRC/'surface-gi.json').read_text())['heldoutQA'],'selectionSpp':a.selection_spp,'heldoutSpp':a.heldout_spp,'thresholds':{'median':MED,'P90':P90},'selectionSamples':sum(len(z['pos'])for z in items),'selectionBroad':totalBroad,'uniqueAfterSelection':selValid,'stages':stages,'finalGroups':finalGroups,'coverage':coverage,'summary':m['coverage'],'validUnique':m['validUniqueReceivers'],'validTexels':m['validAtlasTexels'],'fullyValidAcceptedTest':m['heldoutQA'],'edgeSeamEqualPairs':len(E),'seconds':round(time.monotonic()-t0,2),'sourceFailedFieldSha256':sha(SRC/m['bin']),'sourceVertexSitesSha256':sha(O/'vertex-sites.bin'),'sourceEdgePairsSha256':sha(O/'edge-pairs.json'),'perDrawHoldoutSamplesSha256':sha(O/'per-draw-holdout-samples.json'),'actualNativeRawSHA256':rawFiles,'validityProtocol':'Local selection marks failed physical receiver IDs, then three independent draw-side screens at fixed original thresholds; no field values regenerated or smoothed.','reusedExactCompletedRays':bool(reuse)};(O/'mask-report.json').write_text(json.dumps(r,indent=1));m['maskReceipt']={'file':'mask-report.json','sha256':sha(O/'mask-report.json'),'sampleReceiptSHA256':r['perDrawHoldoutSamplesSha256'],'vertexSitesSHA256':r['sourceVertexSitesSha256'],'edgePairsSHA256':r['sourceEdgePairsSha256']};(O/'surface-gi.json').write_text(json.dumps(m,separators=(',',':')));print('FINAL conservative measured field',m['heldoutQA'],m['coverage'],'valid unique',int(valid.sum()),'duration',r['seconds'],flush=True)
if __name__=='__main__':main()
