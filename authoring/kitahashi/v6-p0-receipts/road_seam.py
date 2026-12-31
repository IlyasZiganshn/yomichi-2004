"""Eliminate genuine same-plane overlap between two licensed measured horizon road meshes.
Difference triangulation removes ONLY duplicate covered part, preserving complete physical road coverage and actual donor UVs."""
import json,struct,copy,hashlib
from pathlib import Path
from modelio import GLB,np
D=Path(__file__).resolve().parents[1];B=D.parent/'source-v6/authoring/kitahashi';O=D/'pack/road-seam';O.mkdir(exist_ok=True);A=GLB(B/'assets/architecture/higashi-west.glb');G=GLB(B/'assets/architecture/higashi-southwest.glb')
sha=lambda b:hashlib.sha256(b).hexdigest()
def road(g):
 i,q=next((i,q)for i,q in enumerate(g.j['meshes'][0]['primitives'])if g.j['materials'][q['material']]['name']=='Measured road');assert g.j['nodes']==[{'mesh':0}];return i,q
ai,ap=road(A);bi,bp=road(G);pa=A.attr(ap['attributes']['POSITION']).astype('f8')+[-66,0,23];ta=pa[A.attr(ap['indices']).reshape(-1,3)]
bp0=G.attr(bp['attributes']['POSITION']).astype('f8');P=bp0+[1,0,71];N=G.attr(bp['attributes']['NORMAL']).astype('f8');UV=G.attr(bp['attributes']['TEXCOORD_0']).astype('f8');I=G.attr(bp['indices']).reshape(-1,3);T=P[I]
# Convex triangle difference via successive halfplanes on actual original 8D vertex (position, normal, UV), never change source chart or shell.
def edge(a,b,c):return (b[0]-a[0])*(c[...,1]-a[1])-(b[1]-a[1])*(c[...,0]-a[0])
def area(poly):
 if len(poly)<3:return 0.
 q=poly[:,[0,2]];v=np.roll(q,-1,axis=0);return abs(np.sum(q[:,0]*v[:,1]-v[:,0]*q[:,1]))*.5
def split(poly,a,b,sign):
 vi=[];vo=[]
 for x,y in zip(poly,np.roll(poly,-1,axis=0)):
  d=edge(a,b,x[[0,2]])*sign;e=edge(a,b,y[[0,2]])*sign
  if d>=-1e-11:vi.append(x)
  if d<=1e-11:vo.append(x)
  if d>1e-11 and e<-1e-11 or d<-1e-11 and e>1e-11:
   z=x+(y-x)*(d/(d-e));vi.append(z);vo.append(z)
 return np.array(vi),np.array(vo)
def difference(poly,t):
 sign=np.sign(edge(t[0],t[1],t[2]));outside=[];q=poly
 for u,v in zip(t,np.roll(t,-1,axis=0)):
  if len(q)<3:break
  q,out=split(q,u,v,sign)
  if len(out)>=3 and area(out)>1e-11:outside.append(out)
 if len(q)<3 or area(q)<1e-11:return [poly],0.
 return outside,area(q)
AT=ta[:,:,[0,2]];low=AT.min(1);high=AT.max(1);AN=np.cross(ta[:,1]-ta[:,0],ta[:,2]-ta[:,0]);AN/=np.maximum(np.linalg.norm(AN,axis=1)[:,None],1e-12)
V=np.concatenate([P,N,UV],axis=1);verts=[];new=[];log=[]
for k,t in enumerate(T):
 q=V[I[k]];X=t[:,[0,2]];cr=np.cross(t[1]-t[0],t[2]-t[0]);n=cr/max(1e-12,np.linalg.norm(cr))
 near=((low<=X.max(0)+1e-6)&(high>=X.min(0)-1e-6)).all(1)&((AN@n)>.99999)&(np.max(abs(np.sum((t[None,:,:]-ta[:,0,None,:])*AN[:,None,:],axis=2)),axis=1)<.00002)
 regions=[q];cut=[]
 for idx in np.flatnonzero(near):
  rest=[];removed=0.
  for z in regions:
   re,r=difference(z,AT[idx]);removed+=r;rest+=re
  if removed>1e-10:cut.append([int(idx),removed])
  regions=rest
  if not regions:break
 if not cut:new.append(I[k].tolist());continue
 before=area(q);after=sum(area(x)for x in regions);assert abs(before-after-sum(x[1]for x in cut))<max(1e-8,before*1e-7)
 log.append(dict(triangle=k,original_area_m2=before,retained_area_m2=after,removed_projected_overlap_m2=before-after,retained_west_triangles=cut))
 for re in regions:
  for h in range(1,len(re)-1):
   t=re[[0,h,h+1]]
   if area(t)<=1e-10:continue
   a=len(V)+len(verts);new.append([a,a+1,a+2]);verts.extend(t)
