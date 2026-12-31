"""Budgeted, conforming near-surface refinement for V4 GI on copied source GLBs.
Select broad near-planar opaque faces only; small/curved trim and excluded roof
or props stay on source triangulation. Shared geometric edges get identical
midpoints across duplicate UV/material vertices. No source texture/material,
existing vertex attribute, authored pose or triangle surface is replaced.
"""
from pathlib import Path
import argparse,hashlib,json,math,struct,copy,time,resource
import numpy as np
import surface_receivers as S
from models import av
from refine_receivers import SUPPORTED

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def edges(t):return t[:,[[0,1],[1,2],[2,0]]]
def enkey(P,I):
 # Raw positions rounded at one micron; all eligible models are static Y-up
 # author models. Equal coordinate roots must yield equal midpoint coordinates.
 a=np.rint(P[I[:,0]].astype('f8')*1e6).astype('i8');b=np.rint(P[I[:,1]].astype('f8')*1e6).astype('i8');swap=(a[:,0]>b[:,0])|((a[:,0]==b[:,0])&(a[:,1]>b[:,1]))|((a[:,0]==b[:,0])&(a[:,1]==b[:,1])&(a[:,2]>b[:,2]));return np.concatenate([np.where(swap[:,None],b,a),np.where(swap[:,None],a,b)],axis=1)
def edge_lookup(keys,marks):
 # All arrays are fixed six-int keys. np.void byte comparison enables
 # efficient membership without allocating a Python object for every edge.
 dt=np.dtype((np.void,keys.dtype.itemsize*keys.shape[1]));a=np.ascontiguousarray(keys).view(dt).reshape(-1);b=np.ascontiguousarray(marks).view(dt).reshape(-1);return np.isin(a,b)

def one_split(attrs,tri,eligible,midEdges,hit):
 P=attrs['POSITION'];a=edges(tri).reshape(-1,2);valid=hit.reshape(-1);selected=np.sort(a[valid],axis=1);Q,inv=np.unique(selected,axis=0,return_inverse=True);M=np.full(len(a),-1,dtype='i8');M[valid]=len(P)+inv;M=M.reshape(-1,3);n=len(Q);newAttrs={}
 for key,v in attrs.items():
  vals=(v[Q[:,0]]+v[Q[:,1]])*.5 if n else np.empty((0,v.shape[1]),dtype='f4');# no normal renormalization: interpolate exact original authored data
  if key=='TANGENT' and n:
   if np.any(np.sign(v[Q[:,0],3])!=np.sign(v[Q[:,1],3])):raise ValueError('Tangent handedness seam on chosen source edge')
   vals[:,3]=v[Q[:,0],3]
  newAttrs[key]=np.concatenate([v,vals.astype('<f4')],axis=0)
 bits=(M[:,0]>=0).astype('u1')+2*(M[:,1]>=0).astype('u1')+4*(M[:,2]>=0).astype('u1');new=[];flags=[]
 # Exact oriented subdivision patterns; common edge split on both triangles.
 for b,pat in {0:[[0,1,2]],1:[[0,3,2],[3,1,2]],2:[[1,4,0],[4,2,0]],4:[[2,5,1],[5,0,1]],3:[[0,3,2],[3,4,2],[3,1,4]],6:[[1,4,0],[4,5,0],[4,2,5]],5:[[2,5,1],[5,3,1],[5,0,3]],7:[[0,3,5],[3,1,4],[5,4,2],[3,4,5]]}.items():
  s=bits==b
  if not s.any():continue
  r=np.concatenate([tri[s],M[s]],axis=1);new.append(r[:,np.asarray(pat)].reshape(-1,3));flags.append(np.repeat(eligible[s],len(pat)))
 return newAttrs,np.concatenate(new),np.concatenate(flags),n

