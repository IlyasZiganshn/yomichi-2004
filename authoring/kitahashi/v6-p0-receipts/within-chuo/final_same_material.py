"""Exact source-specific repair of 2 direct significant Y2004 timber pairs.
Predecessor is the 9-group precise patch. Resolve third actual triple hit only
inside its shared pair intersection, preserve other source geometry.
Numerical cleanup: exact world-f32-degenerate and generated-only UV-zero
triangles from prior clip, bounded by true source area. No positional offsets.
"""
from pathlib import Path
import numpy as np, json,struct,copy,math,hashlib,collections
D=Path(__file__).resolve().parent
source=D/'pack-precise/architecture/chuo-open.glb';out=D/'pack-final/architecture/chuo-open.glb';out.parent.mkdir(parents=True,exist_ok=True)
# Reuse exactly the prior accepted convex clipping and GLB primitives.
s=(D/'repair_chuo.py').read_text();exec(s[s.index('DT='):s.index('# Source face map')],globals())
sha=lambda x:hashlib.sha256(x).hexdigest()
raw,j,b=glb(source);assert sha(raw)=='ecb943221b89e36acaa05089ea3c85aff896a2fc1b4980e877ee21ce946d3e01'
oj=copy.deepcopy(j);ob=b.copy();p0=oj['meshes'][0]['primitives'][0];assert p0['material']==0 and oj['materials'][19]['name']=='Y2004 timber | proven paired physical side'
I=ac(oj,ob,p0['indices']).reshape(-1,3);V={n:ac(oj,ob,i)for n,i in p0['attributes'].items()}
# Current exact postpatch local faces independently verified in same-material-witness.json
aa,ab,ba,bb,bc=37387,38171,13582,37372,37377
T=lambda f:V['POSITION'][I[f]].astype('f8')
norm=lambda f: np.cross(T(f)[1]-T(f)[0],T(f)[2]-T(f)[0])/np.linalg.norm(np.cross(T(f)[1]-T(f)[0],T(f)[2]-T(f)[0]))
assert norm(aa)@norm(ab)<-.99999 and norm(ba)@norm(bb)>.99999 and norm(ba)@norm(bc)>.99999
ops=collections.defaultdict(lambda:{'cut':[],'side':[]})
ops[aa]['side'].append(overlap_bary(T(aa),T(ab),.00015));ops[ab]['side'].append(overlap_bary(T(ab),T(aa),.00015))
pair=overlap_bary(T(ba),T(bb),.002);other=overlap_bary(T(ba),T(bc),.002);triple=clip_convex(pair,other)
assert len(triple) and len(pair)
ops[bb]['cut'].append(overlap_bary(T(bb),T(ba),.002))
# Two-way overlap: short trim owns narrow underlying beam. Three-way exact
# intersection: preserve continuous broad underside bc, not two co-visible
# finishes in the same physical location. Do NOT clip A against C beyond B.
ops[ba]['cut'].append(triple)
# Identify original versus appended vertices against exact original raw GLB.
oldPath=D.parent.parent/'v6-authored/imports/architecture/chuo-open.glb'
if not oldPath.exists():oldPath=Path('v6-authored/imports/architecture/chuo-open.glb')
oraw,orig,origB=glb(oldPath);assert sha(oraw)=='e429964cc2d3f364745a732f0c81505924b50483c68e54148e45551e888416c8'
maps={i:i for i in range(19)};maps.update(dict(zip(range(19,27),[0,1,4,5,6,9,10,11])))
originalCount={p['material']:orig['accessors'][p['attributes']['POSITION']]['count']for p in orig['meshes'][0]['primitives']}
allProof=[];removed=[];newRoundoff=[];output=[];sideGeom=None;total=0
def metrics(V,I):
 X=V['POSITION'][I].astype('f8');W=(X+np.asarray([57.16,.075,20.95])).astype('f4').astype('f8')
 a=np.linalg.norm(np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]),axis=1)*.5;w=np.linalg.norm(np.cross(W[:,1]-W[:,0],W[:,2]-W[:,0]),axis=1)*.5
 U=V['TEXCOORD_0'][I].astype('f8');e1=U[:,1]-U[:,0];e2=U[:,2]-U[:,0];u=abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])*.5
 return a,w,u
