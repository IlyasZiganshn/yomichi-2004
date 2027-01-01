"""Reconstruct existing source chart texel receivers from exact shipped GLB UV
attributes, current placed transforms and packed face IDs. Recompute actual
old-approved texel centers only; current visibility, independent holdout and
premultiplied seam guard can reject texels to valid zero/SH fallback."""
import argparse,collections,gzip,hashlib,json,math,struct,subprocess,sys,time
from urllib.parse import urlsplit,unquote
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;N=HERE/'src/authoring/kitahashi/native';sys.path.insert(0,str(N))
from pack_mixed_full import av,mat
sha=lambda x:hashlib.sha256(x).hexdigest()
enc=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
JOB=np.dtype([('p','<f4',3),('ng','<f4',3),('ns','<f4',3),('face','<u4')]);VIS=np.dtype([('eye','<f4',3),('p','<f4',3),('face','<u4')])
DTS={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5120:'i1',5122:'<i2'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def raw_attr(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt=np.dtype(DTS[a['componentType']]);n=DIM[a['type']]
 return np.ndarray((a['count'],n),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*n),dt.itemsize))
def norm(x):return x/np.maximum(1e-30,np.linalg.norm(x,axis=-1,keepdims=True))
def readglb(root,dist,row):
 u=urlsplit(row['url']);assert not u.scheme and not u.netloc;p=(dist/'imports'/unquote(u.path)).resolve();p.relative_to(root)
 b=p.read_bytes();b=gzip.decompress(b)if b[:2]==b'\x1f\x8b'else b;assert sha(b)==row['sourceSha256'];n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),memoryview(b)[28+n:]
def instmat(q):
 if 'matrix'in q:return mat(q)
 a=q.get('yaw',0)/2;sc=q.get('scale',1)
 return mat({'translation':q.get('position',[0]*3),'rotation':q.get('quaternion',[0,math.sin(a),0,math.cos(a)]),'scale':[sc]*3 if np.isscalar(sc)else sc})
def nodeworld(j,n):
 def rec(i,M):
  X=M@mat(j['nodes'][i])
  if i==n:return X
  for c in j['nodes'][i].get('children',[]):
   y=rec(c,X)
   if y is not None:return y
 for i in j['scenes'][j.get('scene',0)]['nodes']:
  q=rec(i,np.eye(4))
  if q is not None:return q
 raise ValueError(n)
def bary(U,P):
 A=U[1]-U[0];B=U[2]-U[0];r=P-U[0];det=A[0]*B[1]-A[1]*B[0]
 if abs(det)<1e-12:return None
 a=(r[...,0]*B[1]-r[...,1]*B[0])/det;b=(A[0]*r[...,1]-A[1]*r[...,0])/det
 return np.stack([1-a-b,a,b],axis=-1)
def footprint(uv,W,H):
 xy=uv*np.array([W,H])-.5;lo=np.floor(xy).astype(int);f=xy-lo;x,y=lo
 if x<0 or y<0 or x+1>=W or y+1>=H:return None
 return np.array([[y,x],[y,x+1],[y+1,x],[y+1,x+1]]),np.array([(1-f[0])*(1-f[1]),f[0]*(1-f[1]),(1-f[0])*f[1],f[0]*f[1]])
