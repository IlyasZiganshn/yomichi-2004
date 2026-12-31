#!/usr/bin/env python3
"""Selective native wall GI refinement: actual source triangles, physical E/pi,
metric chart pitch <=10 cm, strict independent FP16 interpolation heldouts, exact
fallback for all rejected/unselected groups. No changes to scene/material/UV.
Prepare/preflight is CPU-only; trace requires explicit existing exact BVH + native binaries.
"""
from pathlib import Path
import argparse,collections,gzip,hashlib,json,math,shutil,struct,subprocess,sys
import numpy as np
D=Path(__file__).resolve().parent
MAGIC2=0x32534659;MAGIC3=0x33534659;PITCH=.10;MAX_JOBS=100000;LUMA=np.array([.2126,.7152,.0722])
OLD=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);JOB=np.dtype([('id','<i4'),('side','<i4'),('u','<f4'),('v','<f4')]);VIS=np.dtype([('eye','<f4',3),('p','<f4',3),('face','<u4')]);assert JOB.itemsize==16 and VIS.itemsize==28
# Genuine authored room viewpoints, not invented highlights. Correspond exact V5/V6 action/capture sites.
# Room anchor Hoshino workroom center extra is within old [3.66,3.18]–[9.44,11.42] extent.
ANCHORS={'Hoshino counter':[6.15,1.40,4.96],'Hoshino workroom':[6.60,1.55,8.50], 'Moriyama counter':[-17.26,1.55,-60.055], 'Moriyama bench':[-19.08,1.65,-59.425], 'Weaver loom':[-17.46,1.5,-52.16], 'Tada kitchen':[6.79,1.55,-57.96], 'Komatsu stockroom':[-4.26,1.63,-69.45]}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();load=lambda p:json.loads(Path(p).read_text());enc=lambda x:json.dumps(x,indent=2,ensure_ascii=False)+'\n'
def geom(raw):return np.frombuffer(gzip.decompress((raw/'scene.bin.gz').read_bytes()),OLD).reshape(-1,3)
def coarse(path,V):
 b=gzip.decompress(path.read_bytes());m,N,K,S,C=struct.unpack_from('<5I',b);assert m==MAGIC2 and N==len(V) and S==14 and C==64 and len(b)==20+4*K+math.ceil(K/C)*S*S*C*8
 ids=np.frombuffer(b,'<u4',K,20);A=np.frombuffer(b,'<f2',offset=20+4*K).reshape(-1,S*C,4);assert len(np.unique(ids))==K and ids.max()<N
 return ids,A,S,C
def normal(P):
 n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);return n/np.maximum(1e-20,np.linalg.norm(n,axis=1))[:,None]
