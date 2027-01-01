"""Optional conservative topology refinement for sparse imported optical targets.
Not a new asset, not a model substitute: split long edges of selected static
opaque source triangles in-place on an isolated copy. Preserve the source
triangle plane/silhouette/material slots, UV charts, vertex colours, smooth
normals and hierarchy; actual input GLB and output SHA are reported. Runtime
and mixed BVH must use the exact same refined file. Near room targets can use
0.3–0.45m, façades .5–.75m. Do not refine foliage/background.
"""
from pathlib import Path
import argparse,json,struct,math,hashlib,copy
import numpy as np
import surface_receivers as S
from models import av

SUPPORTED={'POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','TEXCOORD_2','COLOR_0','TANGENT'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def refine_triangle_mesh(attrs,ids,maxMetric,maxTris):
 # A flagged long edge receives the same midpoint on EVERY indexed triangle
 # referencing it. UV duplicate endpoints use independent attribute interpolation
 # but exact coordinates/criterion, so their midpoint positions still coincide.
 fields={k:list(np.array(a,'f4'))for k,a in attrs.items()};tri=[tuple(map(int,z))for z in ids];mid={};subdivided=0;original=len(tri);passes=0
 def edge(a,b):return (a,b)if a<b else(b,a)
 def midpoint(a,b):
  k=edge(a,b)
  if k in mid:return mid[k]
  j=len(fields['POSITION'])
  for key,z in fields.items():
   v=(z[a]+z[b])*.5
   if key=='NORMAL':v=S.normalise(v).astype('f4')
   if key=='TANGENT':
    if np.sign(z[a][3])!=np.sign(z[b][3]):raise ValueError('Tangent sign changes on a geometric edge; preserve chart handedness before refinement')
    v[:3]=S.normalise(v[:3]);v[3]=z[a][3]
   z.append(v)
  mid[k]=j;return j
 for phase in range(24):
  marks={edge(a,b)for t in tri for a,b in [(t[0],t[1]),(t[1],t[2]),(t[2],t[0])]if np.linalg.norm(fields['POSITION'][a].astype(float)-fields['POSITION'][b])>maxMetric*(1+1e-7)}
  if not marks:break
  ntri=[]
  def insert(t):
   nonlocal subdivided
   for k in range(3):
    a,b,c=t[k],t[(k+1)%3],t[(k+2)%3]
    if edge(a,b) in marks:
     m=midpoint(a,b);subdivided+=1;insert((a,m,c));insert((m,b,c));return
   ntri.append(t)
  for t in tri:insert(t)
  tri=ntri;passes+=1
  if len(tri)>maxTris:raise RuntimeError(f'Refinement exceeded explicit face budget ({len(tri)} > {maxTris})')
 else:raise RuntimeError('Exceeded refinement convergence limit')
 x={k:np.asarray(v,'<f4')for k,v in fields.items()};J=np.asarray(tri,'<u4');P=x['POSITION'];t0=attrs['POSITION'][ids];t1=P[J];A0=np.cross(t0[:,1]-t0[:,0],t0[:,2]-t0[:,0]);A1=np.cross(t1[:,1]-t1[:,0],t1[:,2]-t1[:,0]);a0=float(np.linalg.norm(A0.astype(float),axis=1).sum()*.5);a1=float(np.linalg.norm(A1.astype(float),axis=1).sum()*.5);maxerr=float(np.max(abs(np.array([P.min(0),P.max(0)])-np.array([attrs['POSITION'].min(0),attrs['POSITION'].max(0)]))));assert abs(a1-a0)<=max(.00001,a0*1e-6) and maxerr<1e-6;maxedge=max(np.linalg.norm(t1[:,i]-t1[:,(i+1)%3],axis=1).max(initial=0)for i in range(3));return x,J,{'facesBefore':original,'facesAfter':len(J),'vertexCountBefore':len(attrs['POSITION']),'vertexCountAfter':len(P),'sharedMidpoints':len(mid),'areaBefore':a0,'areaAfter':a1,'areaError':abs(a1-a0),'maxLocalEdgeAfter':float(maxedge),'bboxError':maxerr,'passes':passes}

def refine_glb(src,dest,limit,maxScale,maxTris,include=None,exclude=()):
 j,b=S.decode(src);j=copy.deepcopy(j);binary=bytearray(b);assert len(j['buffers'])==1 and 'uri'not in j['buffers'][0];rows=[];faceCount=0
 def append(a,kind):
  n=next(k for k in ['SCALAR','VEC2','VEC3','VEC4']if (1 if k=='SCALAR'else int(k[-1]))==(a.shape[1] if a.ndim==2 else 1));align=(-len(binary))%4;binary.extend(b'\0'*align);buf=a.tobytes();v={'buffer':0,'byteOffset':len(binary),'byteLength':len(buf)};iv=len(j['bufferViews']);j['bufferViews'].append(v);binary.extend(buf);ac={'bufferView':iv,'componentType':kind,'count':len(a),'type':n};i=len(j['accessors']);j['accessors'].append(ac);return i
 for mi,mesh in enumerate(j['meshes']):
  for i,p in enumerate(mesh['primitives']):
   n=p.get('material');m=j['materials'][n]if n is not None else {};a=p['attributes'];inds=S.triangle_indices(j,b,p);faceCount+=len(inds)
   if m.get('alphaMode','OPAQUE')!='OPAQUE' or 'KHR_materials_unlit'in m.get('extensions',{}):continue
   if m.get('name','') in exclude or(include is not None and m.get('name','')not in include):continue
   if not set(a)<=SUPPORTED or 'targets'in p:raise ValueError('unsupported dynamic/custom vertex attribute; no silent removal')
   A={n:av(j,b,k).astype('f4')for n,k in a.items()};W=A['POSITION'][inds];longest=max(np.linalg.norm(W[:,k]-W[:,(k+1)%3],axis=1).max(initial=0)for k in range(3));localLimit=limit/maxScale
   if longest<=localLimit:continue
   x,tri,r=refine_triangle_mesh(A,inds,localLimit,maxTris);r.update(meshIndex=mi,primitiveIndex=i,worldScaleBound=maxScale,limitMeters=limit);faceCount+=len(tri)-len(inds)
   p['attributes']={n:append(q,5126)for n,q in x.items()};p['indices']=append(tri.reshape(-1),5125);p['mode']=4;p['extras']=dict(p.get('extras',{}),receiverRefinement={'sourcePrimitive':i,'maxEdgeMeters':limit,'unchangedSourceSurface':True});rows.append(r)
   P=x['POSITION'];ac=j['accessors'][p['attributes']['POSITION']];ac.update(min=P.min(0).tolist(),max=P.max(0).tolist())
 if faceCount>maxTris:raise RuntimeError(f'Author model exceeds total face budget: {faceCount}')
 j['buffers'][0]['byteLength']=len(binary);doc=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();doc+=b' '*((-len(doc))%4);binary.extend(b'\0'*((-len(binary))%4));dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(struct.pack('<4sIIII',b'glTF',2,len(binary)+len(doc)+28,len(doc),0x4e4f534a)+doc+struct.pack('<II',len(binary),0x004e4942)+binary);return {'sourceSHA256':sha(src),'refinedSHA256':sha(dest),'sourceClass':'unchanged licensed source surface / edge subdivision only','maxWorldEdgeMeters':limit,'refinedPrimitives':rows,'outputTriangleCount':faceCount}

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('dest',type=Path);p.add_argument('--max-edge',type=float,default=.55);p.add_argument('--max-world-scale',type=float,default=1.0);p.add_argument('--max-faces',type=int,default=160000);p.add_argument('--include-materials',type=Path,help='Optional exact JSON string array');p.add_argument('--exclude-materials',type=Path,help='Optional exact JSON string array');a=p.parse_args();assert a.source.resolve()!=a.dest.resolve() and .15<=a.max_edge<=1.5 and a.max_world_scale>0;res=refine_glb(a.source,a.dest,a.max_edge,a.max_world_scale,a.max_faces,json.loads(a.include_materials.read_text()) if a.include_materials else None,json.loads(a.exclude_materials.read_text())if a.exclude_materials else []);a.dest.with_suffix('.refinement.json').write_text(json.dumps(res,indent=1));print(json.dumps({k:v for k,v in res.items()if k!='refinedPrimitives'},indent=1))
if __name__=='__main__':main()