def main(root,mode,cap,out,threads=4,spp=128):
 root,cap,out=map(lambda p:Path(p).resolve(),(root,cap,out));dist=root if mode=='day'else root/mode;out.mkdir(parents=True,exist_ok=True);t0=time.monotonic()
 info=json.loads((cap/'capture-input.json').read_text());lock=json.loads((cap/'optical-lock.json').read_text());doc=json.loads((dist/'imports/placements.json').read_text());ref=doc['contactAtlas'];meta_raw=(dist/'imports/contact-atlas.json').read_bytes();assert sha(meta_raw)==ref['sha256'];meta=json.loads(meta_raw);W,H=meta['width'],meta['height'];oldz=(dist/'imports'/meta['bin']).read_bytes();assert sha(oldz)==meta['sha256'];oldraw=gzip.decompress(oldz);assert sha(oldraw)==meta['rawHash'];old=np.frombuffer(oldraw,'<f2').reshape(2,H,W,4);mask=old[...,3]==1
 ranges=json.loads((cap/'chart-draw-ranges.json').read_text());packed=np.memmap(cap/'mixed.f32',dtype='<f4',mode='r').reshape(-1,12);models={m['id']:m for m in doc['models']};cache={};T=[];rowproof=[];maxerr=0.
 for e in meta['entries']:
  m=models[e['modelId']];inst=doc['instances'][e['instanceIndex']];assert inst['model']==m['id'] and (m.get('adaptedSourceSha256')or m['sourceSha256'])==e['adaptedSourceSha256'],'new source chart binding changed'
  if m['id']not in cache:cache[m['id']]=readglb(root,dist,m)
  j,b=cache[m['id']];p=j['meshes'][e['meshIndex']]['primitives'][e['primitiveIndex']];assert p.get('mode',4)==4 and p['attributes']['_YOMI_LIGHT_UV']==e['uvAccessor']
  ix=av(j,b,p['indices']).reshape(-1,3).astype(int);assert len(ix)==e['sourceTriangles'] and j['accessors'][e['uvAccessor']]['count']==e['vertexCount']
  for k,h in e['orderedRawAttributeSHA256'].items():assert sha(raw_attr(j,b,p['attributes'][k])[ix].tobytes())==h,(m['id'],k)
  X=instmat(inst)@nodeworld(j,e['nodeIndex']);S=X[:3,:3];P=(av(j,b,p['attributes']['POSITION'])@S.T+X[:3,3])[ix];N=norm(av(j,b,p['attributes']['NORMAL'])@np.linalg.inv(S))[ix];U=av(j,b,e['uvAccessor'])[ix]
  if np.linalg.det(S)<0:P=P[:,[0,2,1]];N=N[:,[0,2,1]];U=U[:,[0,2,1]]
  valid=(U[:,:,0]>=0).all(1);assert int(valid.sum())==e['validTriangles']
  key='|'.join(map(str,[e['instanceIndex'],e['modelId'],e['nodeIndex'],e['meshIndex'],e['primitiveIndex']]));start,n=ranges[key];assert n==len(ix)
  err=float(abs(packed[start:start+n,:9].reshape(-1,3,3)-P).max());maxerr=max(maxerr,err);assert err<2e-5
  G=norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]))
  for i in np.where(valid)[0]:T.append({'P':P[i],'N':N[i],'G':G[i],'U':U[i],'face':int(start+i),'row':key})
  rowproof.append({'key':key,'sourceModelSHA256':m['sourceSha256'],'adaptedSourceSHA256':e['adaptedSourceSha256'],'triangleCornersExact':True,'uvAccessor':e['uvAccessor'],'maxPackedWorldPositionErrorM':err})
 # Recover UV chart islands via source physical+UV shared edges (no invented layout).
 parent=list(range(len(T)));edges=collections.defaultdict(list);worldedges=collections.defaultdict(list)
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i,q in enumerate(T):
  keys=[tuple(np.r_[np.rint(p/5e-5),np.rint(n/1e-4)].astype('i8'))for p,n in zip(q['P'],q['N'])]
  for a,b in [(0,1),(1,2),(2,0)]:
   x,y=sorted([a,b],key=lambda k:keys[k]);k=(keys[x],keys[y]);worldedges[k].append((i,x,y))
   uvkey=tuple(np.rint(q['U'][[x,y]]*np.array([W,H])*1e4).astype('i8').ravel())
   edges[(k,uvkey)].append(i)
 for ixs in edges.values():
  for i in ixs[1:]:parent[find(i)]=find(ixs[0])
 groups=collections.defaultdict(list)
 for i,q in enumerate(T):q['g']=find(i);groups[q['g']].append(i)
 # Map old-approved exact physical texel centers, reject ambiguous overlap and normals.
 jobs=[];weld={};tex=np.full((2,H,W),-1,'i4');owner=np.full((2,H,W),-1,'i4');amb=np.zeros((2,H,W),bool)
 for i,q in enumerate(T):
  U=q['U']*np.array([W,H]);lo=np.maximum(0,np.floor(U.min(0)-.5-1e-5).astype(int));hi=np.minimum([W-1,H-1],np.ceil(U.max(0)-.5+1e-5).astype(int))
  if np.any(lo>hi):continue
  xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));xy=np.c_[xx.ravel()+.5,yy.ravel()+.5];bar=bary(U,xy)
  if bar is None:continue
  inside=np.where(bar.min(1)>=-2e-5)[0]
  for k in inside:
   x=int(xx.ravel()[k]);y=int(yy.ravel()[k]);B=np.clip(bar[k],0,1);B/=B.sum();P=B@q['P'];Ns=norm(B@q['N']);Ng=q['G']
   if Ng@Ns<.995:continue
   for z in [0,1]:
    if not mask[z,y,x]or amb[z,y,x]:continue
    sign=1 if z==0 else -1;ng=Ng*sign;ns=Ns*sign;k0=tuple(np.r_[np.rint(P/5e-5),np.rint(ng/1e-4),np.rint(ns/1e-4)].astype('i8'))
    if k0 not in weld:weld[k0]=len(jobs);jobs.append((P,ng,ns,q['face']))
    idx=weld[k0]
    if tex[z,y,x]>=0 and tex[z,y,x]!=idx:
     oldjob=jobs[tex[z,y,x]]
     if np.max(abs(oldjob[0]-P))>8e-5 or oldjob[1]@ng<.99999 or oldjob[2]@ns<.99999:amb[z,y,x]=True;tex[z,y,x]=-1;continue
     idx=tex[z,y,x]
    tex[z,y,x]=idx;owner[z,y,x]=q['g']
 active=np.unique(tex[tex>=0]);valid=np.zeros(len(jobs),bool);valid[active]=True;values=np.zeros((len(jobs),4),'<f2');assert len(active)>0
 groupside=set((int(g),z)for z in [0,1]for g in np.unique(owner[z][tex[z]>=0])if g>=0)
 pts=json.loads((cap/'points-receipt.json').read_text())['positions'];pts=np.asarray(pts)
 exe=HERE/'chart-samples'
 def run_native(mode,items,name,spp0,salt):
  dtype=JOB if mode=='ray'else VIS;pp=out/(name+'.jobs');rr=out/(name+'.raw');np.array(items,dtype=dtype).tofile(pp)
  subprocess.run(list(map(str,[exe,mode,cap,pp,rr,spp0,threads,salt,cap/'moving-native-triangles.txt'])),check=True)
  if mode=='visibility':return np.fromfile(rr,'u1')
  a=np.fromfile(rr,'<f4').reshape(-1,4);assert len(a)==len(items)and np.isfinite(a).all()and(a>=0).all()and a[:,:3].max()<65504 and np.all(a[:,3]==1);return a
 def ids(g,z):return np.unique(tex[z][(owner[z]==g)&(tex[z]>=0)])
 def kill(k):valid[ids(*k)]=False
 # Current physical observer visibility, never retain unverifiable chart sides.
 vs=[];ranges=[]
 for g,z in sorted(groupside):
  ii=ids(g,z);take=ii[np.unique(np.linspace(0,len(ii)-1,min(10,len(ii))).astype(int))];begin=len(vs)
  for j in take:
   p,ng,ns,face=jobs[j];d=pts-p;dist0=np.linalg.norm(d,axis=1);sel=np.where((d@ng>.02)&(dist0<12)&(dist0>.07))[0];sel=sel[np.argsort(dist0[sel])[:8]]
   for k in sel:vs.append((pts[k],p,face))
  ranges.append(((g,z),begin,len(vs)))
 vis=run_native('visibility',vs,'current-visibility',64,991)if vs else np.zeros(0,dtype='u1');visibility=[]
 for k,a,b in ranges:
  ok=bool(vis[a:b].sum());visibility.append({'group':list(k),'visible':int(vis[a:b].sum()),'tested':b-a,'passed':ok})
  if not ok:kill(k);groupside.discard(k)
 active=np.where(valid)[0];assert len(active)>0,'No old source chart visible on current geometry'
 values[active]=run_native('ray',[jobs[i]for i in active],'primary',spp,7127).astype('<f2')
 L=np.array([.2126,.7152,.0722]);MED=.18;P90=.45
 def sample_group(g,z,n,seed):
  rng=np.random.default_rng(seed);ii=groups[g];areas=np.array([np.linalg.norm(np.cross(T[i]['P'][1]-T[i]['P'][0],T[i]['P'][2]-T[i]['P'][0]))for i in ii]);cum=np.cumsum(areas);out0=[];sg=1 if z==0 else -1
  for _ in range(max(n*80,600)):
   i=ii[min(len(ii)-1,int(np.searchsorted(cum,rng.random()*cum[-1])))];q=T[i];a=math.sqrt(rng.random());b=rng.random();B=np.array([1-a,a*(1-b),a*b]);uv=B@q['U'];fp=footprint(uv,W,H)
   if fp is None:continue
   loc,ww=fp;jj=tex[z,loc[:,0],loc[:,1]]
   if np.any(jj<0)or not np.all(valid[jj]):continue
   out0.append({'group':(g,z),'job':(B@q['P'],sg*q['G'],sg*norm(B@q['N']),q['face']),'ids':jj,'w':ww})
   if len(out0)>=n:break
  return out0
 def premult(z,uv):
  fp=footprint(uv,W,H)
  if fp is None:return None,None
  loc,ww=fp;ii=tex[z,loc[:,0],loc[:,1]];ok=(ii>=0)&valid[np.maximum(ii,0)];v=np.zeros((4,4));v[ok]=values[ii[ok]];return ww@v,ii
 def seam(mutate):
  comparisons=rej=0;mx=0.
  for es in worldedges.values():
   if len(es)<2:continue
   i,a,b=es[0]
   for j,c,d0 in es[1:]:
    if T[i]['g']==T[j]['g']:continue
    for z in [0,1]:
     if (T[i]['g'],z)not in groupside and(T[j]['g'],z)not in groupside:continue
     for t in [.25,.5,.75]:
      va,ia=premult(z,T[i]['U'][a]*(1-t)+T[i]['U'][b]*t);vb,ib=premult(z,T[j]['U'][c]*(1-t)+T[j]['U'][d0]*t)
      if va is None or vb is None:continue
      err=float(abs(va-vb).max());mx=max(mx,err);comparisons+=1
      if err>1e-7 and mutate:
       allids=np.r_[ia,ib];valid[allids[allids>=0]]=False;rej+=1
  return {'comparisons':comparisons,'rejectedFootprints':rej,'maxPremultRGBAError':mx}
 def assess_stage(name,stage,salt,samples,local=False):
  if not samples:return []
  y=run_native('ray',[x['job']for x in samples],name,192,salt);by=collections.defaultdict(list);evidence=[]
  for s,meas in zip(samples,y):
   ii=s['ids'];ok=np.all(valid[ii]);pred=s['w']@values[ii].astype(float);rel=float(abs((pred[:3]-meas[:3])@L)/max(.025,abs(meas[:3]@L)))
   if ok:by[s['group']].append((rel,ii))
   if local and rel>P90:valid[ii]=False
   evidence.append({'group':list(s['group']),'ids':ii.tolist(),'relativeLumaError':rel,'physicalRGB':meas[:3].tolist(),'interpolatedRGB':pred[:3].tolist()})
  return evidence
 # Independently shaded off-grid local rejection and 3 strict heldout stages.
 loc=[]
 for g,z in sorted(groupside):loc+=sample_group(g,z,24,11001+131*g+17*z)
 ev0=assess_stage('local',0,15177,loc,True);seam0=seam(True);stages=[];final=[]
 for st in range(1,4):
  ss=[];before=set(groupside)
  for g,z in sorted(before):
   q=sample_group(g,z,24,31177+104729*st+971*g+17*z)
   if len(q)<12:kill((g,z));groupside.discard((g,z))
   else:ss+=q
  ev=assess_stage('holdout-'+str(st),st,51317+st*10007,ss)
  rec=[]
  for k in sorted(list(groupside)):
   xx=[x['relativeLumaError']for x in ev if tuple(x['group'])==k and np.all(valid[x['ids']])]
   med,p90=(float(np.median(xx)),float(np.quantile(xx,.9)))if len(xx)>=12 else(999.,999.)
   ok=med<=MED and p90<=P90
   if not ok:kill(k);groupside.discard(k)
   rec.append({'group':list(k),'n':len(xx),'median':med,'p90':p90,'passed':ok})
  stages.append(rec);seam(True);final=ev
 # Fixed point after seam invalidations or shared-weld consequences.
 while True:
  seam(True);bad=[];finalGroups=[]
  for k in sorted(groupside):
   xx=[x['relativeLumaError']for x in final if tuple(x['group'])==k and np.all(valid[x['ids']])]
   med,p90=(float(np.median(xx)),float(np.quantile(xx,.9)))if len(xx)>=12 else(999.,999.)
   if med>MED or p90>P90:bad.append(k)
   else:finalGroups.append({'group':list(k),'n':len(xx),'median':med,'p90':p90})
  for k in bad:kill(k);groupside.discard(k)
  if not bad and seam(False)['maxPremultRGBAError']<=1e-7:break
 A=np.zeros((2,H,W,4),'<f2');good=(tex>=0)&valid[np.maximum(tex,0)]
 for z in [0,1]:
  for g in np.unique(owner[z][good[z]]):
   if(g,z)not in groupside:good[z][owner[z]==g]=False
 A[good]=values[tex[good]];assert np.all(A[~good]==0)and np.all(A[good][:,3]==1)
 sourceReceipt={'priorAtlasSHA256':meta['sha256'],'priorChartReceiptSHA256':meta['chartReceiptSHA256'],'newCaptureDigest':info['inputDigest'],'canonicalGeometry':lock['canonicalGeometry'],'sourceEntries':rowproof,'positionsMaxPackedErrorM':maxerr,'oldValidTexels':int(mask.sum()),'mappedOldValidTexels':int((tex>=0).sum()),'ambiguousRejectedTexels':int(amb.sum()),'chartIslands':len(groups),'uniquePhysicalTexelJobs':len(jobs)}
 (out/'chart-reconstruction-receipt.json').write_bytes(enc(sourceReceipt))
 (out/'independent-evidence.json').write_bytes(enc({'visibility':visibility,'local':ev0,'stages':stages,'lastHoldout':final,'finalGroups':finalGroups}))
 seam1=seam(False);(out/'seam-receipt.json').write_bytes(enc(seam1))
 guard={'inputDigest':info['inputDigest'],'canonicalGeometry':lock['canonicalGeometry'],'primaryPaths':len(active)*spp,'samplesPerTexel':spp,'independentHoldoutSpp':192,'thresholds':{'median':MED,'p90':P90,'min':12},'validTexels':int(good.sum()),'acceptedChartSides':len(groupside),'sourceReceiptSHA256':sha((out/'chart-reconstruction-receipt.json').read_bytes()),'evidenceSHA256':sha((out/'independent-evidence.json').read_bytes()),'coplanarSeamReceiptSHA256':sha((out/'seam-receipt.json').read_bytes()),'priorStrictGuardReceiptSHA256':meta.get('guardReceiptSHA256'),'seconds':round(time.monotonic()-t0,2),'method':'Exact existing bound texture UV center receivers, prior accepted physical mask only, current source BVH observer visibility, 128-spp new cosine four-bounce physical irradiance, independent local+3 holdouts with original thresholds and exact premultiplied shared-edge rejection. Zero invalid / fallback to measured new SH; no old radiance retained.'}
 (out/'guard-report.json').write_bytes(enc(guard));raw=A.tobytes();z=gzip.compress(raw,6,mtime=0);(out/'contact-atlas.bin.gz').write_bytes(z)
 new={**meta,'sha256':sha(z),'rawHash':sha(raw),'inputDigest':info['inputDigest'],'canonicalGeometry':lock['canonicalGeometry'],'chartReceiptSHA256':guard['sourceReceiptSHA256'],'guardReceiptSHA256':sha((out/'guard-report.json').read_bytes()),'coplanarSeamReceiptSHA256':guard['coplanarSeamReceiptSHA256'],'priorStrictGuardReceiptSHA256':guard['priorStrictGuardReceiptSHA256'],'validTexels':guard['validTexels']}
 (out/'contact-atlas.json').write_bytes(enc(new));print('NEW CONTACT CHART PASS',guard,flush=True)
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('site');q.add_argument('mode');q.add_argument('capture');q.add_argument('out');q.add_argument('--threads',type=int,default=4);q.add_argument('--spp',type=int,default=128);z=q.parse_args();main(z.site,z.mode,z.capture,z.out,z.threads,z.spp)
