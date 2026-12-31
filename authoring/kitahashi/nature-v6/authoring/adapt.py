"""Complete original source assemblies. Keep actual source triangles/indices, source UVs/normals and photoreal material maps. Root pivot only; full photographed soil geometry inside the potted asset, never a generic replacement crown."""
from pathlib import Path
import sys,json,struct,hashlib,copy,io
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
P=Path(__file__).resolve().parents[1];D=P/'upstream';ROOT=P.parent
# Reuse released source's ordinary metric glTF writer and reader; all geometry remains glTF core.
from glbutil import GLB,av,readglb
def matrix(n):
 if 'matrix'in n:return np.asarray(n['matrix'],dtype=float).reshape(4,4).T
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m
def sha(b):return hashlib.sha256(b).hexdigest()
def load(f):
 if f.suffix=='.glb':
  j,b=readglb(f);get=lambda im:bytes(b[j['bufferViews'][im['bufferView']].get('byteOffset',0):][:j['bufferViews'][im['bufferView']]['byteLength']])
 else:
  j=json.loads(f.read_text());assert len(j['buffers'])==1;b=memoryview((f.parent/j['buffers'][0]['uri']).read_bytes());get=lambda im:(f.parent/im['uri']).read_bytes()
 return dict(path=f,j=j,b=b,get=get)
def extract(s,fil=lambda name,m:True,local=False):
 j,b=s['j'],s['b'];res=[]
 def step(i,M):
  n=j['nodes'][i];W=M@(np.eye(4)if local else matrix(n));name=n.get('name','')
  if 'mesh'in n:
   for p in j['meshes'][n['mesh']]['primitives']:
    m=j['materials'][p['material']]
    if not fil(name,m):continue
    a={k:av(j,b,v)for k,v in p['attributes'].items()if k in ['POSITION','NORMAL','TEXCOORD_0','COLOR_0','TANGENT']};a['POSITION']=a['POSITION']@W[:3,:3].T+W[:3,3]
    if 'NORMAL'in a:
     V=a['NORMAL']@np.linalg.inv(W[:3,:3]);a['NORMAL']=V/np.maximum(np.linalg.norm(V,axis=1,keepdims=True),1e-10)
    if 'TANGENT'in a:
     V=a['TANGENT'][:,:3]@W[:3,:3].T;V=V/np.maximum(np.linalg.norm(V,axis=1,keepdims=True),1e-10);a['TANGENT']=np.column_stack([V,a['TANGENT'][:,3]])
    res.append((a,av(j,b,p['indices']).reshape(-1),m,s,name))
  for k in n.get('children',[]):step(k,W)
 for i in j['scenes'][j.get('scene',0)]['nodes']:step(i,np.eye(4))
 return res
