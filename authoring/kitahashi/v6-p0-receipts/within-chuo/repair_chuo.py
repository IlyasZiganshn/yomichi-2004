"""Guarded exact physical material overlap repair from independent world pair dump.
For actual opposite-facing material sheets: split only geometrically proven
paired polygon into single-sided primitive (actual opposing face retained).
For actual same-facing: remove only proven intersection from explicitly
identified substrate; retain actual finish and all original exterior shape.
All clipping in world projection then barycentric source attributes. Source
byte prefix, textures/materials, unaffected face attrs exact. No blanket
offset/cull, no geometry approximation, no input modification.
"""
from pathlib import Path
import json,struct,copy,math,hashlib,argparse,collections
import numpy as np
P=argparse.ArgumentParser();P.add_argument('runtime',type=Path);P.add_argument('audit',type=Path);P.add_argument('pairs',type=Path);P.add_argument('policy',type=Path);P.add_argument('out',type=Path);P.add_argument('--side-band',type=float,default=.00003);P.add_argument('--same-band',type=float,default=.00015);a=P.parse_args();assert 0<a.side_band<=.00015 and 0<a.same_band<=.002;root=a.runtime/'imports';O=a.out;O.mkdir(parents=True,exist_ok=True)
D=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);Q=np.dtype([('a','<u4'),('b','<u4'),('exactArea','<f4'),('maxSep','<f4'),('dot','<f4')]);tr=np.memmap(a.audit/'world-triangles.bin',D,mode='r');pairs=np.memmap(a.pairs,Q,mode='r');ex=json.load(open(a.audit/'extraction.json'));lock=json.load(open(a.policy));models={q['id']:q['url']for q in json.load(open(root/'placements.json'))['models']};sha=lambda b:hashlib.sha256(b).hexdigest()
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def glb(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];ln,tag=struct.unpack_from('<II',b,20+n);assert tag==0x004e4942;return b,json.loads(b[20:20+n]),bytearray(b[28+n:28+n+ln])
def ac(j,b,i):
 q=j['accessors'][i];v=j['bufferViews'][q['bufferView']];d=DM[q['type']];dt=np.dtype(DT[q['componentType']]);assert not q.get('sparse')
 return np.ndarray((q['count'],d),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+q.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*d),dt.itemsize)).copy()
def append(j,b,i,z,target,component=None):
 q=copy.deepcopy(j['accessors'][i]);q['componentType']=q['componentType'] if component is None else component;z=np.ascontiguousarray(z,dtype=np.dtype(DT[q['componentType']]));b.extend(b'\0'*(-len(b)%4));off=len(b);bb=z.tobytes();b.extend(bb);q['bufferView']=len(j['bufferViews']);q['count']=len(z);q.pop('byteOffset',None);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(bb),'target':target})
 if 'min'in q:q['min']=z.min(0).tolist()
 if 'max'in q:q['max']=z.max(0).tolist()
 j['accessors'].append(q);return len(j['accessors'])-1
def pack(j,b):
 b.extend(b'\0'*(-len(b)%4));j['buffers'][0]['byteLength']=len(b);t=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();t+=b' '*(-len(t)%4);return struct.pack('<4s4I',b'glTF',2,28+len(t)+len(b),len(t),0x4e4f534a)+t+struct.pack('<2I',len(b),0x004e4942)+b
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
def signed(p):
 if len(p)<3:return 0.
 return float(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))*.5)
def clean(p):
 r=[]
 for v in p:
  if not r or np.linalg.norm(v-r[-1])>1e-10:r.append(v)
 if len(r)>1 and np.linalg.norm(r[0]-r[-1])<1e-10:r.pop()
 p=np.asarray(r,dtype='f8').reshape(-1,2);return p if len(p)>=3 and abs(signed(p))>1e-12 else np.empty((0,2),'f8')
def half(p,fn):
 if not len(p):return p
 out=[];x=p[-1];dx=fn(x)
 for y in p:
  dy=fn(y)
  if (dx>=0)!=(dy>=0):
   if abs(dx-dy)>1e-20:out.append(x+(y-x)*(dx/(dx-dy)))
  if dy>=0:out.append(y)
  x=y;dx=dy
 return clean(out)
BASE=np.array([[0.,0.],[1.,0.],[0.,1.]])
def clip_convex(p,c):
 if signed(c)<0:c=c[::-1]
 for x,y in zip(c,np.roll(c,-1,axis=0)):
  p=half(p,lambda z:cross2(y-x,z-x))
  if not len(p):break
 return p
