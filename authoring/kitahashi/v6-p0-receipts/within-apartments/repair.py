"""Apartment source-specific exact face-overlap repair, no original attribute/texture/PBR bytes overwritten.
Same-facing slab seam ownership vs adjacent CSG slivers, opposite facing physically paired patch only.
Input exact V6-authored licensed source mesh and verified face IDs from both placed world copies.
"""
from pathlib import Path
import sys,json,copy,struct,hashlib,math,collections,gzip
import numpy as np
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'authoring/vendor'))
import shapely
from shapely.geometry import Polygon,MultiPolygon,GeometryCollection
from shapely.ops import unary_union
from modelio import GLB
R=P.parent;source=R/'v6-authored/imports/architecture/apartments.glb';dest=P/'pack/architecture/apartments.glb';g=GLB(source);j=copy.deepcopy(g.j);assert len(j['nodes'])==1 and j['nodes'][0]=={'mesh':0};prim=j['meshes'][0]['primitives'];sha=lambda b:hashlib.sha256(b).hexdigest();origData=bytes(g.blob);buf=bytearray(origData);F=[]
base=lambda m:{10:1,13:6,11:4,12:5}.get(m,m)
for pi,p in enumerate(prim):
 assert set(p['attributes'])=={'POSITION','NORMAL'};v=g.attr(p['attributes']['POSITION']);N=g.attr(p['attributes']['NORMAL']);ix=g.attr(p['indices']).reshape(-1,3);m=p['material']
 for fi,k in enumerate(ix):
  pos=v[k].astype('f8');n=N[k].astype('f8');normal=np.cross(pos[1]-pos[0],pos[2]-pos[0]);area=np.linalg.norm(normal)*.5;direction=normal/max(np.linalg.norm(normal),1e-30);ax=int(np.argmax(abs(direction)));uv=[(ax+1)%3,(ax+2)%3];pg=Polygon(pos[:,uv]);F.append(dict(id=len(F),prim=pi,face=fi,material=m,base=base(m),idx=k,pos=pos,norm=n,normal=direction,axis=ax,uv=uv,pg=pg,projectedArea=pg.area,area=area))
assert len(F)==9803
rawPairs=json.loads((P/'QA/target-pairs.json').read_text());pairs=collections.defaultdict(list)
for r in rawPairs:pairs[tuple(sorted(r['sourceFaces']))].append(r)
# Complete actual source positive-area pair search, including sub-threshold original seams.
# An original tiny overlap below QA's fractional threshold can become meaningful after legal subdivision.
Txyz=np.array([f['pos']for f in F]);normals=np.array([f['normal']for f in F]);lo=Txyz.min(1);hi=Txyz.max(1);bases=np.array([f['base']for f in F]);full={};skipped=[]
def clipped_plane_band(poly,a,b,eps=.00016):
 if poly.is_empty or poly.area<1e-15:return Polygon(),0.
 ax=a['axis'];u,v=a['uv'];na=a['normal'];nb=b['normal'];da=na@a['pos'][0];db=nb@b['pos'][0];p=np.array(poly.exterior.coords)[:-1]
 def distance(q):return (da-na[u]*q[0]-na[v]*q[1])-(db-nb[u]*q[0]-nb[v]*q[1])*na[ax]/nb[ax]
 sep=np.array([distance(q)for q in p]);maxsep=float(np.max(abs(sep)))
 # Clip only actual physical adjacency, no arbitrary offsets or projected overlap far from shared plane.
 def half(poly,sign):
  out=[]
  if not len(poly):return out
  A=poly[-1];a=eps-sign*distance(A)
  for B in poly:
   b=eps-sign*distance(B)
   if (a>=0)!=(b>=0):out.append(A+(B-A)*(a/(a-b)))
   if b>=0:out.append(B)
   A=B;a=b
  return out
 p=half(p,1);p=half(p,-1)
 return (Polygon(p)if len(p)>=3 else Polygon()),maxsep
