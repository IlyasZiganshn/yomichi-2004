"""Repair only QA-confirmed directly co-visible same-owner material surface pairs.
Same-facing: subtract only physically covered coplanar overlap from chosen backing/duplicate skin.
Opposite-facing: retain actual two sides and split only the common projected covered portions into explicit single-sided draws.
All other original positions, material definitions, textures and vertex charts retained; no blanket culling or shader offsets.
"""
from pathlib import Path
import csv,json,struct,copy,hashlib,collections,math,sys
import numpy as np
from modelio import GLB,Rotation
D=Path(__file__).resolve().parents[1];Q=D.parent/'qa-v6/final-geometry-audit';P=D/'verification/within-all';B=D.parent/'source-v6/authoring/kitahashi/assets/architecture';V=D.parent/'v6-authored/imports/architecture';O=D/'pack/within-owner-refined';O.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest();EPS=.00020
ex=json.loads((Q/'extraction.json').read_text());md=ex['materials'];own=ex['owners'];pairs=[r for r in csv.DictReader(open(P/'after-pairs.tsv'),delimiter='\t') if (int(r['orientation'])==1 or (int(r['flagsA'])|int(r['flagsB']))&4) and (float(r['exactArea'])>1e-6 or frozenset([md[int(r['matA'])]['label'],md[int(r['matB'])]['label']]) in [frozenset(['Scanned timber','Scanned grey roofing ceramic surface']),frozenset(['Scanned plaster','MAT_KK_Final_structure-upper_tin'])])]
dt=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);world=np.memmap(P/'after-selected.bin',dtype=dt,mode='r')
# Winner of actual same-facing overlay. Keep visible real ceramic tiles, metal/wood trim and rich actual source facing. Crop only coincident area of the subordinate material (the rest remains).
WIN={
 ('aki-hoshino','MAT_KK_Final_facade-copper-crown_cu_green','MAT_KK_Final_facade-copper-crown_cu_dark'):'MAT_KK_Final_facade-copper-crown_cu_dark',
 ('aki-kikuya','Scanned timber','Scanned grey roofing ceramic surface'):'Scanned grey roofing ceramic surface',
 ('aki-moriyama','MAT_KB_T_cladding-tin_tin','MAT_KB_T_structure-frame_alu'):'MAT_KB_T_structure-frame_alu',
 ('aki-hoshino','MAT_KK_Final_facade-copper-crown_cu_dark','Scanned plaster'):'MAT_KK_Final_facade-copper-crown_cu_dark',
 ('aki-hoshino','Scanned plaster','MAT_KK_Final_structure-upper_clapboard'):'MAT_KK_Final_structure-upper_clapboard',
 ('aki-hoshino','Scanned plaster','MAT_KK_Final_structure-upper_tin'):'MAT_KK_Final_structure-upper_tin',
 ('aki-hoshino','MAT_KK_Final_facade-copper-crown_cu_dark','MAT_KK_Final_facade-copper-ground_granite'):'MAT_KK_Final_facade-copper-ground_granite',
 ('aki-hoshino','MAT_KK_Final_facade-copper-crown_tin_trim','MAT_KK_Final_facade-copper-crown_cu_dark'):'MAT_KK_Final_facade-copper-crown_tin_trim',
 ('aki-komatsu','MAT_PF_Final_building_white','MAT_PF_Final_building_white_metal'):'MAT_PF_Final_building_white_metal',
 ('aki-hoshino','MAT_KK_Final_structure-upper_tin','MAT_KK_Final_roof-gable_tin'):'MAT_KK_Final_roof-gable_tin',
 ('aki-hoshino','MAT_KK_Final_structure-upper_tin_trim','MAT_KK_Final_roof-gable_tin_trim'):'MAT_KK_Final_roof-gable_tin_trim'
}
win={(m,frozenset([a,b])):w for (m,a,b),w in WIN.items()}
def edge(a,b,c):return (b[0]-a[0])*(c[...,1]-a[1])-(b[1]-a[1])*(c[...,0]-a[0])
def area(poly,axes):
 if len(poly)<3:return 0.
 q=poly[:,axes];z=np.roll(q,-1,axis=0);return abs(np.sum(q[:,0]*z[:,1]-z[:,0]*q[:,1]))*.5
