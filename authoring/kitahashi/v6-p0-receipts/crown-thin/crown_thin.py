"""Exact V6 crown field FCUC decorative plate bodies only. Physical folded seam
adaptation; preserve real macro crown and all material IDs/UVs/plate projected shapes.
Reference Japanese sheet manufacturer Hayabuki/Hishibuki copper 0.35/0.4/0.5mm, CDA
flat lock sheet seam drawing: thin multi-ply fold, not 15–24mm sculpted edges."""
import math,copy,sys,json,hashlib,struct,collections
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from modelio import GLB
src,output,receipt=map(Path,sys.argv[1:]);raw=src.read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(raw)=='1cc136286f76cc78722bf61962083f784795200c1aa02ddb024eda487b8c33c9'
g=GLB(src);j=copy.deepcopy(g.j);buf=bytearray(g.blob);assert len(j['nodes'])==len(j['meshes'])==1
back=-.0019200001;mincap=.010454545;maxcap=.021818181;actual_min=.0023;actual_max=.0029
refs=[{'url':'https://www.yamauchi-metal.co.jp/english/pg126.html','title':'Yamauchi Metal Hishibuki Japanese wall/roof diamond sheet cladding','observed':'Architectural copper sheet 0.35/0.4/0.5 mm; traditional-modern interlocked wall/roof cladding.'},{'url':'https://www.yamauchi-metal.co.jp/english/pg120.html','title':'Yamauchi Metal Sakigake','observed':'Traditional Japanese-style flat seam roofing, family sold since 1980.'},{'url':'https://live.copper.org/publications/pub_list/pdf/A4050-Architectural-Handbook.pdf#page=258','title':'Copper Development Association Copper in Architecture Design Handbook','observed':'Folded flat seam geometry uses thin multi-ply locks; target 2.3–2.9mm exposed relief is an adaptation estimate, not measured historical building.'}]
def append(p,key,V):
 orig=j['accessors'][p['attributes'][key]];z=np.ascontiguousarray(V,'<f4');buf.extend(b'\0'*(-len(buf)%4));off=len(buf);b=z.tobytes();buf.extend(b);bv=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=len(b),target=34962));ac=copy.deepcopy(orig);ac.pop('byteOffset',None);ac['bufferView']=bv;ac['count']=len(z);assert ac['componentType']==5126
 if 'min'in ac:ac['min']=z.min(axis=0).tolist()
 if 'max'in ac:ac['max']=z.max(axis=0).tolist()
 p['attributes'][key]=len(j['accessors']);j['accessors'].append(ac)