for A,B in [(0,7),(0,6),(1,6)]:
 for i in np.flatnonzero(bases==A):
  a=F[i];dot=normals@a['normal'];cand=np.flatnonzero((bases==B)&(abs(dot)>.98)&np.all(hi>=lo[i]-.00022,axis=1)&np.all(lo<=hi[i]+.00022,axis=1))
  for k0 in cand:
   k=int(k0);b=F[k]
   if a['axis']!=b['axis'] or a['area']<1e-15 or b['area']<1e-15:continue
   inter=a['pg'].intersection(b['pg']);inter,sep=clipped_plane_band(inter,a,b)
   if not inter.is_empty and inter.area>1e-13:full[tuple(sorted((int(i),k)))]=(inter,sep)
# QA world face pairs have precise actual source winding and evidence. Source-search may safely include actual contacts under original report threshold, but never near-perpendicular numerical false positives.
for (i,k),rs in pairs.items():
 if (i,k)not in full:skipped.append(dict(faces=[i,k],materials=sorted([F[i]['base'],F[k]['base']]),sameFacing=rs[0]['sameWinding'],sourceNormalDot=float(abs(F[i]['normal']@F[k]['normal'])),actualWorldMaxOverlapM2=max(r['exactAreaM2']for r in rs),result='no positive actual source near-plane overlap beyond source precision; preserve geometry'))
trim=collections.defaultdict(list);paired=collections.defaultdict(list);pairProof=[]
for (i,k),(inter,sourceSep) in sorted(full.items()):
 a,b=F[i],F[k];m=tuple(sorted([a['base'],b['base']]));rows=pairs.get((i,k),[]);winding=bool(a['normal']@b['normal']>0);assert all(r['sameWinding']==winding for r in rows);stats=dict(actualWorldMaxOverlapM2=max((r['exactAreaM2']for r in rows),default=None),actualSceneMaxPlaneSeparationM=max((max(abs(np.array(r['signedPlaneSepWorldM'])))for r in rows),default=None),sourceLocalMaxPlaneSeparationM=sourceSep,initialWorldQAReported=bool(rows))
 if winding:
  if m==(0,7):
   winner=a if a['base']==7 else b;loser=b if winner is a else a;why='source charcoal slab band owns actual 3.57mm shared side-wall seam, preserved band footprint'
  else:
   winner=a if a['area']>b['area']else b;loser=b if winner is a else a;ratio=winner['area']/max(loser['area'],1e-30)
   # The source CSG seam is a tiny edge sliver. Otherwise choose the actual outer surface where the two source planes differ or reject before destructive change.
   if ratio<1000:
    # Both large adjacent source faces: at the overlap polygon's centroid choose the outward face if actual nonzero plane separation confirms a real cover; no arbitrary color priority. If exactly coplanar, source frame/reveal edge ownership is determined by the larger coherent parent surface only where overlap is a microscopic seam, not on meaningful facade area.
    rect=np.array(inter.minimum_rotated_rectangle.exterior.coords);width=float(np.min(np.linalg.norm(rect[1:]-rect[:-1],axis=1)));fraction=inter.area/min(a['pg'].area,b['pg'].area);
    if width>1.2e-4 or fraction>.015:raise AssertionError(('unproved same-facing material ownership',i,k,ratio,inter.area,a['pg'].area,b['pg'].area,width,fraction))
    if ratio<10 and m==(1,6):
     winner=a if a['base']==1 else b;loser=b if winner is a else a;why='adjacent coherent black reveal and beige casing share a measured microscopic CSG edge strip (<=0.12 mm); black reveal edge owns common strip while every unique beige face remains. No movement/offset.'
    else:why='microscopic common CSG edge; coherent larger original casing/plaster/reveal surface owns only measured shared sliver; both unique regions preserved'
   else:why='larger coherent original casing/plaster/reveal surface owns contact; tiny CSG sliver only clipped, unique sliver retained'
  trim[loser['id']].append(inter);pairProof.append(dict(faces=[i,k],materials=m,sameFacing=True,winner=winner['id'],loser=loser['id'],winnerAreaM2=winner['area'],loserAreaM2=loser['area'],projectedOverlapM2=inter.area,why=why,**stats))
 else:
  paired[i].append(inter);paired[k].append(inter);pairProof.append(dict(faces=[i,k],materials=m,sameFacing=False,projectedOverlapM2=inter.area,why='both original faces preserved; exact overlapping positive-area physical sides render only on their own source winding',**stats))