for pi,p in enumerate(oj['meshes'][0]['primitives']):
 mat=p['material'];M=oj['materials'][mat];A={n:ac(oj,ob,i)for n,i in p['attributes'].items()};J=ac(oj,ob,p['indices']).reshape(-1,3).astype('i8')
 text='normalTexture'in M or 'occlusionTexture'in M or any(k.endswith('Texture')for k in M.get('pbrMetallicRoughness',{}))
 a0,w0,u0=metrics(A,J);generated=np.any(J>=originalCount[maps[mat]],axis=1)
 world=w0<=1e-10;uv=(u0<=1e-12)&generated&text
 for f in np.flatnonzero(world|uv):
  assert a0[f]<=4e-7 if world[f] else a0[f]<=4e-9,(pi,f,a0[f])
  # The predecessor contained one original zero-area triangle; approved to
  # omit because exact source geometry itself has zero raster area and <4e−9m² local area.
  assert generated[f] or (world[f] and a0[f]<=5e-9 and mat==0 and J[f].tolist()==[3677,3680,3675]),(pi,f,mat,a0[f],w0[f],J[f].tolist())
  removed.append(dict(primitive=pi,face=int(f),material=mat,sourceGenerated=bool(generated[f]),worldZero=bool(world[f]),uvZero=bool(uv[f]),localAreaM2=float(a0[f]),worldAreaM2=float(w0[f]),uvArea=float(u0[f])))
 if pi!=0:
  # untouched source vertices/attrs; only precise generated zero-area index removals
  pg=copy.deepcopy(p);keep=J[~(world|uv)]
  if len(keep)!=len(J):pg['indices']=append(j,b,p['indices'],keep.reshape(-1,1),34963,5123 if len(A['POSITION'])<65535 else 5125)
  output.append(pg);total+=len(keep);continue
 # exact pair split on current existing timber primitive
 at=p['attributes'];baseN=len(A['POSITION']);E={name:[]for name in at};ixD=[];ixS=[];cache={}
 def newvert(f,q):
  w=np.array([1-q[0]-q[1],q[0],q[1]],'f8');ii=int(w.argmax())
  if w[ii]>=1-1e-10:return int(J[f,ii])
  key=(f,*np.round(q,12))
  if key in cache:return cache[key]
  i=baseN+len(E['POSITION']);cache[key]=i
  for n,aid in at.items():
   vals=A[n][J[f]];v=w@vals.astype('f8')
   if n=='NORMAL':v/=max(1e-20,np.linalg.norm(v))
   elif n=='TANGENT':
    assert np.all(np.sign(vals[:,3])==np.sign(vals[0,3]));v[:3]/=max(1e-20,np.linalg.norm(v[:3]));v[3]=vals[0,3]
   E[n].append(v.astype(A[n].dtype))
  return i
 def emit(f,poly,d):
  if signed(poly)<0:poly=poly[::-1]
  for k in range(1,len(poly)-1):
   z=poly[[0,k,k+1]]
   if abs(signed(z))<=1e-11:continue
   ids=[newvert(f,q)for q in z]
   V0=np.array([A['POSITION'][i]if i<baseN else E['POSITION'][i-baseN]for i in ids],dtype='f8')
   W=(V0+np.array([57.16,.075,20.95])).astype('f4').astype('f8')
   U=np.array([A['TEXCOORD_0'][i]if i<baseN else E['TEXCOORD_0'][i-baseN]for i in ids],dtype='f8')
   g=np.cross(V0[1]-V0[0],V0[2]-V0[0]);worldArea=np.linalg.norm(np.cross(W[1]-W[0],W[2]-W[0]))*.5;localArea=np.linalg.norm(g)*.5;uvArea=abs(cross2(U[1]-U[0],U[2]-U[0]))*.5;orig=T(f);N=np.cross(orig[1]-orig[0],orig[2]-orig[0])
   if min(localArea,worldArea)<=1e-10 or uvArea<=1e-12 or np.dot(g,N)<=0:
    assert localArea<=4e-7,(f,localArea,worldArea,uvArea);newRoundoff.append(dict(face=f,localAreaM2=float(localArea),worldAreaM2=float(worldArea),uvArea=float(uvArea)));continue
   d.append(ids)
 for f,ids in enumerate(J):
  if world[f] or uv[f]:continue
  if f not in ops:ixD.append(ids.tolist());continue
  masks=ops[f];left=[BASE.copy()];removedF=0.;sides=[]
  for c in masks['cut']:
   nxt=[]
   for p0 in left:
    oo,ii=difference(p0,c);nxt.extend(oo);removedF+=abs(signed(ii))
   left=nxt
  for c in masks['side']:
   nxt=[]
   for p0 in left:
    oo,ii=difference(p0,c);nxt.extend(oo)
    if len(ii):sides.append(ii)
   left=nxt
  rem=sum(abs(signed(z))for z in left);ss=sum(abs(signed(z))for z in sides);res=abs(rem+ss+removedF-.5);assert res<1e-9
  allProof.append(dict(currentFace=f,localAreaM2=float(a0[f]),removedSubstrateLocalAreaM2=float(2*removedF*a0[f]),pairedSideLocalAreaM2=float(2*ss*a0[f]),partitionResidual=res))
  for z in left:emit(f,z,ixD)
  for z in sides:emit(f,z,ixS)
 nat={}
 for name,aid in at.items():
  vv=np.concatenate([A[name],np.asarray(E[name],dtype=A[name].dtype).reshape(-1,A[name].shape[1])]);assert np.array_equal(vv[:baseN],A[name]);nat[name]=append(j,b,aid,vv,34962)
 for side,indices in [(False,ixD),(True,ixS)]:
  assert indices
  pg=copy.deepcopy(p);pg['attributes']=nat;pg['indices']=append(j,b,p['indices'],np.asarray(indices).reshape(-1,1),34963,5123 if baseN+len(E['POSITION'])<65535 else 5125)
  if side:pg['material']=19
  output.append(pg);total+=len(indices)