def prepare(raw,baseField):
 V=geom(raw);ids,A,S,C=coarse(baseField,V);P=V['p'][ids].astype(float);N=normal(P);center=P.mean(1);edge=np.linalg.norm(P-np.roll(P,1,axis=1),axis=2).max(axis=1);active=(V['flag'][ids,0]==0)&(abs(N[:,1])<.15)&(edge>1.0)&(center[:,1]>.15)&(center[:,1]<4.6)
 # Side facing actual observer + distance. Expand to physically connected coplanar
 # source-wall triangles, not nearby parallel surfaces/client-facing texture noise.
 facing={};
 for i in np.where(active)[0]:
  matches=[]
  for name,eye in ANCHORS.items():
   q=np.array(eye)-center[i];
   if np.linalg.norm(q)<4.5 and q@N[i]>.10:matches.append(name)
  if matches:facing[i]=matches
 Q=np.rint(P/.00005).astype('i8');byedge=collections.defaultdict(list);parent=np.arange(len(ids))
 def rt(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=int(parent[i])
  return i
 for i in np.flatnonzero(active):
  for j,k in [(0,1),(1,2),(2,0)]:
   e=tuple(sorted([tuple(Q[i,j]),tuple(Q[i,k])]))
   for old in byedge[e]:
    if N[i]@N[old]>.9999 and np.max(abs((P[old]-P[i,0])@N[i]))<.0005:parent[rt(i)]=rt(old)
   byedge[e].append(i)
 components=collections.defaultdict(list)
 for i in np.flatnonzero(active):components[rt(i)].append(int(i))
 oldToMixed=np.cumsum(V['flag'][:,0]!=-1)-1
 groups=[];vis=[];jobs=0
 # Exact physical selection sorted deterministic by source triangle ID. A group uses
 # one S so all shared edge positions align, including across material boundaries.
 for indices in sorted(components.values(),key=lambda g:int(ids[min(g)])):
  selected=[i for i in indices if i in facing]
  if not selected:continue
  s=int(math.ceil(float(edge[indices].max())/PITCH))+1
  count=s*(s+1)//2*len(indices)
  if s>128 or count>40000:continue
  if jobs+count>MAX_JOBS:raise RuntimeError('native chart pilot exceeded explicit sample budget')
  group={'id':len(groups),'rows':indices,'triIds':[int(ids[i]) for i in indices],'mixedIds':[int(oldToMixed[ids[i]]) for i in indices],'size':s,'maxEdgeMeters':float(edge[indices].max()),'metricPitchMeters':float(edge[indices].max()/(s-1)),'primaryJobs':count,'anchors':sorted(set(sum([facing[i]for i in selected],[]))),'visOffset':len(vis)}
  for i in selected:
   for name in facing[i]:
    for u,v in [(1/3,1/3),(.15,.15),(.15,.7),(.7,.15)]:
     pos=P[i,0]+u*(P[i,1]-P[i,0])+v*(P[i,2]-P[i,0]);vis.append((ANCHORS[name],pos,int(oldToMixed[ids[i]])))
  group['visCount']=len(vis)-group['visOffset'];assert group['visCount']>0;groups.append(group);jobs+=count
 info={'version':1,'geometrySHA256':sha(raw/'scene.bin.gz'),'baseFieldSHA256':sha(baseField),'triCount':len(V),'coarseCharts':len(ids),'groups':groups,'candidateTriangles':sum(len(g['triIds']) for g in groups),'candidateJobs':jobs,'visibilityJobs':len(vis),'metricPitchMaxMeters':PITCH,'anchors':ANCHORS}
 return info,np.asarray(vis,dtype=VIS),V,ids,A,S,C

def grid(s):
 iy,ix=np.where(np.indices((s,s)).sum(0)<=s-1);return iy,ix,ix.astype(np.float64)/(s-1),iy.astype(np.float64)/(s-1)
def job(i,u,v):
 a=np.empty(len(u),JOB);a['id']=i;a['side']=1;a['u']=u;a['v']=v;return a

def chart_from_samples(s,rgb):
 iy,ix,*_=grid(s);assert len(rgb)==len(iy);A=np.zeros((s,s,4),'<f2');A[iy,ix,:3]=rgb.astype('<f2');A[iy,ix,3]=1
 off=iy+ix<s-1;A[s-1-iy[off],s-1-ix[off]]=A[iy[off],ix[off]]
 # Actual triangle's diagonal edge is sampled through a bilinear pixel footprint.
 # Extrapolate only non-physical filter-guard texels using real neighbor values,
 # as original YFS2; diagonal physical values remain unchanged.
 for x in range(s-1):
  y=s-2-x;A[y+1,x+1,:3]=(A[y+1,x,:3].astype('f4')+A[y,x+1,:3].astype('f4')-A[y,x,:3].astype('f4')).astype('<f2')
 assert np.isfinite(A).all();return A

def interp(A,u,v):
 S=len(A);x=np.clip(u,0,1)*(S-1);y=np.clip(v,0,1)*(S-1);ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);jx=np.minimum(ix+1,S-1);jy=np.minimum(iy+1,S-1);a=x-ix;b=y-iy
 return (A[iy,ix,:3].astype(float)*(1-a[:,None])*(1-b[:,None])+A[iy,jx,:3].astype(float)*a[:,None]*(1-b[:,None])+A[jy,ix,:3].astype(float)*(1-a[:,None])*b[:,None]+A[jy,jx,:3].astype(float)*a[:,None]*b[:,None])
def oldchart(A,i,S,C):
 y,x=divmod(i,C);return A[y*S:y*S+S,x*S:x*S+S].copy()
def metric(pred,actual):
 a=actual@LUMA;er=np.abs((pred-actual)@LUMA)/np.maximum(.025,np.abs(a));return float(np.median(er)),float(np.quantile(er,.9)),er