proof=[];offset=0
for pi,q in enumerate(g.j['meshes'][0]['primitives']):
 I=g.attr(q['indices']).reshape(-1,3);m=q['material'];count=len(I)
 if m not in [2,3,4]:offset+=count;continue
 P=g.attr(q['attributes']['POSITION']);N=g.attr(q['attributes']['NORMAL']);T=P[I];assert len(P)==len(N)
 # Actual plate components have equal original back plane and ~101mm course
 # pitch; source component count exactly matches dark476/brown188, green
 # 553 incl 33 previous V6 exact paired-surface triangulation fragments.
 U,V=np.unique(np.round(T.reshape(-1,3),6),axis=0,return_inverse=True);ix=V.reshape(-1,3);Ui=ix.ravel();Vi=ix[:,[1,2,0]].ravel();_,c=connected_components(coo_matrix((np.ones(len(Ui)),(Ui,Vi)),shape=(len(U),len(U))),directed=False);fc=c[ix[:,0]]
 group=collections.defaultdict(list)
 for k,z in enumerate(fc):group[z].append(k)
 selected=[];newP=P.copy();newN=N.copy();seen=set();faces=set()
 for c,ids in group.items():
  lo=T[ids].min((0,1));hi=T[ids].max((0,1));dim=hi-lo
  if not (lo[1]>=5.869 and abs(lo[2]-back)<2e-6 and hi[2]<.031 and dim[1]<=.102 and dim[0]<.85):continue
  assert len(ids)>=12 and .01045<=hi[2]<=.02182 and np.max(np.abs(dim[:2]))>.08
  vv=np.unique(I[ids]);assert not seen.intersection(vv);seen.update(vv);faces.update(ids)
  cap=float(hi[2]);target=actual_min+(cap-mincap)/(maxcap-mincap)*(actual_max-actual_min)
  # Leave at least 0.48mm separation from the exact retained
  # original curved border plate backs at z=.001818m, discovered
  # independently by current-world pair test. Keep cap >2mm above
  # continuous z=0 field, and <3mm from it.
  assert target-.001818>.00047 and .003636-target>.0007
  scale=(target-back)/(cap-back)
  # Retain source XY shape, existing cap/backs normal direction and texture
  # charts, only reduce thickness along local building facade outward Z.
  z0=P[vv,2].astype('f8');newP[vv,2]=back+scale*(z0-back)
  NN=N[vv].astype('f8');NN[:,2]/=scale;NN/=np.maximum(np.linalg.norm(NN,axis=1,keepdims=True),1e-20);newN[vv]=NN.astype('f4')
  assert np.array_equal(P[vv,:2],newP[vv,:2]) and np.isfinite(newN[vv]).all()
  # Original complete back surface remains embedded in actual continuous z=0
  # field, original front cap maintains independent nonzero physical separation.
  assert np.min(newP[vv,2])<-0.00191 and .00229<=np.max(newP[vv,2])<=.00291
  selected.append(dict(originalFaceIndices=[int(offset+k) for k in ids],originalPrimitiveFaceIndices=ids,sourceVertexIndices=vv.tolist(),xyBounds=[lo[:2].tolist(),hi[:2].tolist()],originalThicknessM=float(cap-back),sourceCapZ_m=cap,visibleCapReliefMAboveField=target,backPlaneZ_m=back,scale=scale))
 unselected=np.setdiff1d(np.arange(count),list(faces));assert not seen.intersection(np.unique(I[unselected]))
 assert np.array_equal(newP[I[unselected]],P[I[unselected]]) and np.array_equal(newN[I[unselected]],N[I[unselected]])
 assert sum(len(x['originalFaceIndices'])for x in selected)=={2:553,3:476,4:188}[m],(pi,m,len(selected))
 assert len(selected)=={2:38,3:32,4:15}[m]
 pn=newP[I];area=np.linalg.norm(np.cross(pn[:,1]-pn[:,0],pn[:,2]-pn[:,0]),axis=1);oldarea=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)
 assert np.all(area[list(faces)]>0) and np.all(oldarea[list(faces)]>0)
 assert np.allclose(np.linalg.norm(newN,axis=1),1,atol=.001)
 np0=j['meshes'][0]['primitives'][pi];append(np0,'POSITION',newP);append(np0,'NORMAL',newN)
 proof.append(dict(primitive=pi,material=m,materialName=j['materials'][m]['name'],numberOfComponents=len(selected),touchedFaces=len(faces),touchedVertexCount=len(seen),changedPositionVertices=int(np.sum((newP!=P).any(axis=1))),unchangedOtherTriangles=count-len(faces),components=selected))
 offset+=count
assert len(proof)==3 and sum(x['touchedFaces']for x in proof)==1217
assert j['materials']==g.j['materials']and j['textures']==g.j['textures']and j['images']==g.j['images']and j['nodes']==g.j['nodes']and buf[:len(g.blob)]==g.blob
buf.extend(b'\0'*(-len(buf)%4));j['buffers'][0]['byteLength']=len(buf);txt=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();txt+=b' '*(-len(txt)%4);b=struct.pack('<4s4I',b'glTF',2,len(txt)+len(buf)+28,len(txt),0x4e4f534a)+txt+struct.pack('<2I',len(buf),0x004e4942)+buf;output.write_bytes(b)
r=dict(model='aki-hoshino',inputSha256=sha(raw),outputSha256=sha(b),originalFaces=offset,outputFaces=offset,decorativePlateBodies=85,affectedTriangles=1217,oldThicknessM=[float(min(c['originalThicknessM']for x in proof for c in x['components'])),float(max(c['originalThicknessM']for x in proof for c in x['components']))],newVisibleReliefM=[min(c['visibleCapReliefMAboveField']for x in proof for c in x['components']),max(c['visibleCapReliefMAboveField']for x in proof for c in x['components'])],physicalOriginalBackAndFieldRetained=True,sourceUVAndIndicesExact=True,allMaterialsAndImagesExact=True,allOtherTrianglesByteIdentical=True,metricSourceReferences=refs,components=proof)
receipt.write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items()if k not in ['components','metricSourceReferences']})
