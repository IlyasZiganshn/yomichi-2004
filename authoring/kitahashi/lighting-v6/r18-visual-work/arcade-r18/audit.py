import sys;sys.path.insert(0,'../commerce-r16')
from detail_inspect import readglb,read,tridata
import numpy as np, json, gzip,struct,hashlib,sys
from pathlib import Path
from collections import Counter
BASE=Path('../r17-light')
OUT=Path('out')
contacts=json.load(open(BASE/'imports/contact-atlas.json'))['entries']
def readglb(f):
 b=gzip.decompress((BASE/'imports/infra'/(f+'.glb.gz')).read_bytes());n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
def loadnew(f):
 b=gzip.decompress((OUT/f).read_bytes());n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
def intersect_area(A,B):
 # convex 2D triangle clipping; oriented clipping boundary.
 poly=np.array(A,dtype=float);B=np.array(B,dtype=float)
 def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
 if cross2(B[1]-B[0],B[2]-B[0])<0:B=B[::-1]
 for i in range(3):
  a,b=B[i],B[(i+1)%3];v=b-a;out=[]
  if not len(poly):return 0.
  for k in range(len(poly)):
   p=poly[k];q=poly[(k+1)%len(poly)];s=cross2(v,p-a);t=cross2(v,q-a)
   if s>=-1e-10:out.append(p)
   if ((s>1e-10 and t< -1e-10) or(s< -1e-10 and t>1e-10)):out.append(p+(q-p)*s/(s-t))
  poly=np.asarray(out)
 if len(poly)<3:return 0.
 return abs(sum(cross2(poly[i],poly[(i+1)%len(poly)]) for i in range(len(poly))))*.5