def model(name,items,origin=None,height=None,alpha=None,source_mats=None,special=False):
 out=P/'source'/(name+'-raw.glb');g=GLB();vertices=np.concatenate([a['POSITION']for a,*_ in items]);lo=vertices.min(0);hi=vertices.max(0);h=hi[1]-lo[1];foot=vertices[vertices[:,1]<lo[1]+max(.009,h*.024)];pivot=np.array(origin)if origin is not None else np.array([np.median(foot[:,0]),lo[1],np.median(foot[:,2])]);sc=height/h if height else 1.;tex={};matIndex={};pr=[];images=[];nfaces=0;leaves=0;facts=[]
 for a,idx,m,s,node in items:
  S=s;old=m
  if source_mats is not None:m,S=source_mats(m,s)
  m=copy.deepcopy(m);leaf=m.get('alphaMode')=='MASK';key=(m['name'],str(S['path']));a=a.copy();a['POSITION']=(a['POSITION']-pivot)*sc
  if 'TEXCOORD_0' not in a:a['TEXCOORD_0']=np.zeros((len(a['POSITION']),2),'f4')
  if key not in matIndex:
   m.pop('extensions',None);m['name']=name+('_Leaf_'if leaf else('_Bark_'if not special else '_Ceramic_'))+m['name'];m['alphaMode']='MASK'if leaf else'OPAQUE'
   if leaf:m['doubleSided']=True
   j=S['j']
   def bind(q):
    for k,t in list(q.items()):
     if not isinstance(t,dict):continue
     if k.endswith('Texture')and 'index'in t:
      im=j['images'][j['textures'][t['index']]['source']];u=S['get'](im);mask=alpha if leaf and k=='baseColorTexture' else None;mk=(sha(u),str(mask))
      if mk not in tex:
       fact={'originalImageSHA256':sha(u)};mime=im.get('mimeType','image/jpeg'if u[:2]==b'\xff\xd8'else'image/png')
       if mask:
        orig=Image.open(io.BytesIO(u)).convert('RGB');aa=Image.open(mask).convert('L');assert aa.size==orig.size;orig.putalpha(aa);tmp=io.BytesIO();orig.save(tmp,format='PNG',optimize=True);u=tmp.getvalue();mime='image/png';fact['verifiedOfficialAlphaSHA256']=sha(mask.read_bytes());fact['opaqueCoverageAtCutoff']=float((np.asarray(aa)>=m.get('alphaCutoff',.5)*255).mean())
       tex[mk]=g.tex(u,mime,im.get('name',k));fact['adaptedImageSHA256']=sha(u);images.append(fact)
      t['index']=tex[mk]
     else:bind(t)
   bind(m);matIndex[key]=len(g.d['materials']);g.d['materials'].append(m)
  pr.append({'attributes':{k:g.acc(v)for k,v in a.items()},'indices':g.acc(idx,True),'material':matIndex[key]});nfaces+=len(idx)//3;leaves+=(len(idx)//3 if leaf else 0);facts.append(dict(node=node,sourceMaterial=old['name'],triangles=len(idx)//3))
 g.write(out,pr);rec=dict(name=name,rawSHA256=sha(out.read_bytes()),sourcePivotM=pivot.tolist(),metricScale=float(sc),boundsM=[((lo-pivot)*sc).tolist(),((hi-pivot)*sc).tolist()],triangles=nfaces,leafTriangles=leaves,sourcePrimitives=facts,images=images);print(name,nfaces,leaves,rec['boundsM'],flush=True);return rec
def pine():
 s=load(D/'blackpine.glb');parts=extract(s);W=np.concatenate([a['POSITION']for a,ids,m,*_ in parts if m.get('alphaMode')!='MASK']);lo=W.min(0);h=W.max(0)[1]-lo[1];foot=W[W[:,1]<lo[1]+h*.012];pivot=[np.median(foot[:,0]),lo[1],np.median(foot[:,2])]
 from dedup_pine import cleanup
 parts,proof=cleanup(parts,pivot);(P/'QA/pine-exact-stacked-faces.json').write_text(json.dumps(proof,indent=2));q=model('kuro-matsu-authentic',parts,pivot);assert q['triangles']==proof['retainedTriangles'] and q['leafTriangles']==19008;return q
def beech():
 q=model('open-green-beech',extract(load(D/'beech.glb')),height=5.15);assert q['triangles']==6017;return q
def poly(n,node,name,height=None):
 s=load(D/n/(n+'_1k.gltf'));items=extract(s,lambda a,b:a==node,local=True);assert len(items)==1;alpha=next((D/n/'textures').glob('*alpha*'));return model(name,items,height=height,alpha=alpha)
def potted():
 folder=D/'potted_plant_02';s=load(folder/'potted_plant_02_1k.gltf');alpha=next((folder/'textures').glob('*alpha*'));q=model('terracotta-pothos',extract(s),alpha=alpha,special=True);assert q['triangles']==69806;return q
if __name__=='__main__':
 r=[pine(),beech()]
 for node,name in [('fern_02_a','fern-little'),('fern_02_b','fern-spreading'),('fern_02_c','fern-raised'),('fern_02_d','fern-compact')]:r.append(poly('fern_02',node,name))
 for node,name,h in [('shrub_02_b','understory-lanceolate',.60),('shrub_02_d','understory-upright',.64)]:r.append(poly('shrub_02',node,name,h))
 r.append(potted())
 (P/'QA/adapted-models.json').write_text(json.dumps(r,indent=2))
