"""Independent stream/array checks on the exact corrected Hoshino refinement."""
from pathlib import Path
import numpy as np,json,sys,hashlib
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'authoring'));from model_parts import MGLB
src,dst,out=map(Path,sys.argv[1:]);r=json.loads(dst.with_suffix('.refinement.json').read_text());sh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sh(src)==r['sourceSha256']and sh(dst)==r['refinedSha256'];a=MGLB(src);b=MGLB(dst);J=a.j;K=b.j
assert all(J.get(k)==K.get(k) for k in ('materials','textures','images','samplers','nodes','scenes','extensionsUsed'));assert hashlib.sha256(a.blob).hexdigest()==hashlib.sha256(b.blob[:len(a.blob)]).hexdigest();assert K['accessors'][:len(J['accessors'])]==J['accessors']and K['bufferViews'][:len(J['bufferViews'])]==J['bufferViews']
total0=0;total1=0;unchanged=0;checked=0;oldBounds=[];newBounds=[]
for ma,mb in zip(J['meshes'],K['meshes']):
 assert len(ma['primitives'])==len(mb['primitives'])
 for oa,ob in zip(ma['primitives'],mb['primitives']):
  old=oa['attributes'];new=ob['attributes'];assert set(old)==set(new);assert oa['material']==ob['material'];P=a.attr(old['POSITION']);Q=b.attr(new['POSITION']);I=a.attr(oa['indices']).reshape(-1,3);L=b.attr(ob['indices']).reshape(-1,3);total0+=len(I);total1+=len(L);oldBounds.extend([P.min(0),P.max(0)]);newBounds.extend([Q.min(0),Q.max(0)])
  for k in old:assert np.array_equal(a.attr(old[k]),b.attr(new[k])[:len(P)]);checked+=1
  if oa==ob:unchanged+=1;continue
  T=P[I].astype('f8');U=Q[L].astype('f8');ab=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);bb=np.cross(U[:,1]-U[:,0],U[:,2]-U[:,0]);assert np.max(abs(ab.sum(0)-bb.sum(0)))<=max(.00002,np.linalg.norm(ab,axis=1).sum()*2e-6)
  for k in old:
   if not k.startswith('TEXCOORD'):continue
   A=a.attr(old[k])[I].astype('f8');B=b.attr(new[k])[L].astype('f8');a0=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);b0=np.cross(B[:,1]-B[:,0],B[:,2]-B[:,0]);assert abs(a0.sum()-b0.sum())<=max(.00001,np.abs(a0).sum()*2e-6)
assert np.array_equal(np.min(oldBounds,0),np.min(newBounds,0))and np.array_equal(np.max(oldBounds,0),np.max(newBounds,0));assert total0==r['modelTriangleCountBefore']and total1==r['modelTriangleCountAfter'];assert all(x['bboxError']<=1e-6 and x['existingAttributesByteIdenticalDecoded']for x in r['primitiveValidation'])
j={'model':'aki-hoshino','url':'architecture/aki-hoshino.glb','sourceSha256':r['sourceSha256'],'refinedSha256':r['refinedSha256'],'sourceFaces':total0,'refinedFaces':total1,'addedVertices':r['newVertexCount'],'checkedOriginalVertexAttributes':checked,'untouchedPrimitives':unchanged,'unchangedMaterialTextureImageNodeGraph':True,'oldBufferByteIdentical':True,'globalBoundsUnchanged':True,'worldPlanarAreaTolerancePassed':True,'sourceTextureChartAreaTolerancePassed':True,'targetEdge':r['selection']['targetEdge'],'peakProcessMiB':r['peakProcessMiB'],'splitIterations':r['iterations']};out.write_text(json.dumps(j,indent=2));print('independent',checked,'original attribute arrays',unchanged,'untouched primitives; all hashes/geometry/UV/materials PASS')