pairProof+=skipped
print('all actual source positive pairs',len(full),'initial QA',len(pairs),'numerical source rejects',len(skipped),flush=True)

def append_view(data,target):
 buf.extend(b'\0'*(-len(buf)%4));off=len(buf);buf.extend(data);i=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=len(data),target=target));return i
def append_acc(a,target):
 a=np.ascontiguousarray(a);assert a.ndim==2
 if target==34963:
  dt='<u2' if a.max()<65536 else'<u4';a=a.astype(dt);ct=5123 if dt=='<u2'else 5125;t='SCALAR';count=a.size
 else:a=a.astype('<f4');ct=5126;t='VEC'+str(a.shape[1]);count=len(a)
 o=dict(bufferView=append_view(a.tobytes(),target),componentType=ct,count=count,type=t)
 if target==34962:o.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 k=len(j['accessors']);j['accessors'].append(o);return k
single={1:10,4:11,5:12,6:13}
def one(m):
 if not j['materials'][m].get('doubleSided',False):return m
 if m in single:return single[m]
 q=copy.deepcopy(j['materials'][m]);q['doubleSided']=False;q['name']+=' | exact paired overlap physical side';i=len(j['materials']);j['materials'].append(q);single[m]=i;return i

def polygons(pg):
 if pg.is_empty:return []
 if pg.geom_type=='Polygon':return [pg]
 if hasattr(pg,'geoms'):return [s for q in pg.geoms for s in polygons(q)]
 return []
def poly_only(pg):
 p=polygons(pg)
 if not p:return Polygon()
 if len(p)==1:return p[0]
 return MultiPolygon(p)
def safe_union(ps):
 p=[q for s in ps for q in polygons(s)]
 return poly_only(shapely.union_all(p,grid_size=1e-9)) if p else Polygon()
parts=collections.defaultdict(list);new=collections.defaultdict(list);faceProof=[];collapsed=[];originalAreaByMat=collections.defaultdict(float);outputAreaByMat=collections.defaultdict(float)

def facecoord(f,points):
 pos=f['pos'];n=f['norm'];uv=f['uv'];v=pos[:,uv];u=v[1]-v[0];w=v[2]-v[0];mat=np.stack([u,w],axis=1);r=(points-v[0])@np.linalg.inv(mat).T;bary=np.column_stack([1-r.sum(1),r]);xyz=bary@pos;N=bary@n
 if np.all(n==n[0]):N=np.broadcast_to(n[0],(len(points),3)).copy()
 else:N/=np.linalg.norm(N,axis=1,keepdims=True)
 # Exact original corners preserve bytes, and interpolated positions stay inside source plane.
 for k,point in enumerate(points):
  d=np.linalg.norm(v-point,axis=1);ix=np.argmin(d)
  if d[ix]<2e-10:xyz[k]=pos[ix];N[k]=n[ix]
 return xyz.astype('<f4'),N.astype('<f4')
def projected_area(t,f):
 q=t[:,f['uv']].astype('f8');u=q[1]-q[0];v=q[2]-q[0];return abs(u[0]*v[1]-u[1]*v[0])*.5
