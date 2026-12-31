"""Exact source-to-native/cooked local visibility invariants, no runtime shader substitution."""
from pathlib import Path
import json,hashlib,io,copy
import numpy as np
from PIL import Image
from bake_canopy import read
P=Path(__file__).resolve().parents[1];sha=lambda x:hashlib.sha256(x).hexdigest();src=json.loads((P/'QA/canopy-transport.json').read_text());out=[]
for row in src:
 p=P/'source'/row['file'];q=P/'pack/nature'/row['file'].replace('-raw','');a,ab=read(p);b,bb=read(q)
 assert sha(p.read_bytes())==row['inputSHA'] and sha(q.read_bytes())==row['outputSHA']
 assert bb[:len(ab)]==ab and b['images'][:len(a['images'])]==a['images'] and b['textures'][:len(a['textures'])]==a['textures'] and b['accessors'][:len(a['accessors'])]==a['accessors'] and b['bufferViews'][:len(a['bufferViews'])]==a['bufferViews']
 assert a['nodes']==b['nodes'] and a['scenes']==b['scenes']
 for mi,(x,y) in enumerate(zip(a['materials'],b['materials'])):
  xx, yy=copy.deepcopy(x),copy.deepcopy(y);xx.pop('occlusionTexture',None);ao=yy.pop('occlusionTexture');assert xx==yy and ao['texCoord']==1 and ao['strength']==1
 for x,y in zip(a['meshes'],b['meshes']):
  assert len(x['primitives'])==len(y['primitives'])
  for i,j in zip(x['primitives'],y['primitives']):
   k=copy.deepcopy(j);u=k['attributes'].pop('TEXCOORD_1');assert k==i;v=b['accessors'][u];assert v['componentType']==5123 and v['normalized'] and v['type']=='VEC2' and v['count']==a['accessors'][i['attributes']['POSITION']]['count']
 def original_images(doc,buf):
  out=[]
  for image in doc['images']:
   v=doc['bufferViews'][image['bufferView']];p=v.get('byteOffset',0);out.append(sha(buf[p:p+v['byteLength']]))
  return out
 A=original_images(a,ab);B=original_images(b,bb);assert B[:-1]==A
 out.append(dict(asset=q.name,authoredSHA256=row['inputSHA'],runtimeSHA256=row['outputSHA'],triangles=row['triangles'],preservedSourceImageSHA256=A,localVisibilityLUTSHA256=B[-1],sameOriginalGeometryIndicesUV0NormalTangentBytes=True,sameOriginalPhysicalPBRExceptLocalIndirectAO=True,aoUsesNormalizedU16UV1=True,visibilitySamples=row['samples'],uniqueSamples=row['uniquePositionsNormals']))
(P/'QA/optical-equivalence.json').write_text(json.dumps({'allSourceOpticsAndGeometryPreservedExceptAdditionalUV1IndirectLUT':True,'models':out},indent=2));print('PASS',len(out))