def measure(A,I):
 # Float64 area accumulation avoids treating rounding as surface change.
 t=A['POSITION'][I].astype('f8');a=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=float(np.linalg.norm(a,axis=1).sum()*.5);uvArea={}
 for key,x in A.items():
  if key.startswith('TEXCOORD_')and x.shape[1]==2:
   u=x[I].astype('f8');a=u[:,1]-u[:,0];b=u[:,2]-u[:,0];uvArea[key]=float(np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0]).sum()*.5)
 return area,uvArea

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('dest',type=Path);p.add_argument('--exclude',type=Path,required=True);p.add_argument('--model',required=True);p.add_argument('--target-edge',type=float,default=.60);p.add_argument('--min-area',type=float,default=.14);p.add_argument('--min-altitude',type=float,default=.18);p.add_argument('--max-faces',type=int,default=260000);p.add_argument('--max-add-verts',type=int,default=18000);args=p.parse_args();t0=time.monotonic();src=args.source.resolve();dst=args.dest.resolve();assert src!=dst and src.is_file();j,b=S.decode(src);j=copy.deepcopy(j);assert len(j['buffers'])==1 and 'uri'not in j['buffers'][0];originalGraph=hashlib.sha256(json.dumps({k:j.get(k)for k in ['materials','textures','images','samplers','nodes','scenes']},sort_keys=True).encode()).hexdigest();ex=json.loads(args.exclude.read_text()).get('excludeMaterialsByModel',{}).get(args.model,[]);binary=bytearray(b);prims=[];tri0=0;verticesChosen=0;eligible0=0;budgets=[]
 # The requested targets are authored as single identity/PBR static meshes.
 # If a vertex has node scale the caller must route through the general metric
 # refinement; do not silently call its local lengths world lengths.
 for nd in j['nodes']:
  if 'mesh'in nd:
   X=S.trs(nd);assert np.max(abs(X-np.eye(4)))<1e-7,'Nonidentity model node transform needs explicit world scale audit'
 for mi,m in enumerate(j['meshes']):
  for pi,v in enumerate(m['primitives']):
   at=v['attributes'];I=S.triangle_indices(j,b,v).astype('i8');tri0+=len(I);ma=j['materials'][v['material']]if 'material'in v else {};material=ma.get('name','');
   if ma.get('alphaMode','OPAQUE')!='OPAQUE' or 'KHR_materials_unlit'in ma.get('extensions',{})or material in ex:continue
   if set(at)-SUPPORTED or 'targets'in v:raise ValueError(f'Unknown/dynamic attribute in {args.model}: {at}')
   A={k:av(j,b,x).astype('<f4')for k,x in at.items()};P=A['POSITION'];T=P[I].astype('f8');maxL=np.max(np.linalg.norm(T[:,[1,2,0]]-T,axis=-1),axis=1);area=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)*.5;alt=2*area/np.maximum(maxL,1e-12);near=(area>=args.min_area)&(alt>=args.min_altitude)&(maxL>args.target_edge)
   if 'NORMAL'in A:
    N=S.normalise(A['NORMAL'][I].astype('f8'));near&=np.min(np.sum(N*N[:,[1,2,0]],axis=-1),axis=1)>.985
   eligible0+=int(near.sum());count=len(P);verticesChosen+=count;prims.append({'mesh':mi,'primitive':pi,'material':material,'orig':A,'I0':I,'A':A,'I':I,'near':near,'nearOriginal':int(near.sum()),'v':v,'materialId':v.get('material'),'origBBox': np.stack([P.min(0),P.max(0)])});
 assert prims;trace=[];beforeChosen=sum(len(r['I']) for r in prims);others=tri0-beforeChosen;allMidpoints=0
 for phase in range(12):
  marked=[]
  for r in prims:
   I=r['I'];P=r['A']['POSITION'];ev=edges(I[r['near']]).reshape(-1,2)
   if not len(ev):continue
   lengths=np.linalg.norm(P[ev[:,1]].astype('f8')-P[ev[:,0]],axis=1)
   chosen=ev[lengths>args.target_edge*(1+1e-6)];
   if len(chosen):marked.append(enkey(P,chosen))
  if not marked:break
  M=np.unique(np.concatenate(marked),axis=0);traceOne={'iteration':phase+1,'physicalLongEdges':len(M),'splitRefs':0,'duplicateChartPropagation':0,'midpoints':0};added=0;faceCount=others
  for r in prims:
   P=r['A']['POSITION'];I=r['I'];E=edges(I).reshape(-1,2);key=enkey(P,E);hit=edge_lookup(key,M).reshape(-1,3);n=int(hit.sum());traceOne['splitRefs']+=n
   if not n:faceCount+=len(I);continue
   localFromBroad=hit[r['near']].sum();traceOne['duplicateChartPropagation']+=int(n-localFromBroad);A,J,v,ct=one_split(r['A'],I,r['near'],E,hit);traceOne['midpoints']+=ct;added+=ct;faceCount+=len(J);r.update(A=A,I=J,near=v)
  allMidpoints+=added;traceOne['allFaces']=faceCount;traceOne['cumulativeNewVertices']=allMidpoints;trace.append(traceOne)
  if faceCount>args.max_faces or allMidpoints>args.max_add_verts:raise RuntimeError(f'Explicit geometry budget exceeded ({faceCount} tris,{allMidpoints} new vertices); retry a larger edge limit or stricter coarse filter')
 else:raise RuntimeError('Refinement did not reach target broad edge limit')
 def append(A,kind,scalar=False):
  dt='SCALAR' if scalar else 'VEC'+str(A.shape[1]);binary.extend(b'\0'*((-len(binary))%4));buf=A.tobytes();off=len(binary);v=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(buf)});binary.extend(buf);ac=len(j['accessors']);j['accessors'].append({'bufferView':v,'componentType':kind,'count':len(A),'type':dt});return ac
 summary=[];totalAfter=others
 for r in prims:
  old,A,I,J=r['orig'],r['A'],r['I0'],r['I'];totalAfter+=len(J);v=r['v'];P=A['POSITION'];n=len(old['POSITION']);b0,uv0=measure(old,I);b1,uv1=measure(A,J);bbox=float(np.max(abs(np.stack([P.min(0),P.max(0)])-r['origBBox'])));uvErr=max([abs(uv0[k]-uv1[k]) for k in uv0]+[0]);assert abs(b0-b1)<=max(.00001,b0*1e-6) and bbox<=1e-6 and uvErr<=max(.000005, max(uv0.values(),default=0)*1e-6);assert all(np.array_equal(A[k][:n],arr) for k,arr in old.items());assert v.get('material')==r['materialId'];selected=r['near'];length=0
  if selected.any():T=P[J[selected]];length=float(np.linalg.norm(T[:,[1,2,0]]-T,axis=-1).max());assert length<=args.target_edge*(1+2e-6)
  if len(P)==n and len(J)==len(I):continue
  v['attributes']={k:append(a.astype('<f4'),5126)for k,a in A.items()};v['indices']=append(J.reshape(-1).astype('<u4'),5125,True);v['mode']=4;ac=j['accessors'][v['attributes']['POSITION']];ac.update(min=P.min(0).tolist(),max=P.max(0).tolist());v['extras']=dict(v.get('extras',{}),receiverTopologyRefinement={'sourcePrimitive':r['primitive'],'targetCoarseEdgeMeters':args.target_edge,'sourceSurfaceUnchanged':True});summary.append({'mesh':r['mesh'],'primitive':r['primitive'],'material':r['material'],'verticesBefore':n,'verticesAfter':len(P),'trianglesBefore':len(I),'trianglesAfter':len(J),'initialBroadFaces':r['nearOriginal'],'finalBroadFaces':int(selected.sum()),'maxRefinedBroadEdgeMeters':length,'sourceAreaMeters2':b0,'newAreaMeters2':b1,'uvAreaError':uvErr,'bboxError':bbox,'existingAttributesByteIdenticalDecoded':True})
 assert originalGraph==hashlib.sha256(json.dumps({k:j.get(k)for k in ['materials','textures','images','samplers','nodes','scenes']},sort_keys=True).encode()).hexdigest();j['buffers'][0]['byteLength']=len(binary);doc=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();doc+=b' '*((-len(doc))%4);binary.extend(b'\0'*((-len(binary))%4));dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(struct.pack('<4sIIII',b'glTF',2,len(binary)+len(doc)+28,len(doc),0x4e4f534a)+doc+struct.pack('<II',len(binary),0x004e4942)+binary)
 r={'id':args.model,'sourceSha256':sha(src),'refinedSha256':sha(dst),'sourceAndNewMaterialGraphSha256':originalGraph,'selection':{'targetEdge':args.target_edge,'minArea':args.min_area,'minAltitude':args.min_altitude,'excludedMaterials':ex},'modelTriangleCountBefore':tri0,'modelTriangleCountAfter':totalAfter,'targetPositionCountBefore':verticesChosen,'newVertexCount':allMidpoints,'coarsePlanarTriangleCount':eligible0,'iterations':trace,'primitiveValidation':summary,'peakProcessMiB':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),'seconds':round(time.monotonic()-t0,2)};dst.with_suffix('.refinement.json').write_text(json.dumps(r,indent=1));print(json.dumps({k:v for k,v in r.items()if k not in ('primitiveValidation','iterations')},indent=1))
if __name__=='__main__':main()