for f in F:
 i=f['id'];m=f['material'];pi=f['prim'];area=f['area'];originalAreaByMat[m]+=area;pg=f['pg'];A=pg.area
 if i not in trim and (i not in paired or not j['materials'][m].get('doubleSided',False)):parts[(pi,m)].append((f['idx'],i));outputAreaByMat[m]+=area;continue
 assert A>1e-15
 removed=poly_only(shapely.intersection(pg,safe_union(trim.get(i,[])),grid_size=1e-9));keep=poly_only(shapely.difference(pg,removed,grid_size=1e-9));s=poly_only(shapely.intersection(keep,safe_union(paired.get(i,[])),grid_size=1e-9)) if j['materials'][m].get('doubleSided',False)else Polygon();other=poly_only(shapely.difference(keep,s,grid_size=1e-9))
 assert keep.is_valid and abs(A-removed.area-keep.area)<max(1e-10,A*1e-9,pg.length*2e-9);assert abs(keep.area-s.area-other.area)<max(1e-10,A*1e-9,pg.length*2e-9)
 stat=dict(face=i,sourcePrimitive=pi,sourceLocalFace=f['face'],sourceMaterial=m,sourceAreaM2=area,sourceProjectedAreaM2=A,trimmedProjectedAreaM2=removed.area,pairedSingleSideProjectedAreaM2=s.area,unpairedSameSourceProjectedAreaM2=other.area,normalVariationWithinOriginalFace=float(np.max(np.ptp(f['norm'],axis=0))),fragments=0)
 if removed.area<1e-14 and (s.area<1e-14 or abs(s.area-A)<1e-14):
  m2=one(m)if s.area>A*.5 else m;parts[(pi,m2)].append((f['idx'],i));outputAreaByMat[m2]+=area;stat.update(wholeOriginalFaceByteIdentical=True,fragments=1,emittedProjectedAreaM2=A,collapsedProjectAreaM2=0.);faceProof.append(stat);continue
 emitA=0.;collapsedA=0.;fragCount=0
 for region,m2 in [(s,one(m)if s.area else m),(other,m)]:
  for poly in polygons(region):
   if poly.area<1e-15:continue
   # Constrained Delaunay triangles obey exact polygon boundaries, including interior holes.
   tris=shapely.constrained_delaunay_triangles(poly);cover=sum(t.area for t in tris.geoms);assert abs(cover-poly.area)<max(1e-12,poly.area*1e-9),('partition coverage failure',i,cover,poly.area)
   for t in tris.geoms:
    pts=np.array(t.exterior.coords)[:3];xyz,N=facecoord(f,pts);cross=np.cross(xyz[1].astype('f8')-xyz[0],xyz[2].astype('f8')-xyz[0]);z=np.linalg.norm(cross)*.5
    if z<=1e-16 or projected_area(xyz,f)<=1e-16:
     collapsedA+=t.area;collapsed.append({'face':i,'projectedAreaM2':t.area,'reason':'float32 identical/zero area emitted corner; no surface of nonzero metric area lost'});continue
    if cross@f['normal']<0:xyz=xyz[[0,2,1]];N=N[[0,2,1]]
    assert np.max(abs(np.linalg.norm(N,axis=1)-1))<5e-4
    new[(pi,m2)].append((xyz,N,i));emitA+=projected_area(xyz,f);outputAreaByMat[m2]+=z;fragCount+=1
 # Float32 precision bounds the area error by the source perimeter times local coordinate ULP.
 perimeter=pg.length;ulp=np.spacing(np.max(np.abs(f['pos'])).astype('f4'));tol=max(5e-11,perimeter*float(ulp)*3.0)
 assert abs(emitA+collapsedA-keep.area)<tol,('world shape coverage changed',i,emitA,keep.area,tol)
 stat.update(fragments=fragCount,emittedProjectedAreaM2=emitA,collapsedProjectAreaM2=collapsedA,allowedFloat32AreaToleranceM2=tol,actualAreaErrorM2=abs(emitA+collapsedA-keep.area));faceProof.append(stat)