def difference(p,c):
 # Disjoint convex outside pieces + exact intersection inside.
 if signed(c)<0:c=c[::-1]
 out=[];t=p
 for x,y in zip(c,np.roll(c,-1,axis=0)):
  z=half(t,lambda q:-cross2(y-x,q-x))
  if len(z):out.append(z)
  t=half(t,lambda q:cross2(y-x,q-x))
  if not len(t):break
 return out,t
def overlap_bary(A,B,eps=.00015):
 # Clip in target world plane's dominant actual axis. Project onto source
 # face barycentric simplex, cut at the measured ±eps true coplanarity band.
 A=np.asarray(A,'f8');B=np.asarray(B,'f8');n=np.cross(A[1]-A[0],A[2]-A[0]);m=np.cross(B[1]-B[0],B[2]-B[0]);n/=max(np.linalg.norm(n),1e-20);m/=max(np.linalg.norm(m),1e-20);ax=abs(n).argmax();u,v=(ax+1)%3,(ax+2)%3
 if abs(m[ax])<.001:return np.empty((0,2),'f8')
 A2=A[:,[u,v]];B2=B[:,[u,v]];p=clip_convex(A2,B2);da=n@A[0];db=m@B[0]
 def sep(q):
  za=(da-n[u]*q[0]-n[v]*q[1])/n[ax];zb=(db-m[u]*q[0]-m[v]*q[1])/m[ax];return (za-zb)*abs(n[ax])
 p=half(p,lambda q:eps-sep(q));p=half(p,lambda q:eps+sep(q))
 if not len(p):return p
 E=np.stack([A2[1]-A2[0],A2[2]-A2[0]],axis=0);bary=(p-A2[0])@np.linalg.inv(E)
 bary=clip_convex(bary,BASE);return bary if signed(bary)>=0 else bary[::-1]
# Source face map from exact extraction. Pair world indexes→actual model local
# primitive & triangle, repeated instances deduplicated by source face and mask.
meta={}
for p in ex['primitives']:
 if p['model'] in lock:meta.setdefault(p['model'],[]).append(p)
def primitive(mid,face):return next((p for p in meta[mid]if p['firstFace']<=face<p['firstFace']+p['faces']),None)
operations=collections.defaultdict(lambda:collections.defaultdict(lambda:{'cut':[],'side':[]}));sourcePairCounts=collections.Counter();policyMiss=[];partialOpp=[];rawPairs=collections.Counter()
for r in pairs:
 ia,ib=int(r['a']),int(r['b']);A,B=tr[ia],tr[ib];ow=ex['owners'][int(A['owner'])];mid=ow.get('model');
 if mid not in lock:continue
 assert A['owner']==B['owner'];ra,rb=primitive(mid,int(A['face'])),primitive(mid,int(B['face']));assert ra and rb
 fa=(ra['mesh'],ra['primitive'],int(A['face'])-ra['firstFace']);fb=(rb['mesh'],rb['primitive'],int(B['face'])-rb['firstFace']);ma=ex['materials'][int(A['material'])];mb=ex['materials'][int(B['material'])];assert ma['index']==ra['material']and mb['index']==rb['material'];rawPairs[mid]+=1
 if float(r['dot'])<0:
  # Strict actual opposing surface projection only; paired physical sides. 
  # Exact approved 150µm co-visible band; retain portions outside band.
  for G,H,f0,m0 in [(A,B,fa,ma),(B,A,fb,mb)]:
   if not m0['doubleSided']:continue
   p=overlap_bary(G['xyz'],H['xyz'],a.side_band)
   if len(p):operations[mid][f0]['side'].append(p);sourcePairCounts[(mid,'opposed')]+=1
  if float(r['maxSep'])>a.side_band:partialOpp.append({'model':mid,'a':fa,'b':fb,'maxWorldSeparationM':float(r['maxSep'])})
 else:
  rules=lock[mid].get('sameFacing',[]);rule=next((z for z in rules if set(z['materials'])=={ma['label'],mb['label']}),None)
  if rule is None:
   policyMiss.append({'model':mid,'materialA':ma['label'],'materialB':mb['label'],'a':fa,'b':fb,'area':float(r['exactArea'])});continue
  if rule['keep']=='smaller':
   av=np.linalg.norm(np.cross(A['xyz'][1]-A['xyz'][0],A['xyz'][2]-A['xyz'][0]));bv=np.linalg.norm(np.cross(B['xyz'][1]-B['xyz'][0],B['xyz'][2]-B['xyz'][0]))
   # Deterministic tie: rule explicit fallback material when equal.
   keepA=av<bv-1e-8 or (abs(av-bv)<=1e-8 and ma['label']==rule['tieKeep'])
  else:keepA=ma['label']==rule['keep'];assert rule['keep'] in (ma['label'],mb['label'])
  G,H,f0=(B,A,fb)if keepA else(A,B,fa);p=overlap_bary(G['xyz'],H['xyz'],a.same_band)
  if len(p):operations[mid][f0]['cut'].append(p);sourcePairCounts[(mid,'same')]+=1