j['meshes'][0]['primitives']=output
assert j['materials']==oj['materials'] and j['images']==oj['images'] and j['textures']==oj['textures'] and j['nodes']==oj['nodes'] and b[:len(ob)]==ob
new=pack(j,b);out.write_bytes(new)
rec=dict(inputSha256=sha(raw),outputSha256=sha(new),facesAfter=total,facesBefore=sum(oj['accessors'][p['indices']]['count']//3 for p in oj['meshes'][0]['primitives']),exactOriginalPrefixAndMaterials=True,sourcePairs=[dict(current=[aa,ab],original=[31850,32627],role='actual opposite winding exact plane; paired single sided'),dict(current=[ba,bb,bc],original=[8094,31835,31840],role='actual short trim over underlying member; broad continuous third remains only in common triple patch')],partitions=allProof,predecessorWorldZeroRemoved=sum(x['worldZero']for x in removed),predecessorGeneratedUvZeroRemoved=sum(x['uvZero']for x in removed),microscopicIndexRemovals=removed,newRoundoffRemovals=newRoundoff,removedPredecessorLocalAreaM2=sum(x['localAreaM2']for x in removed),removedPredecessorWorldAreaM2=sum(x['worldAreaM2']for x in removed),scope='Only actual two reported clear same-material patches and proven third same witness triple, tiny generated numerical slivers and existing zero-area source triangle. No offset, no texture modifications.')
(D/'pack-final/exact-same-material-final-receipt.json').write_text(json.dumps(rec,indent=2));print(rec['outputSha256'],rec['facesBefore'],rec['facesAfter'],rec['predecessorWorldZeroRemoved'],rec['predecessorGeneratedUvZeroRemoved'],rec['removedPredecessorLocalAreaM2'],rec['removedPredecessorWorldAreaM2'],allProof,'new roundoff',newRoundoff)