W=np.concatenate([V,np.array(verts)],axis=0)if verts else V;W[:,0:3]-=[1,0,71];W[:,3:6]/=np.maximum(1e-12,np.linalg.norm(W[:,3:6],axis=1,keepdims=True))
j=copy.deepcopy(G.j);b=bytes(G.blob)
def append(x,typ,target,ctype=5126,limits=False):
 global b
 x=np.ascontiguousarray(x,dtype={5126:'<f4',5125:'<u4'}[ctype]);b+=b'\0'*(-len(b)%4);o=len(b);q=x.tobytes();b+=q;bv=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(q),target=target));ac=dict(bufferView=bv,componentType=ctype,type=typ,count=len(x)); 
 if limits:ac.update(min=x.min(0).tolist(),max=x.max(0).tolist())
 i=len(j['accessors']);j['accessors'].append(ac);return i
p=j['meshes'][0]['primitives'][bi];p['attributes']={'POSITION':append(W[:,:3],'VEC3',34962,limits=True),'NORMAL':append(W[:,3:6],'VEC3',34962),'TEXCOORD_0':append(W[:,6:8],'VEC2',34962)};p['indices']=append(np.array(new).ravel(),'SCALAR',34963,5125)
# Do not change any original materials or non-road primitive.
b+=b'\0'*(-len(b)%4);j['buffers'][0]['byteLength']=len(b);h=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();h+=b' '*(-len(h)%4);dest=O/'higashi-southwest.glb';dest.write_bytes(struct.pack('<4sII',b'glTF',2,len(h)+len(b)+28)+struct.pack('<I4s',len(h),b'JSON')+h+struct.pack('<I4s',len(b),b'BIN\0')+b)
Q=GLB(dest);assert Q.blob[:len(G.blob)]==G.blob and Q.j['materials']==G.j['materials'] and Q.j['images']==G.j['images'] and all(q==r for z,(q,r)in enumerate(zip(G.j['meshes'][0]['primitives'],Q.j['meshes'][0]['primitives']))if z!=bi)
# Verify that every partial face lost exactly area covered by original west, and that final source has no positive overlapping coplanar geometry.
T2=(Q.attr(p['attributes']['POSITION'])+[1,0,71])[Q.attr(p['indices']).reshape(-1,3)];overlaps=[]
for k,t in enumerate(T2):
 X=t[:,[0,2]];cr=np.cross(t[1]-t[0],t[2]-t[0]);n=cr/max(1e-12,np.linalg.norm(cr));near=((low<=X.max(0)+1e-6)&(high>=X.min(0)-1e-6)).all(1)&((AN@n)>.99999)&(np.max(abs(np.sum((t[None,:,:]-ta[:,0,None,:])*AN[:,None,:],axis=2)),axis=1)<.00002)
 for a in np.flatnonzero(near):
  q=np.c_[t,np.zeros((3,5))];_,v=difference(q,AT[a])
  if v>1e-6:overlaps.append([k,int(a),v])
r=dict(target='assets/architecture/higashi-southwest.glb',source_sha256=sha((B/'assets/architecture/higashi-southwest.glb').read_bytes()),retained_west_sha256=sha((B/'assets/architecture/higashi-west.glb').read_bytes()),sha256=sha(dest.read_bytes()),bytes=dest.stat().st_size,road_triangles_before=len(I),after=len(new),removed_union_projected_area_m2=sum(r['removed_projected_overlap_m2']for r in log),affected_original_triangles=len(log),remaining_overlap_over_1mm2=overlaps,pairs=log,proof='Subtract only same-facing coplanar triangle polygons from duplicated southwest road; retain exact independently measured west road. Every original non-road primitive, image and material byte unchanged; source road normal/UV interpolated from original, same elevation.')
assert not overlaps,overlaps[:3]
(O/'receipt.json').write_text(json.dumps(r,indent=2,ensure_ascii=False));print(r['road_triangles_before'],r['after'],r['removed_union_projected_area_m2'],r['affected_original_triangles'],r['sha256'])