def half2(poly,fn):
 if len(poly)<3:return np.zeros((0,2))
 d=fn(poly);out=[]
 for k in range(len(poly)):
  j=(k+1)%len(poly);u,v=poly[k],poly[j];a,b=d[k],d[j]
  if a>=-1e-11:out.append(u)
  if a>1e-11 and b<-1e-11 or a<-1e-11 and b>1e-11:out.append(u+(v-u)*(a/(a-b)))
 return np.asarray(out).reshape(-1,2)
def convex(T,U):
 # Project to actual dominant axis. Coplanar portion is bounded by both projected neighbour triangle and a microscopic plane-tolerance slab.
 N=np.cross(T[1]-T[0],T[2]-T[0]);N/=max(np.linalg.norm(N),1e-16);M=np.cross(U[1]-U[0],U[2]-U[0]);M/=max(np.linalg.norm(M),1e-16)
 ax=int(np.argmax(abs(N)));axes=[i for i in range(3)if i!=ax];p=U[:,axes];d0=N@T[0];d1=M@U[0]
 assert abs(M[ax])>.3
 def dist(q):return ((d0-q@N[axes])/N[ax]-(d1-q@M[axes])/M[ax])*abs(N[ax])
 p=half2(p,lambda q:EPS-dist(q));p=half2(p,lambda q:EPS+dist(q))
 if len(p)<3:return axes,None
 q=np.roll(p,-1,axis=0);s=np.sum(p[:,0]*q[:,1]-q[:,0]*p[:,1])
 if abs(s)<1e-13:return axes,None
 return axes,(p,1 if s>0 else -1)
def split(poly,a,b,s,axes):
 d=edge(a,b,poly[:,axes])*s;inside=[];outside=[]
 for k in range(len(poly)):
  j=(k+1)%len(poly);u,v=poly[k],poly[j];x,y=d[k],d[j]
  if x>=-1e-11:inside.append(u)
  if x<=1e-11:outside.append(u)
  if x>1e-11 and y<-1e-11 or x<-1e-11 and y>1e-11:
   z=u+(v-u)*(x/(x-y));inside.append(z);outside.append(z)
 return np.asarray(inside).reshape(-1,poly.shape[1]),np.asarray(outside).reshape(-1,poly.shape[1])
def partition(poly,region,axes):
 # A true partition: outside fragments plus overlap. No material below or beyond source clipping polygon.
 p,s=region;q=poly;outside=[];origA=area(poly,axes)
 for a,b in zip(p,np.roll(p,-1,axis=0)):
  if len(q)<3:break
  q,o=split(q,a,b,s,axes)
  if len(o)>=3 and area(o,axes)>1e-12:outside.append(o)
 if len(q)<3:return [poly],None,0.
 A=area(q,axes)
 if A<=1e-12:return [poly],None,0.
 # Use original vertex index when the partition covers the complete actual source face.
 if origA-A<max(1e-11,origA*1e-7):return [],poly,origA
 assert abs(origA-A-sum(area(v,axes)for v in outside))<max(1e-9,origA*2e-6),(origA,A)
 return outside,q,A
