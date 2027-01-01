"""Independent byte/attribute/topology checks on isolated adapted optical models."""
from pathlib import Path
import argparse,json,hashlib,math,collections
import numpy as np
import surface_receivers as S
from models import av

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('refined',type=Path);p.add_argument('out',type=Path);q=p.parse_args();doc=json.loads((q.authored/'imports/placements.json').read_text());targets=json.loads((Path(__file__).resolve().parent/'targets-v4-provisional.json').read_text())['models'];results=[]
 for m in doc['models']:
  model=m['id']
  if model not in targets:continue
  src=q.authored/'imports'/m['url'];dst=q.refined/m['url'];r=json.loads(dst.with_suffix('.refinement.json').read_text());assert sha(src)==r['sourceSha256']and sha(dst)==r['refinedSha256'];a,x=S.decode(src);b,y=S.decode(dst);fields=['materials','textures','images','samplers','nodes','scenes'];assert all(a.get(k)==b.get(k) for k in fields);assert y[:len(x)].tobytes()==x.tobytes(),'Source glTF binary data modified';assert b['accessors'][:len(a['accessors'])]==a['accessors'] and b['bufferViews'][:len(a['bufferViews'])]==a['bufferViews'];sourceFaces=0;refinedFaces=0;sourceBounds=[];refinedBounds=[];unchangedPrims=0;attrsVerified=0;normalRows=0;chartBoundary={};meta={}
  for mi,(o,n) in enumerate(zip(a['meshes'],b['meshes'])):
   assert len(o['primitives'])==len(n['primitives']);
   for pi,(pp,qq) in enumerate(zip(o['primitives'],n['primitives'])):
    assert pp.get('material')==qq.get('material') and set(pp['attributes'])==set(qq['attributes']);I=S.triangle_indices(a,x,pp);J=S.triangle_indices(b,y,qq);sourceFaces+=len(I);refinedFaces+=len(J);P=av(a,x,pp['attributes']['POSITION']);W=av(b,y,qq['attributes']['POSITION']);sourceBounds.extend([P.min(0),P.max(0)]);refinedBounds.extend([W.min(0),W.max(0)]);n0=len(P);assert len(W)>=len(P)
    for k in pp['attributes']:
     old=av(a,x,pp['attributes'][k]).astype('f4');new=av(b,y,qq['attributes'][k]).astype('f4');assert np.array_equal(old,new[:n0]),(model,k);attrsVerified+=1
    if pp==qq:unchangedPrims+=1;continue
    # Whole primitive source has exact same oriented geometric normal area sum.
    T=P[I].astype('f8');U=W[J].astype('f8');c=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);d=np.cross(U[:,1]-U[:,0],U[:,2]-U[:,0]);assert np.max(abs(c.sum(0)-d.sum(0)))<=max(.00002,np.linalg.norm(c,axis=1).sum()*2e-6)
    # Compare source and new UV oriented-area sums; chart subdivision exactly
    # partitions the original affine texture triangles without changing old rows.
    for k in pp['attributes']:
     if k.startswith('TEXCOORD_'):
      old=av(a,x,pp['attributes'][k])[I].astype('f8');new=av(b,y,qq['attributes'][k])[J].astype('f8');u0=(old[:,1]-old[:,0]);v0=(old[:,2]-old[:,0]);u1=(new[:,1]-new[:,0]);v1=(new[:,2]-new[:,0]);e0=np.sum(u0[:,0]*v0[:,1]-u0[:,1]*v0[:,0]);e1=np.sum(u1[:,0]*v1[:,1]-u1[:,1]*v1[:,0]);assert abs(e0-e1)<=max(.00001,np.sum(abs(u0[:,0]*v0[:,1]-u0[:,1]*v0[:,0]))*2e-6)
  B0=np.array(sourceBounds);B1=np.array(refinedBounds);assert np.array_equal(B0.min(0),B1.min(0))and np.array_equal(B0.max(0),B1.max(0));assert sourceFaces==r['modelTriangleCountBefore']and refinedFaces==r['modelTriangleCountAfter'];assert all(u['bboxError']<=1e-6 for u in r['primitiveValidation']);results.append({'model':model,'url':m['url'],'sourceSha256':r['sourceSha256'],'refinedSha256':r['refinedSha256'],'sourceFaces':sourceFaces,'refinedFaces':refinedFaces,'addedVertices':r['newVertexCount'],'checkedOriginalVertexAttributes':attrsVerified,'untouchedPrimitives':unchangedPrims,'unchangedMaterialTextureImageNodeGraph':True,'oldBufferByteIdentical':True,'globalBoundsUnchanged':True,'worldPlanarAreaTolerancePassed':True,'sourceTextureChartAreaTolerancePassed':True,'targetEdge':r['selection']['targetEdge'],'peakProcessMiB':r['peakProcessMiB'],'splitIterations':r['iterations']})
 assert len(results)==len(targets);out={'source':'v4-raw-preflight; isolated only','models':results,'newTrianglesAdded':sum(z['refinedFaces']-z['sourceFaces']for z in results),'newVerticesAdded':sum(z['addedVertices']for z in results),'maxPeakProcessMiB':max(z['peakProcessMiB']for z in results)};q.out.write_text(json.dumps(out,indent=1));print({k:v for k,v in out.items()if k!='models'})
if __name__=='__main__':main()
