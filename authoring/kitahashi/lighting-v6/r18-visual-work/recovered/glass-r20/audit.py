import numpy as np,json,gzip,hashlib,struct,collections,math
from pathlib import Path
root=Path('r19-visual');P=json.load(open(root/'imports/placements.json'));out=[]
sha=lambda x:hashlib.sha256(x).hexdigest()
def trs(n):
 t=np.array(n.get('translation',[0,0,0]));q=np.array(n.get('rotation',[0,0,0,1]));q=q/np.linalg.norm(q);x,y,z,w=q
 R=np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
 m=np.eye(4);m[:3,:3]=R@np.diag(np.broadcast_to(n.get('scale',[1,1,1]),(3,)));m[:3,3]=t;return m
def matrix(n):
 return np.array(n['matrix']).reshape(4,4).T if 'matrix'in n else trs(n)
def acc(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);p=np.ndarray((a['count'],k),dtype=dt,buffer=b,offset=o,strides=(v.get('byteStride',dt.itemsize*k),dt.itemsize)).copy()
 if a.get('normalized'):p=np.maximum(-1,p.astype(float)/np.iinfo(dt).max)
 return p
def comp(t,scale):
 q=np.round(t.reshape(-1,3)/1e-5).astype(np.int64)
 uq,first,inv=np.unique(q,axis=0,return_inverse=True,return_index=True);v=t.reshape(-1,3)[first];tri=inv.reshape(-1,3)
 edges=collections.defaultdict(list)
 for i,f in enumerate(tri):
  for a,b in [(f[0],f[1]),(f[1],f[2]),(f[2],f[0])]:edges[tuple(sorted([a,b]))].append(i)
 adj=collections.defaultdict(set)
 for ix in edges.values():
  for i in ix:adj[i].update(ix)
 seen=set();result=[]
 for i in range(len(tri)):
  if i in seen:continue
  stack=[i];c=[];seen.add(i)
  while stack:
   j=stack.pop();c.append(j)
   for k in adj[j]-seen:seen.add(k);stack.append(k)
  faces=tri[c];ii=np.unique(faces);pos=v[ii];cnt=collections.Counter(tuple(sorted((a,b)))for f in faces for a,b in [(f[0],f[1]),(f[1],f[2]),(f[2],f[0])]);p=pos-pos.mean(0);_,ss,V=np.linalg.svd(p,full_matrices=False);r=np.ptp(p@V.T,axis=0);vol=abs(float(np.sum(np.einsum('ij,ij->i',v[faces[:,0]],np.cross(v[faces[:,1]],v[faces[:,2]])))/6));closed=all(k==2 for k in cnt.values());deg=int(sum(len(set(f))<3 for f in faces))
  result.append({'triangles':len(faces),'vertices':len(ii),'closed':closed,'boundaryEdges':sum(k==1 for k in cnt.values()),'nonmanifoldEdges':sum(k>2 for k in cnt.values()),'extentPCA':r.tolist(),'volume':vol,'degenerate':deg,'firstTriangle':int(min(c)),'consecutive':max(c)-min(c)+1==len(c),'center':pos.mean(0).tolist(),'maxWorldThicknessM':float(min(r)*scale[1]),'minWorldThicknessM':float(min(r)*scale[0])})
 return result
for m in P['models']:
 b=gzip.decompress((root/'imports'/m['url'].split('?')[0]).read_bytes());assert sha(b)==m['sourceSha256'];n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n]);bb=b[28+n:]
 materials=d.get('materials',[])
 if not any(x.get('alphaMode')=='BLEND' for x in materials):continue
 inst=[o for o in P['instances']if o['model']==m['id']];scales=[]
 for o in inst:
  if 'matrix'in o:S=np.linalg.svd(np.array(o['matrix']).reshape(4,4).T[:3,:3],compute_uv=False)
  else:S=np.broadcast_to(o.get('scale',1),(3,))
  scales.extend(abs(S).tolist())
 if not scales:scales=[1,1]
 def walk(i,par):
  node=d['nodes'][i];mt=par@matrix(node)
  if 'mesh'in node:
   mid=node['mesh']
   for pi,p in enumerate(d['meshes'][mid]['primitives']):
    mat=materials[p.get('material',-1)]if p.get('material',-1)>=0 else {};factor=mat.get('pbrMetallicRoughness',{});name=mat.get('name','')
    if mat.get('alphaMode')!='BLEND' or p.get('mode',4)!=4:continue
    # Untextured dielectric low-roughness only; curtains/opal/other blend remain inventoried separately.
    pos=acc(d,bb,p['attributes']['POSITION'])@mt[:3,:3].T+mt[:3,3];ix=acc(d,bb,p['indices']).ravel()if 'indices'in p else np.arange(len(pos));tri=pos[ix].reshape(-1,3,3)
    candidate=factor.get('metallicFactor',1)==0 and not any(k in factor for k in ['baseColorTexture','metallicRoughnessTexture']) and not mat.get('normalTexture') and factor.get('roughnessFactor',1)<.30 and ('glass' in name.lower() or 'recess glass' in name.lower())
    r={'model':m['id'],'sourceSha256':m['sourceSha256'],'node':i,'mesh':mid,'primitive':pi,'material':name,'materialIndex':p.get('material'),'triangles':len(tri),'alpha':factor.get('baseColorFactor',[1,1,1,1])[3],'roughness':factor.get('roughnessFactor',1),'doubleSided':mat.get('doubleSided',False),'untexturedClearCandidate':candidate}
    if candidate and len(tri)<100000:
     c=comp(tri,[min(scales),max(scales)]);r['components']=c
     r['allClosedThinBoxes']=bool(c)and all(q['closed']and q['triangles']==12 and q['vertices']==8 and q['degenerate']==0 and .00025<=q['minWorldThicknessM']<=q['maxWorldThicknessM']<=.023 and q['volume']>0 for q in c)
     r['allSinglePlanes']=bool(c)and all(not q['closed']and q['triangles']==2 and q['vertices']==4 and q['boundaryEdges']==4 and q['nonmanifoldEdges']==0 and q['degenerate']==0 and min(q['extentPCA'])<2e-5 for q in c)
    out.append(r)
  for ch in node.get('children',[]):walk(ch,mt)
 for i in d['scenes'][d.get('scene',0)]['nodes']:walk(i,np.eye(4))
Path('glass-r20/topology.json').write_text(json.dumps({'source':'exact R19 candidate','rows':out},indent=2));print('blend rows',len(out),'clear topology candidates',sum(x['untexturedClearCandidate']for x in out))
for x in out:
 if x['untexturedClearCandidate']:
  print(x['model'],x['material'],x['primitive'],'ds',x['doubleSided'],'components',len(x.get('components',[])),'closed',x.get('allClosedThinBoxes'),'single',x.get('allSinglePlanes'),'alpha',x['alpha'],'rough',x['roughness'])