def seam_error(V,ws,atlas):
 # Exact source shared endpoints. Compare continuous bilinear FP16 interpolation
 # at off-grid edge locations in actual world coordinates, not equal array indices.
 byedge=collections.defaultdict(list);maxErr=0.;checks=0
 for w in ws:
  P=V['p'][w['old']].astype(float);Q=np.rint(P/.00005).astype('i8')
  for j,k in [(0,1),(1,2),(2,0)]:
   a,b=tuple(Q[j]),tuple(Q[k]);key=tuple(sorted([a,b]));byedge[key].append((w['row'],j,k,a<=b))
 for edge,rows in byedge.items():
  if len(rows)!=2:continue
  tt=np.linspace(0,1,19);pred=[]
  for row,j,k,ordered in rows:
   t=tt if ordered else 1-tt;uv=np.zeros((len(t),3));uv[:,j]=1-t;uv[:,k]=t;pred.append(interp(atlas[row],uv[:,1],uv[:,2]))
  checks+=len(tt);maxErr=max(maxErr,float(np.max(np.abs(pred[0]-pred[1])/np.maximum(.025,np.maximum(np.abs(pred[0]),np.abs(pred[1]))))))
 return maxErr,checks

def pack_atlas(ids,charts):
 # Variable chart rect with one replicated filter gutter, preserves exact original
 # old/coarse bytes in each chart interior. No new texture unit or mip chain.
 W=2048;entries=np.zeros((len(ids),4),'<u4');x=y=rowh=0;rects=[]
 for i in sorted(range(len(ids)),key=lambda i:(-len(charts[i]),int(ids[i]))):
  s=len(charts[i]);size=s+2
  if x+size>W:y+=rowh;x=rowh=0
  entries[i]=(int(ids[i]),x+1,y+1,s);rects.append((i,x,y));x+=size;rowh=max(rowh,size)
 H=y+rowh;assert H<=2048;A=np.zeros((H,W,4),'<f2')
 for i,x,y in rects:
  s=len(charts[i]);A[y:y+s+2,x:x+s+2]=np.pad(charts[i],((1,1),(1,1),(0,0)),mode='edge');assert np.array_equal(A[y+1:y+s+1,x+1:x+s+1],charts[i])
 return entries,A

def read_yfs3(path):
 b=gzip.decompress(path.read_bytes());m,N,K,W,H=struct.unpack_from('<5I',b);assert m==MAGIC3 and K>0 and W<=2048 and H<=2048 and len(b)==20+K*16+W*H*8
 E=np.frombuffer(b,'<u4',K*4,20).reshape(K,4);A=np.frombuffer(b,'<f2',offset=20+K*16).reshape(H,W,4);assert np.isfinite(A).all() and len(np.unique(E[:,0]))==K
 occupied=np.zeros((H,W),bool)
 for id,x,y,s in E:
  assert id<N and 1<=x and 1<=y and 2<=s<=128 and x+s<W and y+s<H and not np.any(occupied[y-1:y+s+1,x-1:x+s+1]);occupied[y-1:y+s+1,x-1:x+s+1]=True
 return N,E,A