def sha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
res={}
receipts={n:json.load(open(OUT/(n+'.receipt.json'))) for n in ['kitahashi-gate','arcade-entry','arcade-span']}
for model,entry in receipts.items():
 file=entry['file'];fname=file[:-7];before,b=readglb(fname);after,c=loadnew(file)
 pri=after['meshes'][0]['primitives'];mi=model
 # Every retained contact row must have the exact same node/mesh/prim and
 # same ordered buffers. Source and new POSITION/NORMAL/TEXCOORD/UV bytes.
 bound=[]
 for q in contacts:
  if q['modelId']!=mi:continue
  idx=q['primitiveIndex'];p0=before['meshes'][q['meshIndex']]['primitives'][idx];p1=pri[idx]
  assert p0==p1,(mi,idx,'primitive descriptor changed')
  attrs={}
  for k in ['POSITION','NORMAL','TEXCOORD_0','_YOMI_LIGHT_UV']:
   if k not in p0['attributes']:continue
   i0,i1=p0['attributes'][k],p1['attributes'][k];assert i0==i1
   a0=read(before,b,i0);a1=read(after,c,i1);assert np.array_equal(a0,a1),(mi,idx,k)
   attrs[k]=sha(a0)
  bound.append(dict(primitive=idx,uvAccessor=q['uvAccessor'],attributeSha256=attrs))
 # Exact preexisting primitive descriptors and source attributes (except replaced tile).
 old_pri=before['meshes'][0]['primitives'];new_which={q['primitive'] for q in entry['components']}
 for i,p in enumerate(old_pri):
  if i==7 and model=='kitahashi-gate':continue
  assert p==pri[i], (model,i,'existing primitive changed')
  for k,a in p['attributes'].items():assert np.array_equal(read(before,b,a),read(after,c,a)),(model,i,k)
  if 'indices' in p:assert np.array_equal(read(before,b,p['indices']),read(after,c,p['indices']))
  mat=before['materials'][p['material']]
  if mat['name']=='MAT_ARC_Lamp':assert mat==after['materials'][p['material']]
 # classify new primitive indices: only from emitted component receipt, not
 # subset material changes of existing source positions.
 newpi={x['primitive'] for x in entry['components']}
 T=[];N=[];A=[];inds=[];new=[];uv_bad=0;geom_bad=0;new_n=0;normal_max=0.
 for i,p in enumerate(pri):
  v,ind,t,n,ar=tridata(after,c,p)
  # exclude transparent surfaces from coplanar opaque geometry audit 
  # (overlaps of intentionally layered glass/cloth are separate).
  opaque=after['materials'][p['material']].get('alphaMode','OPAQUE')=='OPAQUE'
  if i in newpi:
   new_n+=len(t);geom_bad+=int(np.sum(ar<1e-9))
   uv=read(after,c,p['attributes']['TEXCOORD_0'])[ind];u=uv[:,1]-uv[:,0];v2=uv[:,2]-uv[:,0];uv_bad+=int(np.sum(np.abs(u[:,0]*v2[:,1]-u[:,1]*v2[:,0])<1e-10))
   no=read(after,c,p['attributes']['NORMAL']);normal_max=max(normal_max,float(np.max(abs(np.linalg.norm(no,axis=1)-1))))
  if opaque:
   valid=ar>1e-9;T.append(t[valid]);N.append(n[valid]);A.append(ar[valid]);inds.extend([(i,k) for k in np.where(valid)[0]]);new.extend([i in newpi]*int(sum(valid)))
 T=np.concatenate(T);N=np.concatenate(N);A=np.concatenate(A);new=np.array(new);mn=T.min(1);mx=T.max(1);cand=0;over=[];area_sum=0.
 from collections import defaultdict
 import itertools
 bins=defaultdict(list);step=.17
 aabblo=np.floor((mn-.0002)/step).astype(int);aabbhi=np.floor((mx+.0002)/step).astype(int)
 def cells(a,b):
  return itertools.product(range(a[0],b[0]+1),range(a[1],b[1]+1),range(a[2],b[2]+1))
 for k in range(len(T)):
  # retain only south area; no other region can overlap the new geometry.

  for q in cells(aabblo[k],aabbhi[k]):bins[q].append(k)
 # major coplanar-overlap gate: 0.15 mm plane tolerance, 1 mm² positive
 # same-facing intersection area (intentional opposite face contact excluded).
 for i in np.where(new)[0]:
  t=T[i];n=N[i];cs=set();
  for q in cells(aabblo[i],aabbhi[i]):cs.update(bins[q])
  ii=np.array(list(cs),int);sel=np.all((mx[ii]>=mn[i]-1.5e-4)&(mn[ii]<=mx[i]+1.5e-4),axis=1)&(ii!=i);ii=ii[sel];ii=ii[(~new[ii])|(ii>i)]
  if not len(ii):continue
  d=N[ii]@n;ii=ii[abs(d)>.99999]
  if not len(ii):continue
  plane=np.einsum('ijk,k->ij',T[ii]-t[0],n)
  ii=ii[np.max(abs(plane),axis=1)<1.5e-4]
  cand+=len(ii)
  if not len(ii):continue
  ax=int(np.argmax(np.abs(n)));other=[j for j in range(3) if j!=ax]
  for k in ii:
   ar=intersect_area(t[:,other],T[k][:,other])/max(abs(n[ax]),1e-9)
   if ar>1e-6:
    over.append(dict(a=inds[i],b=inds[k],overlapM2=ar,materialA=after['materials'][pri[inds[i][0]]['material']]['name'],materialB=after['materials'][pri[inds[k][0]]['material']]['name'],coords=np.round(T[i],5).tolist()));area_sum+=ar
 res[model]=dict(modelId=mi,contactRowsExact=bound,newTrianglesAudited=new_n,newDegenerateGeometry=geom_bad,newDegenerateUV=uv_bad,maxNormalUnitResidual=normal_max,nearCoplanarCandidates=cand,positiveAreaPairs=len(over),positiveOverlapArea=area_sum,examples=over)
 print(model,res[model]['newTrianglesAudited'],geom_bad,uv_bad,'overlaps',len(over),round(area_sum,8),flush=True)
 (OUT/'geometry-audit.json').write_text(json.dumps(res,indent=2,default=lambda x: x.item())+'\n')
