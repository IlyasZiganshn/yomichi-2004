"""Repair only specifically inspected old house source physical UV conflicts; all source images/PBR/unique geometry preserved.
Exact physically connected source detail/backing components, not generic material or global cull.
"""
from pathlib import Path
import sys,json,copy,struct,hashlib,collections
import numpy as np
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P.parent/'apartments-overlap-v6/authoring/vendor'));import shapely
from shapely.geometry import Polygon,MultiPolygon
from modelio import GLB
sha=lambda b:hashlib.sha256(b).hexdigest();POLICY={
 'house1':{'sha':'32e0b86e10e10d76591f151e9e5e620d65ff82db6a697f52165b3961c6101867','pairs':[{'a':[1553,1554],'b':[1589,1590],'kind':'same','winner':'a','why':'actual 3.223cm dark fascia underside detail on 10.646cm gridded structural backing; preserve dark fascia atlas and unique gridded backing area'}]},
 'house2':{'sha':'f2c18e4e9c8db2b669918e165b703b795a2c31b9b81f2f6b81c4f634db2d4ea0','pairs':[{'a':list(range(164,176)),'b':list(range(5)),'kind':'same','winner':'a','why':'actual continuous grey source gable roof/fascia atlas over brown broad source wall on right gable x=2.65802; retain roof edge finish, trim only wall polygon under same-facing source finish'}]},
 'house3':{'sha':'758e5d8d164a21c203d97c46f20f53c8bc195f7b11f51aeed08009dd8a5f2801','pairs':[{'a':[1396,1397,1398,1399],'b':[1780,1781],'kind':'opp','why':'actual source blue slender frame component and light jamb/backing opposite-facing shared plane x=3.40572, preserve both UV charts, pair patches single-sided only'},{'a':[1742,1743],'b':[1792,1793],'kind':'opp','why':'actual white door/reveal return opposite-facing pair z=-5.07368; both original UV sides preserved, pair patches single-sided only'}]}}
(P/'policy.json').write_text(json.dumps(POLICY,indent=2));
def append(j,b,A,target):
 A=np.ascontiguousarray(A);assert A.ndim==2
 if target==34963:A=A.astype('<u2'if A.max()<65536 else'<u4');ct=5123 if A.dtype.itemsize==2 else 5125;ty='SCALAR';count=A.size
 else:A=A.astype('<f4');ct=5126;ty='VEC'+str(A.shape[1]);count=len(A)
 b.extend(b'\0'*(-len(b)%4));v=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=len(b),byteLength=A.nbytes,target=target));b.extend(A.tobytes());i=len(j['accessors']);d=dict(bufferView=v,componentType=ct,count=count,type=ty)
 if target==34962:d.update(min=A.min(0).tolist(),max=A.max(0).tolist())
 j['accessors'].append(d);return i

def polys(p):
 if p.is_empty:return []
 if p.geom_type=='Polygon':return [p]
 return [w for v in p.geoms for w in polys(v)]if hasattr(p,'geoms')else []
def only(p):
 q=polys(p);return Polygon()if not q else q[0]if len(q)==1 else MultiPolygon(q)
def union(p):return only(shapely.union_all(p,grid_size=1e-9))if p else Polygon()
def uv_area(t,axes):
 v=t[:,axes].astype('f8');a=v[1]-v[0];b=v[2]-v[0];return abs(a[0]*b[1]-a[1]*b[0])*.5