def save(j,buf,d):
 buf+=b'\0'*(-len(buf)%4);j['buffers'][0]['byteLength']=len(buf);a=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();a+=b' '*(-len(a)%4);d.write_bytes(struct.pack('<4sII',b'glTF',2,len(a)+len(buf)+28)+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
def repair(owner,recs):
 info=own[owner];mid=info['model'];src=D/'pack/within-owner'/(mid+'.glb');g=GLB(src);j=copy.deepcopy(g.j);buf=bytes(g.blob);prims=g.j['meshes'][0]['primitives'];assert len(g.j['meshes'])==len(g.j['nodes'])==1
 W=world[world['owner']==owner];W=W[np.argsort(W['face'])];assert len(W)==sum(g.j['accessors'][q['indices']]['count']//3 for q in prims) and np.array_equal(W['face'],np.arange(len(W)))
 # Verify source primitive boundaries and exact physical world placement against original QA. Weaver normal-only patch retains positions, faces and source material identity.
 transform=info['placement'];qrot=transform.get('quaternion',[0,math.sin(transform['yaw']/2),0,math.cos(transform['yaw']/2)]);R=Rotation.from_quat(qrot).as_matrix();sc=transform.get('scale',1);X=R@np.diag(np.repeat(sc,3)if np.isscalar(sc)else sc);tr=np.array(transform['position']);offset=0;base=[]
 for pi,q in enumerate(prims):
  I=g.attr(q['indices']).reshape(-1,3);P0=g.attr(q['attributes']['POSITION']);T=(P0@X.T+tr)[I];n=len(T);assert np.max(abs(T-W['xyz'][offset:offset+n]))<2e-5,(mid,pi,'source positions differ');assert all(md[int(m)]['label']==g.j['materials'][q['material']]['name'].removesuffix(' | actual paired physical side')for m in np.unique(W['material'][offset:offset+n]));base.append((offset,n));offset+=n
 losing=collections.defaultdict(set);opposed=collections.defaultdict(set);used=set()
 for r in recs:
  m0,m1,f0,f1,orient=[int(r[x])for x in ('matA','matB','faceA','faceB','orientation')];a,b=md[m0]['label'],md[m1]['label'];assert m0==W['material'][f0]and m1==W['material'][f1]
  if orient==1:
   winner=win[(mid,frozenset([a,b]))];loser,good=(f0,f1)if b==winner else(f1,f0);losing[loser].add(good)
  else:
   opposed[f0].add(f1);opposed[f1].add(f0)
  used.update([f0,f1])
 matclone={};outprim=[];proof=[];allBefore=allAfter=0
 def append(arr,typ,target,ctype=5126,limits=False):
  nonlocal buf
  x=np.ascontiguousarray(arr,dtype={5126:'<f4',5125:'<u4'}[ctype]);buf+=b'\0'*(-len(buf)%4);p=len(buf);b=x.tobytes();buf+=b;bv=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=p,byteLength=len(b),target=target));q=dict(bufferView=bv,componentType=ctype,type=typ,count=len(x))
  if limits:q.update(min=x.min(0).tolist(),max=x.max(0).tolist())
  i=len(j['accessors']);j['accessors'].append(q);return i
 for pi,q in enumerate(prims):
  start,count=base[pi];allBefore+=count;mi=q['material'];name=j['materials'][mi]['name'].removesuffix(' | actual paired physical side');double=bool(j['materials'][mi].get('doubleSided',False));mask=any(f in losing or double and f in opposed for f in range(start,start+count))
  if not mask:outprim.append(copy.deepcopy(q));allAfter+=count;continue
  I=g.attr(q['indices']).reshape(-1,3);attrs={k:g.attr(v).astype('f8')for k,v in q['attributes'].items()};cols={};at=3
  for k,v in attrs.items():cols[k]=slice(at,at+v.shape[1]);at+=v.shape[1]
  A=np.concatenate([attrs[k]for k in attrs],axis=1);appendVerts=[];dbl=[];sg=[];removed_area=single_area=0.;fullD=fullS=0;changes=collections.Counter();origI=I
  for local,ix in enumerate(I):
   fi=start+local
   if fi not in losing and not (double and fi in opposed):dbl.append(ix.tolist());continue
   T=W['xyz'][fi].astype('f8');a0=np.c_[T,A[ix]];N=np.cross(T[1]-T[0],T[2]-T[0]);N/=max(np.linalg.norm(N),1e-16);ax=int(np.argmax(abs(N)));axes=[k for k in range(3)if k!=ax];factor=1/max(abs(N[ax]),1e-16);before=area(a0,axes)*factor
   dreg=[a0];sreg=[];rm=0.;ss=0.
   for other in sorted(losing.get(fi,())):
    ax2,region=convex(T,W['xyz'][other].astype('f8'));assert ax2==axes
    if region is None:continue
    nr=[]
    for r in dreg:
     outside,_,over=partition(r,region,axes);nr+=outside;rm+=over*factor
    dreg=nr
    if not dreg:break
   if double and dreg:
    for other in sorted(opposed.get(fi,())):
     ax2,region=convex(T,W['xyz'][other].astype('f8'));assert ax2==axes
     if region is None:continue
     nr=[]
     for r in dreg:
      outside,inner,over=partition(r,region,axes);nr+=outside
      if inner is not None:sreg.append(inner);ss+=over*factor
     dreg=nr
     if not dreg:break
   after=sum(area(v,axes)*factor for v in dreg+sreg);assert abs((before-after)-rm)<max(1e-8,before*2e-6),(mid,fi,before,after,rm)
   removed_area+=rm;single_area+=ss
   if rm>1e-12:changes['same_facing_original_faces']+=1
   if ss>1e-12:changes['opposed_original_faces']+=1
   for regions,ind in [(dreg,dbl),(sreg,sg)]:
    for polygon in regions:
     if polygon is a0 or len(polygon)==3 and np.array_equal(polygon,a0):ind.append(ix.tolist());continue
     for z in range(1,len(polygon)-1):
      p=polygon[[0,z,z+1]]
      if area(p,axes)<1e-11:continue
      off=len(A)+len(appendVerts);appendVerts.extend(p[:,3:]);ind.append([off,off+1,off+2])
  # Reuse all original vertex accessor bytes for fully retained indices; only append attribute arrays if a polygon actually needed new vertices.
  if appendVerts:
   V0=np.concatenate((A,np.asarray(appendVerts)),axis=0);newattr={}
   for k,v in attrs.items():
    c=cols[k];arr=V0[:,c.start-3:c.stop-3]
    if k=='NORMAL':
     nn=arr[len(A):];nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
    if k=='TANGENT':
     nn=arr[len(A):,:3];nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12);arr[len(A):,3]=np.sign(arr[len(A):,3])
    newattr[k]=append(arr,'VEC'+str(arr.shape[1]),34962,limits=k=='POSITION')
  else:newattr=copy.deepcopy(q['attributes'])
  for ind,single in [(dbl,False),(sg,True)]:
   if not ind:continue
   prim=copy.deepcopy(q);prim['attributes']=copy.deepcopy(newattr);prim['indices']=append(np.asarray(ind).reshape(-1),'SCALAR',34963,5125)
   if single:
    assert double and j['materials'][mi].get('alphaMode','OPAQUE')=='OPAQUE' and not any(k in name.lower()for k in ('glass','lamp','emitter','emissive')),(name,'named fixture')
    if mi not in matclone:
     mat=copy.deepcopy(j['materials'][mi]);mat['name']=name+' | actual paired physical side';mat['doubleSided']=False;matches=[k for k,v in enumerate(j['materials'])if v==mat];matclone[mi]=matches[0] if matches else len(j['materials']);
     if not matches:j['materials'].append(mat)
    prim['material']=matclone[mi]
   outprim.append(prim);allAfter+=len(ind)
  proof.append(dict(material=name,primitive=pi,original_faces=count,same_facing_original_faces=changes['same_facing_original_faces'],opposed_original_faces=changes['opposed_original_faces'],covered_backing_area_removed_m2=removed_area,overlapping_opposed_area_retained_single_sided_m2=single_area,after_dual_faces=len(dbl),after_single_sided_faces=len(sg),new_boundary_vertices=len(appendVerts)))
 j['meshes'][0]['primitives']=outprim;out=O/(mid+'.glb');save(j,buf,out);F=GLB(out);assert F.blob[:len(g.blob)]==g.blob and F.j['materials'][:len(g.j['materials'])]==g.j['materials'] and F.j.get('images')==g.j.get('images') and F.j.get('textures')==g.j.get('textures')
 r=dict(id=mid,target='assets/architecture/'+mid+'.glb',source_sha256=sha(src.read_bytes()),sha256=sha(out.read_bytes()),bytes=out.stat().st_size,original_faces=allBefore,new_faces=allAfter,actual_target_pairs=len(recs),old_draws=len(prims),draws=len(outprim),proof=proof,method='Only actual QA-confirmed co-visible material pairs. Actual projected coplanar overlap clipped to microscopic plane band <=0.2mm; rear side split where actual opposing material covers exactly the same projection (both materials retained). All original PBR materials and named clear/lamp/emitting fixtures exact; original binary prefix untouched. Boundary vertices interpolate all indexed source attributes and normalize new normal/tangent only.')
 (O/(mid+'.json')).write_text(json.dumps(r,indent=2,ensure_ascii=False));print(mid,allBefore,allAfter,len(recs),len(outprim),r['sha256'],sum(q['covered_backing_area_removed_m2']for q in proof),sum(q['overlapping_opposed_area_retained_single_sided_m2']for q in proof),flush=True)
 return r
by=collections.defaultdict(list)
for r in pairs:by[int(r['owner'])].append(r)
# Small source repairs first; root can validate them as the larger Hoshino exact polygon pass finishes.
names=sys.argv[1:]or sorted([own[k]['model']for k in by],key=lambda n:n=='aki-hoshino')
for mid in names:
 owner=next(i for i,v in enumerate(own)if v.get('model')==mid and i in by);repair(owner,by[owner])