# Deduplicate all source-local polygon masks from repeated instances.
def polykey(p):
 q=np.round(p,11);a=min(range(len(q)),key=lambda i:tuple(q[i]));return tuple(np.roll(q,-a,axis=0).ravel())
def unique(p):return list({polykey(x):x for x in p}.values())
receipts=[]
for mid,cfg in lock.items():
 rel=models[mid];raw,j,b=glb(root/rel);assert sha(raw)==cfg['sha256'],(mid,sha(raw));oj=copy.deepcopy(j);ob=b.copy();op=operations[mid];changed=0;kept=0;before=0;after=0;removedArea=sideArea=0.;sourceCuts=0;sourceSides=0;proof=[];matcache={};tinyRoundoff=[]
 for meshno,mesh in enumerate(j['meshes']):
  out=[]
  for pi,p in enumerate(oj['meshes'][meshno]['primitives']):
   faceops={f:ops for (m,k,f),ops in op.items()if m==meshno and k==pi};I=ac(oj,ob,p['indices']).reshape(-1,3).astype('i8');before+=len(I);assert p.get('mode',4)==4 and not p.get('targets')
   if not faceops:out.append(copy.deepcopy(p));after+=len(I);continue
   at=p['attributes'];V={name:ac(oj,ob,aid)for name,aid in at.items()};baseN=len(V['POSITION']);E={name:[]for name in at};ixDouble=[];ixSingle=[];maxResidual=0;vcache={}
   def newvert(f,q):
    w=np.array([1-q[0]-q[1],q[0],q[1]],'f8');i=int(w.argmax())
    if w[i]>=1-1e-10:return int(I[f,i])
    key=(f,*np.round(q,12))
    if key in vcache:return vcache[key]
    k=baseN+len(E['POSITION']);vcache[key]=k
    for name,aid in at.items():
     vals=V[name][I[f]];z=w@vals.astype('f8');aq=oj['accessors'][aid];dt=np.dtype(DT[aq['componentType']])
     if name in ('NORMAL','TANGENT'):
      if name=='NORMAL':z=z/max(1e-20,np.linalg.norm(z))
      else:
       assert np.all(np.sign(vals[:,3])==np.sign(vals[0,3]));z[:3]/=max(1e-20,np.linalg.norm(z[:3]));z[3]=vals[0,3]
      if np.issubdtype(dt,np.integer):
       if name=='NORMAL':z=np.rint(z*np.iinfo(dt).max)
       else:z[:3]=np.rint(z[:3]*np.iinfo(dt).max)
     if np.issubdtype(dt,np.integer):z=np.rint(z)
     E[name].append(np.asarray(z,dtype=dt))
    return k
   def tri_poly(f,p,d):
    if signed(p)<0:p=p[::-1]
    for k in range(1,len(p)-1):
     z=p[[0,k,k+1]]
     if abs(signed(z))<=1e-11:continue
     ids=[newvert(f,q)for q in z];xyz=np.array([V['POSITION'][i]if i<baseN else E['POSITION'][i-baseN]for i in ids],dtype='f8');A=V['POSITION'][I[f]].astype('f8')
     g=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]);orig=np.cross(A[1]-A[0],A[2]-A[0]);actual=np.linalg.norm(g)*.5;expected=abs(signed(z))*np.linalg.norm(orig)
     world=(xyz+np.array([57.16,.075,20.95])).astype('f4').astype('f8');worldArea=np.linalg.norm(np.cross(world[1]-world[0],world[2]-world[0]))*.5
     if len(set(ids))<3 or actual<=1.5e-10 or np.dot(g,orig)<=0:
      tol=2e-8
      assert expected<=tol,(mid,pi,f,actual,expected,worldArea,float(np.dot(g,orig)));tinyRoundoff.append({'primitive':pi,'sourceFace':f,'expectedAreaM2':float(expected),'actualAreaM2':float(actual),'worldAreaM2':float(worldArea),'signedDot':float(np.dot(g,orig))});continue
     d.append(ids)
   for f in range(len(I)):
    if f not in faceops:ixDouble.append(I[f].tolist());kept+=1;continue
    masks=faceops[f];parts=[BASE.copy()];removed=0.;side=[]
    for c in unique(masks['cut']):
     nxt=[]
     for p0 in parts:
      outside,inside=difference(p0,c);nxt.extend(outside);removed+=abs(signed(inside))
     parts=nxt
    for c in unique(masks['side']):
     nxt=[]
     for p0 in parts:
      outside,inside=difference(p0,c);nxt.extend(outside)
      if len(inside):side.append(inside)
     parts=nxt
    arD=sum(abs(signed(p0))for p0 in parts);arS=sum(abs(signed(p0))for p0 in side);residual=abs(arD+arS+removed-.5);maxResidual=max(maxResidual,residual);assert residual<2e-7,(mid,pi,f,arD,arS,removed)
    t=V['POSITION'][I[f]].astype('f8');area=np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))*.5;removedArea+=removed*2*area;sideArea+=arS*2*area
    if removed>1e-9:sourceCuts+=1
    if arS>1e-9:sourceSides+=1
    if arS<1e-12 and removed<1e-12 and abs(arD-.5)<1e-10:ixDouble.append(I[f].tolist())
    elif arD<1e-12 and removed<1e-12 and abs(arS-.5)<1e-10:ixSingle.append(I[f].tolist())
    else:
     for poly in parts:tri_poly(f,poly,ixDouble)
     for poly in side:tri_poly(f,poly,ixSingle)
    changed+=1;proof.append({'mesh':meshno,'primitive':pi,'sourceFace':f,'material':j['materials'][p['material']]['name'] if isinstance(p,dict) else oj['materials'][oj['meshes'][meshno]['primitives'][pi]['material']]['name'],'removedFraction':removed*2,'pairedSingleSideFraction':arS*2,'unchangedDoubleSideFraction':arD*2,'partitionResidual':residual})
   newAt={}
   for name,aid in at.items():
    vv=np.concatenate([V[name],np.asarray(E[name],dtype=V[name].dtype).reshape(-1,V[name].shape[1])]);assert np.array_equal(vv[:baseN],V[name]);newAt[name]=append(j,b,aid,vv,34962)
   nverts=len(V['POSITION'])+len(E['POSITION'])
   for side,idx in [(False,ixDouble),(True,ixSingle)]:
    if not idx:continue
    ng=copy.deepcopy(p);ng['attributes']=newAt;idx=np.asarray(idx,'i8').reshape(-1,1);ng['indices']=append(j,b,p['indices'],idx,34963,5123 if nverts<65535 else 5125)
    if side:
     mi=p['material'];assert oj['materials'][mi].get('doubleSided',False)
     if mi not in matcache:
      m=copy.deepcopy(oj['materials'][mi]);m['doubleSided']=False;m['name']=m.get('name','material')+' | proven paired physical side';matcache[mi]=len(j['materials']);j['materials'].append(m)
     ng['material']=matcache[mi]
    out.append(ng);after+=len(idx)//3
  mesh['primitives']=out
 if not changed:continue
 assert j.get('images')==oj.get('images') and j.get('textures')==oj.get('textures') and j['materials'][:len(oj['materials'])]==oj['materials'] and b[:len(ob)]==ob and j['nodes']==oj['nodes']
 new=pack(j,b);dst=O/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new)
 r={'model':mid,'path':rel,'inputSha256':sha(raw),'outputSha256':sha(new),'beforeFaces':before,'afterFaces':after,'affectedSourceFaces':changed,'sameFacingSubstrateFaces':sourceCuts,'singleSidedPhysicalFaces':sourceSides,'removedSubstrateLocalAreaM2':removedArea,'singleSidedLocalAreaM2':sideArea,'unaffectedSourceVerticesAndImagesExact':True,'noOffsets':True,'tinyFloat32RoundoffFragments':len(tinyRoundoff),'tinyFloat32RoundoffExpectedAreaM2':sum(x['expectedAreaM2']for x in tinyRoundoff),'tinyRoundoffDetails':tinyRoundoff,'partitionProof':proof,'materialOwnershipRules':cfg.get('sameFacing',[])};receipts.append(r);print(mid,{k:v for k,v in r.items()if k not in ('partitionProof','materialOwnershipRules','tinyRoundoffDetails')},flush=True)
(O/'exact-pair-repair-receipt.json').write_text(json.dumps({'models':receipts,'unresolvedSameFacingPolicyPairs':policyMiss,'oppositePairsBeyondSelectedBand':partialOpp,'rawPairCounts':dict(rawPairs),'sideBandM':a.side_band,'sameFacingBandM':a.same_band,'scope':'Actual exposed-group pair dump, exact projected physical patch clipping with source barycentric geometry/attrs. Same-facing cuts only explicit actual substrate; opposite only selected exact QA band paired portion into single sided clone. No input changes.'},indent=2));print('policy misses',len(policyMiss),'opposite beyond selected band',len(partialOpp))