receipts=[]
for name,pol in POLICY.items():
 f=P/'source'/(name+'.glb');b0=f.read_bytes();assert sha(b0)==pol['sha'];g=GLB(f);j=copy.deepcopy(g.j);b=bytearray(g.blob);assert len(j['meshes'])==1 and len(j['meshes'][0]['primitives'])==1 and j['nodes']==[{'mesh':0}];p=j['meshes'][0]['primitives'][0];at=p['attributes'];assert set(at)=={'POSITION','NORMAL','TEXCOORD_0'};V={k:g.attr(v)for k,v in at.items()};I=g.attr(p['indices']).reshape(-1,3);A={k:v[I].astype('f8')for k,v in V.items()};T=A['POSITION'];N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);area=np.linalg.norm(N,axis=1)*.5;N/=np.maximum(2*area[:,None],1e-30);axis=np.argmax(abs(N),axis=1);axes=[[(int(k)+1)%3,(int(k)+2)%3]for k in axis];G=[Polygon(t[:,uv])for t,uv in zip(T,axes)];cut=collections.defaultdict(list);side=collections.defaultdict(list);pairProof=[]
 for q in pol['pairs']:
  for i in q['a']:
   for k in q['b']:
    dot=N[i]@N[k];assert abs(dot)>.99999 and axis[i]==axis[k],(name,i,k,dot);assert (dot>0)==(q['kind']=='same');assert np.max(abs(T[k]@N[i]-T[i,0]@N[i]))<.00003
    x=G[i].intersection(G[k]);
    if x.is_empty or x.area<1e-12:continue
    if q['kind']=='same':cut[k].append(x)
    else:side[i].append(x);side[k].append(x)
    pairProof.append(dict(sourceFaceA=i,sourceFaceB=k,kind=q['kind'],visibleFinishOrBothSides=q['winner'] if q['kind']=='same'else'both',projectedSharedAreaM2=x.area,planeSeparationM=float(np.max(abs(T[k]@N[i]-T[i,0]@N[i]))),originalWindingDot=float(dot),sourceGeometryWhy=q['why']))
 retain=collections.defaultdict(list);new=collections.defaultdict(list);proof=[];collapsed=[]
 for i in range(len(I)):
  pg=G[i];ar=pg.area
  if i not in cut and i not in side:retain[0].append((I[i],i));continue
  removed=only(shapely.intersection(pg,union(cut.get(i,[])),grid_size=1e-9));keep=only(shapely.difference(pg,removed,grid_size=1e-9));paired=only(shapely.intersection(keep,union(side.get(i,[])),grid_size=1e-9));other=only(shapely.difference(keep,paired,grid_size=1e-9));assert abs(ar-removed.area-keep.area)<max(1e-10,pg.length*2e-9)and abs(keep.area-paired.area-other.area)<max(1e-10,pg.length*2e-9)
  fact=dict(sourceFace=i,originalAreaM2=float(area[i]),originalProjectedAreaM2=ar,trimmedOverlapAreaProjectedM2=removed.area,pairedPhysicalSideAreaProjectedM2=paired.area,remainingOriginalDoubleSideAreaProjectedM2=other.area,normalVariation=float(np.max(np.ptp(A['NORMAL'][i],axis=0))))
  if removed.area<1e-12 and (paired.area<1e-12 or abs(paired.area-ar)<1e-9):retain[1 if paired.area>ar*.5 else 0].append((I[i],i));fact.update(emittedOriginalFaceByteExact=True,fragments=1,interpolatedUVResidual=0.,projectedCoverageErrorM2=0.);proof.append(fact);continue
  t=T[i];uv=axes[i];p2=t[:,uv];mat=np.stack([p2[1]-p2[0],p2[2]-p2[0]],axis=1);inv=np.linalg.inv(mat);allArea=0.;dropped=0.;frags=0;uvErr=0.;normErr=0.
  for mode,region in [(0,other),(1,paired)]:
   for pg2 in polys(region):
    if pg2.area<1e-15:continue
    tris=shapely.constrained_delaunay_triangles(pg2);assert abs(sum(x.area for x in tris.geoms)-pg2.area)<max(1e-12,pg2.area*1e-9)
    for tr in tris.geoms:
     x=np.array(tr.exterior.coords)[:3];B=(x-p2[0])@inv.T;w=np.column_stack([1-B.sum(1),B]);attrs={k:(w@A[k][i]).astype('<f4')for k in at};norm0=w@A['NORMAL'][i];norm1=norm0/np.maximum(np.linalg.norm(norm0,axis=1,keepdims=True),1e-30)
     if np.all(A['NORMAL'][i]==A['NORMAL'][i,0]):attrs['NORMAL']=np.broadcast_to(A['NORMAL'][i,0],(3,3)).astype('<f4').copy()
     else:attrs['NORMAL']=norm1.astype('<f4')
     for k,point in enumerate(x):
      z=np.linalg.norm(p2-point,axis=1);ix=np.argmin(z)
      if z[ix]<2e-10:
       for attr in at:attrs[attr][k]=A[attr][i,ix].astype('f4')
     bb=attrs['POSITION'];cross=np.cross(bb[1].astype('f8')-bb[0],bb[2].astype('f8')-bb[0]);e=uv_area(bb,uv)
     if np.linalg.norm(cross)<1e-14 or e<1e-15:dropped+=tr.area;collapsed.append({'sourceFace':i,'areaProjectedM2':tr.area});continue
     uvErr=max(uvErr,float(np.max(abs(attrs['TEXCOORD_0'].astype('f8')-w@A['TEXCOORD_0'][i]))));normErr=max(normErr,float(np.max(abs(attrs['NORMAL'].astype('f8')-norm1))));assert uvErr<2e-6 and normErr<2e-6;assert np.max(abs(np.linalg.norm(attrs['NORMAL'],axis=1)-1.))<5e-4
     if cross@N[i]<0:attrs={k:v[[0,2,1]]for k,v in attrs.items()}
     new[mode].append((attrs,i));allArea+=e;frags+=1
  err=abs(allArea+dropped-keep.area);tol=max(5e-11,pg.length*float(np.spacing(np.max(abs(t)).astype('f4')))*3);assert err<tol,(name,i,err,tol);fact.update(fragments=frags,emittedProjectedAreaM2=allArea,quantizedZeroAreaM2=dropped,projectedCoverageErrorM2=err,interpolatedUVResidual=uvErr,interpolatedNormalResidual=normErr);proof.append(fact)
 original_mat=p['material'];assert original_mat==0;newcols=[];mapping=[]
 # Preserve a unified source vertex table with original per-attribute prefix bytes; only append new fragment vertices.
 # One original draw for same-facing trim homes and two physically distinct sides for house3; no additional draw for appended fragments.
 extra=[x for m in (0,1)for x in new[m]];attrs={}
 for k in at:
  vals=np.concatenate([V[k],np.concatenate([x[0][k]for x in extra])])if extra else V[k];assert np.array_equal(vals[:len(V[k])],V[k]);attrs[k]=append(j,b,vals,34962)
 offset=len(V['POSITION'])
 for mode in [0,1]:
  if not retain[mode]and not new[mode]:continue
  if mode:
   m=copy.deepcopy(j['materials'][original_mat]);m['doubleSided']=False;m['name']+=' | actual opposing source contact side';j['materials'].append(m)
  newids=np.arange(offset,offset+len(new[mode])*3).reshape(-1,3);offset+=len(new[mode])*3;ids=np.concatenate([np.array([x[0]for x in retain[mode]],dtype=int).reshape(-1,3),newids]);q=copy.deepcopy(p);q['attributes']=attrs;q['material']=mode;q['indices']=append(j,b,ids.reshape(-1,1),34963);newcols.append(q);mapping.append(dict(material=mode,sourceFaces=[x[1]for x in retain[mode]]+[x[1]for x in new[mode]],exactOriginalVertexPrefix=True,originalFaceCount=len(retain[mode]),interpolatedFragmentCount=len(new[mode])))
 j['meshes'][0]['primitives']=newcols;b.extend(b'\0'*(-len(b)%4));j['buffers'][0]['byteLength']=len(b);s=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();s+=b' '*(-len(s)%4);out=P/'pack/architecture'/(name+'.glb');out.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(s)+len(b),len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x4e4942)+b);h=GLB(out);assert h.blob[:len(g.blob)]==g.blob and h.j['images']==g.j['images'] and h.j['textures']==g.j['textures'] and h.j['materials'][:len(g.j['materials'])]==g.j['materials'];untouched=set(range(len(I)))-set(x['sourceFace']for x in proof);seen=set()
 for p1,m in zip(h.j['meshes'][0]['primitives'],mapping):
  i1=h.attr(p1['indices']).reshape(-1,3);v1={k:h.attr(a)[i1]for k,a in p1['attributes'].items()}
  for f1,k in enumerate(m['sourceFaces']):
   if k in untouched:
    assert p1['material']==0 and all(np.array_equal(v1[x][f1],A[x][k].astype('f4'))for x in at)and k not in seen;seen.add(k)
 assert seen==untouched
 imageSHA=[sha(g.view(im['bufferView']))for im in g.j['images']];assert imageSHA==[sha(h.view(im['bufferView']))for im in h.j['images']]
 rece=dict(model='arch-'+name,target='architecture/'+name+'.glb',sourceSHA256=pol['sha'],outputSHA256=sha(out.read_bytes()),originalTriangles=len(I),outputTriangles=sum(h.j['accessors'][q['indices']]['count']//3 for q in newcols),untouchedOriginalFacesExact=len(seen),affectedOriginalFaces=len(proof),originalSourceImageSHA256=imageSHA,allOriginalPBRExact=True,allOriginalBinaryAttributesAndImageBytesPrefixExact=True,originalTexturesAndUVChartsRetained=True,sourcePairProof=pairProof,sourceFaceCoverageProof=proof,newDrawSourceFaceMapping=mapping,trimmedSameFacingOverlapProjectedM2=sum(x['trimmedOverlapAreaProjectedM2']for x in proof),pairedPhysicalSideAreaProjectedM2=sum(x['pairedPhysicalSideAreaProjectedM2']for x in proof),newFloat32CollapsedSourceAreaProjectedM2=sum(x['areaProjectedM2']for x in collapsed),maxAffineSourceUVInterpolationResidual=max((x['interpolatedUVResidual']for x in proof),default=0))
 receipts.append(rece);print(name,'faces',len(I),'->',rece['outputTriangles'],'affected',len(proof),'actual source pairs',len(pairProof),'trim',rece['trimmedSameFacingOverlapProjectedM2'],'side',rece['pairedPhysicalSideAreaProjectedM2'],'SHA',rece['outputSHA256'],flush=True)
(P/'QA/source-repair-receipt.json').write_text(json.dumps(receipts,indent=2))