def trace(raw,cap,legacy,exe,visExe,out,spp,threads):
 out.mkdir(parents=True,exist_ok=False);assert 'fine' in exe.name,'fine receiver needs independently rotated angular primary/holdout sequence';lock=load(cap/'optical-lock.json');r=load(cap/'capture-report.json');leg=load(legacy/'legacy-field-report.json');assert r['canonicalGeometry']==lock['canonicalGeometry'] and r['geometryDigest']==leg['inputDigest'] and leg['hashes']['surface-field.bin.gz']==sha(legacy/'surface-field.bin.gz')
 # Full native geometry lock recomputation, source native helper is colocated in authoring/kitahashi/native.
 native=Path(__file__).resolve().parent.parent/'native'
 if native.is_dir():sys.path.insert(0,str(native));from geometry_lock import optical_lock;assert optical_lock(raw)['canonicalGeometry']==lock['canonicalGeometry']
 else:raise RuntimeError('execute from authoritative source-v6 authoring/kitahashi/lighting-v6, native sibling missing')
 info,vis,V,ids,coarseA,CS,CC=prepare(raw,legacy/'surface-field.bin.gz');info.update({'canonicalGeometry':lock['canonicalGeometry'],'inputDigest':r['geometryDigest'],'spp':spp,'holdoutSpp':256});(out/'layout.json').write_text(enc(info));vis.tofile(out/'visibility.jobs');
 subprocess.run(list(map(str,[visExe,'visibility',cap,out/'visibility.jobs',out/'visibility.raw',64,threads,910])),check=True);visibility=np.fromfile(out/'visibility.raw','u1');assert len(visibility)==len(vis) and np.all(visibility<=1)
 groups=[g for g in info['groups'] if visibility[g['visOffset']:g['visOffset']+g['visCount']].any()];assert groups,'No genuinely visible source wall group'
 primaryJobs=[];holdJobs=[];work=[]
 for g in groups:
  s=g['size'];iy,ix,u,v=grid(s)
  for row,old,mixed in zip(g['rows'],g['triIds'],g['mixedIds']):
   start=sum(len(a)for a in primaryJobs);primaryJobs.append(job(mixed,u,v));rng=np.random.default_rng(int(old)+47053);a=rng.random((32,2));flip=a.sum(1)>1;a[flip]=1-a[flip];hu=a[:,0];hv=a[:,1];
   # Additional independent points along all actual shared edges, including diagonal.
   t=(np.arange(5)+.5)/5;hu=np.r_[hu,t,np.zeros(5),t];hv=np.r_[hv,np.zeros(5),t,1-t];hstart=sum(len(a)for a in holdJobs);holdJobs.append(job(mixed,hu,hv));work.append({'group':g['id'],'row':row,'old':old,'mixed':mixed,'S':s,'primaryOffset':start,'primaryCount':len(u),'holdOffset':hstart,'holdCount':len(hu),'vis':int(visibility[g['visOffset']:g['visOffset']+g['visCount']].sum())})
 P=np.concatenate(primaryJobs);H=np.concatenate(holdJobs);P.tofile(out/'primary.jobs');H.tofile(out/'holdout.jobs');assert len(P)<=MAX_JOBS and spp>=96
 subprocess.run(list(map(str,[exe,cap,out/'primary.jobs',out/'primary.raw',spp,threads,271828])),check=True)
 subprocess.run(list(map(str,[exe,cap,out/'holdout.jobs',out/'holdout.raw',256,threads,314159])),check=True)
 R=np.fromfile(out/'primary.raw','<f4').reshape(-1,4);T=np.fromfile(out/'holdout.raw','<f4').reshape(-1,4);assert len(R)==len(P) and len(T)==len(H) and np.isfinite(R).all() and np.isfinite(T).all() and (R>=0).all() and (T>=0).all()
 # Weld only same physical world xyz, same actual oriented face, within one coplanar component.
 # This joins independent measurements at shared edges; no visual blur or fake ambient.
 allCharts=[oldchart(coarseA,i,CS,CC) for i in range(len(ids))];coverage=[];accepted=[];allWork={g['id']:[w for w in work if w['group']==g['id']] for g in groups}
 for g in groups:
  ws=allWork[g['id']];s=g['size'];iy,ix,u,v=grid(s);phys=[];rgb=[];rr=[]
  for w in ws:
   p=V['p'][w['old']].astype(float);positions=p[0]+u[:,None]*(p[1]-p[0])+v[:,None]*(p[2]-p[0]);phys.append(np.rint(positions/.00005).astype('i8'));rgb.append(R[w['primaryOffset']:w['primaryOffset']+w['primaryCount'],:3]);rr.append(w['row'])
  pp=np.concatenate(phys);rgb=np.concatenate(rgb).astype(float);_,inv,cnt=np.unique(pp,axis=0,return_inverse=True,return_counts=True);summ=np.zeros((len(cnt),3),float);np.add.at(summ,inv,rgb);rgb=(summ/cnt[:,None])[inv];duplicate=int((cnt>1).sum());atlas={row:chart_from_samples(s,rgb[k*len(u):(k+1)*len(u)]) for k,row in enumerate(rr)}
  er0=[];er1=[];evidence=[]
  for w in ws:
   i=w['row'];j=w['holdOffset'];n=w['holdCount'];hu=H['u'][j:j+n];hv=H['v'][j:j+n];actual=T[j:j+n,:3].astype(float);old=interp(allCharts[i],hu,hv);new=interp(atlas[i],hu,hv);_,_,a=metric(old,actual);_,_,b=metric(new,actual);er0.extend(a.tolist());er1.extend(b.tolist());evidence.append({'row':i,'old':w['old'],'holdOffset':j,'holdCount':n,'oldMedian':float(np.median(a)),'newMedian':float(np.median(b))})
  med0,p900=float(np.median(er0)),float(np.quantile(er0,.9));med1,p901=float(np.median(er1)),float(np.quantile(er1,.9));
  # Strict group-level independent heldout: actual finer field must beat coarse in
  # at least one aggregate criterion, without sacrificing the other. Rejected group
  # keeps all original YFS2 bytes, never interpolates unmeasured geometry.
  seam,checks=seam_error(V,ws,atlas);ok=seam<=.003 and med1<=.18 and p901<=.45 and med1<=med0+.01 and p901<=p900+.02 and (med1<=med0*.9 or p901<=p900*.9)
  if ok:
   for row,a in atlas.items():allCharts[row]=a
   accepted.append(g['id'])
  coverage.append({'group':g['id'],'oldTriIds':g['triIds'],'size':s,'metricPitchMeters':g['metricPitchMeters'],'visibilityHits':ws[0]['vis'],'sharedActualTexelGroups':duplicate,'seamRelativeMax':seam,'seamSamples':checks,'heldoutCount':len(er1),'oldMedian':med0,'oldP90':p900,'newMedian':med1,'newP90':p901,'accepted':ok,'perTriangle':evidence})
 assert accepted,'All measured fine wall groups failed independent heldout; retain original YFS2'
 entries,A=pack_atlas(ids,allCharts);ship=out/'shipping-legacy';ship.mkdir();
 for f in ['light.bin.gz','leaf-back.bin.gz','receiver-seam-audit.json']:shutil.copyfile(legacy/f,ship/f)
 f=ship/'surface-field.bin.gz';rawbytes=struct.pack('<5I',MAGIC3,len(V),len(ids),A.shape[1],A.shape[0])+entries.tobytes()+A.tobytes();f.write_bytes(gzip.compress(rawbytes,compresslevel=6,mtime=0));N,E,B=read_yfs3(f);assert N==len(V) and np.array_equal(E,entries) and np.array_equal(A,B)
 acceptedRows={row for g in groups if g['id']in accepted for row in g['rows']}
 for i,(id,x,y,s) in enumerate(E):
  assert np.array_equal(B[y:y+s,x:x+s],allCharts[i]);
  if i not in acceptedRows:assert s==14 and np.array_equal(B[y:y+s,x:x+s],oldchart(coarseA,i,CS,CC))
 report={'version':1,'status':'PASS','canonicalGeometry':lock['canonicalGeometry'],'inputDigest':r['geometryDigest'],'sourceSceneSHA256':sha(raw/'scene.bin.gz'),'coarseFieldSHA256':sha(legacy/'surface-field.bin.gz'),'coarseReportSHA256':sha(legacy/'legacy-field-report.json'),'nativeBinarySHA256':sha(exe),'visibilityBinarySHA256':sha(visExe),'nativeJobsSHA256':{n:sha(out/n) for n in ['primary.jobs','primary.raw','holdout.jobs','holdout.raw','visibility.jobs','visibility.raw','layout.json']},'primaryPaths':len(P)*spp,'holdoutPaths':len(H)*256,'primarySPP':spp,'holdoutSPP':256,'acceptedGroups':accepted,'acceptedTriangleCount':len(acceptedRows),'exactCoarseFallbackCount':len(ids)-len(acceptedRows),'atlasWidth':int(A.shape[1]),'atlasHeight':int(A.shape[0]),'fieldSHA256':sha(f),'coverage':coverage,'work':work}
 (out/'native-wall-report.json').write_text(enc(report));leg=dict(leg);leg['hashes']=dict(leg['hashes'],**{'surface-field.bin.gz':sha(f)});leg['fineWallAtlas']={'encoding':'YFS3 variable exact metric native chart','reportSHA256':sha(out/'native-wall-report.json'),'acceptedTriangleCount':len(acceptedRows),'coarseFieldSHA256':report['coarseFieldSHA256']};(ship/'legacy-field-report.json').write_text(enc(leg));shutil.copyfile(out/'native-wall-report.json',ship/'native-wall-report.json');print('Fine native wall accepted groups',len(accepted),'triangles',len(acceptedRows),'paths',report['primaryPaths'],'coarse fallback',report['exactCoarseFallbackCount'],'bytes',f.stat().st_size)
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True);a=sp.add_parser('preflight');a.add_argument('raw',type=Path);a.add_argument('out',type=Path);a=sp.add_parser('trace');a.add_argument('raw',type=Path);a.add_argument('cap',type=Path);a.add_argument('legacy',type=Path);a.add_argument('legacyReceiver',type=Path);a.add_argument('chartVisibility',type=Path);a.add_argument('out',type=Path);a.add_argument('--spp',type=int,default=96);a.add_argument('--threads',type=int,default=3);q=p.parse_args()
 if q.cmd=='preflight':info,vis,*_=prepare(q.raw,q.raw/'surface-field.bin.gz');q.out.write_text(enc(info));print('Candidates',info['candidateTriangles'],'jobs',info['candidateJobs'],'rays @96',info['candidateJobs']*96,'actual visibility jobs',len(vis))
 else:trace(q.raw,q.cap,q.legacy,q.legacyReceiver,q.chartVisibility,q.out,q.spp,q.threads)