# Existing prims retain exact P/N accessors and exact source face indices. New fragments use only new metric interpolation arrays.
newpr=[];mapping=[]
for pi,q in enumerate(prim):
 keys=sorted(set(k for k in parts if k[0]==pi)|set(k for k in new if k[0]==pi))
 for k in keys:
  m=k[1];old=parts[k];frag=new[k]
  if old:
   row=copy.deepcopy(q);row['indices']=append_acc(np.array([x[0]for x in old]).reshape(-1,1),34963);row['material']=m;newpr.append(row);mapping.append({'sourcePrim':pi,'material':m,'sourceFaces':[x[1]for x in old],'byteIdenticalVertexAttributes':True})
  if frag:
   xyz=np.concatenate([x[0]for x in frag]);N=np.concatenate([x[1]for x in frag]);row=copy.deepcopy(q);row['attributes']={'POSITION':append_acc(xyz,34962),'NORMAL':append_acc(N,34962)};row['indices']=append_acc(np.arange(len(xyz)).reshape(-1,1),34963);row['material']=m;newpr.append(row);mapping.append({'sourcePrim':pi,'material':m,'sourceFaces':[x[2]for x in frag],'byteIdenticalVertexAttributes':False,'interpolatedMetricPositionAndOriginalNormalOnly':True})
# Verify that all untouched original source face corners, normals and material identity remain literally unchanged.
j['meshes'][0]['primitives']=newpr;buf.extend(b'\0'*(-len(buf)%4));j['buffers'][0]['byteLength']=len(buf);s=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();s+=b' '*(-len(s)%4);dest.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(s)+len(buf),len(s),0x4e4f534a)+s+struct.pack('<II',len(buf),0x4e4942)+buf);H=GLB(dest);assert H.blob[:len(origData)]==origData and H.j['materials'][:len(g.j['materials'])]==g.j['materials'];assert H.j['nodes']==g.j['nodes'] and H.j.get('textures')==g.j.get('textures') and H.j.get('images')==g.j.get('images')
unchanged=set(range(len(F)))-set(f['face']for f in faceProof);seen=set()
for p,m in zip(H.j['meshes'][0]['primitives'],mapping):
 ids=H.attr(p['indices']).reshape(-1,3);assert len(ids)==len(m['sourceFaces']);P0=H.attr(p['attributes']['POSITION'])[ids];N0=H.attr(p['attributes']['NORMAL'])[ids]
 for i,k in enumerate(m['sourceFaces']):
  if k in unchanged:
   assert p['material']==F[k]['material']and np.array_equal(P0[i],F[k]['pos'].astype('f4'))and np.array_equal(N0[i],F[k]['norm'].astype('f4'))and k not in seen;seen.add(k)
assert seen==unchanged
receipt={'model':'arch-apartments','target':'architecture/apartments.glb','inputSHA256':sha(source.read_bytes()),'outputSHA256':sha(dest.read_bytes()),'originalTriangles':len(F),'outputTriangles':sum(H.j['accessors'][q['indices']]['count']//3 for q in newpr),'oldPrimitiveCount':len(prim),'newPrimitiveCount':len(newpr),'originalBytesPreservedAsGLBBinaryPrefix':True,'allExistingPBRMaterialsUnchanged':True,'unchangedOriginalFacesWithExactCornerAndMaterialProof':len(seen),'affectedOriginalFaces':len(faceProof),'originalMaterialAreaM2':dict(originalAreaByMat),'outputMaterialAreaM2':dict(outputAreaByMat),'sameFacingRemovedProjectedAreaM2':sum(x['trimmedProjectedAreaM2']for x in faceProof),'physicallyPairedProjectedAreaM2CountingBothSides':sum(x['pairedSingleSideProjectedAreaM2']for x in faceProof),'collapsedFloat32ProjectedAreaM2':sum(x['projectedAreaM2']for x in collapsed),'affectedFaceProof':faceProof,'pairProof':pairProof,'newDrawSourceFaceMapping':mapping,'collapsedProof':collapsed,'method':'Original source material ownership from actual source geometric functions; trim only exact same-facing overlap shared polygon, isolate only genuine opposing overlap patch, standard glTF material culling. Original PBR and all unrelated geometry attributes byte exact; no vertex shift, arbitrary polygon offset, broad cull, or UV repaint.'}
(P/'QA/source-repair-receipt.json').write_text(json.dumps(receipt,indent=2));print({k:v for k,v in receipt.items()if k not in ('affectedFaceProof','pairProof','newDrawSourceFaceMapping','collapsedProof')})
