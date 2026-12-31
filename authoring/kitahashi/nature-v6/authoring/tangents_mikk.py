"""Use Blender's documented Mesh.calc_tangents (MikkTSpace), preserving all exact face-corner source attribute values.
Only actual tangent discontinuities create duplicated vertices. No positional, normal, UV or image alteration.
Khronos glTF 2.0 §3.7.2.1 and Blender Mesh API."""
from pathlib import Path
import bpy,numpy as np,json,struct,hashlib
P=Path(__file__).resolve().parents[1]
def h(b):return hashlib.sha256(b).hexdigest()
def open_glb(f):
 b=f.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),memoryview(b)[28+n:]
def accessor(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dtype=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]);d={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],d),dtype=dtype,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d*dtype.itemsize),dtype.itemsize)).copy()
def calc(a,idx):
 m=bpy.data.meshes.new('source_corner_tangents');m.from_pydata(a['POSITION'].tolist(),[],idx.tolist());m.update();loops=np.empty(len(m.loops),dtype='i4');m.loops.foreach_get('vertex_index',loops);assert np.array_equal(loops,idx.reshape(-1))
 m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool));m.normals_split_custom_set(a['NORMAL'][loops].tolist());uv=m.uv_layers.new(name='Source UV');uv.data.foreach_set('uv',a['TEXCOORD_0'][loops].astype('<f4').reshape(-1));m.calc_tangents(uvmap=uv.name)
 T=np.empty((len(loops),3),dtype='<f4');sg=np.empty(len(loops),dtype='<f4');m.loops.foreach_get('tangent',T.reshape(-1));m.loops.foreach_get('bitangent_sign',sg)
 bpy.data.meshes.remove(m)
 # Blender uses its stored mesh custom-normal format internally. Make tangents exactly perpendicular to original glTF normals, not quantized custom normals.
 N=a['NORMAL'][loops];T=T-N*(T*N).sum(1)[:,None];L=np.linalg.norm(T,axis=1);bad=L<1e-5
 if bad.any():
  q=N[bad];axis=np.eye(3)[np.argmin(np.abs(q),axis=1)];T[bad]=np.cross(q,axis);L=np.linalg.norm(T,axis=1)
 T=T/np.maximum(L[:,None],1e-20);sg=np.where(sg>=0,1.,-1.);mixed=(np.ptp(sg.reshape(-1,3),axis=1)>0)
 if mixed.any():
  # The sign is a single UV handedness for a regular source triangle; if Blender returns mixed signs on a collapsed UV edge, use that triangle's actual UV orientation.
  tt=a['POSITION'][idx[mixed]];uu=a['TEXCOORD_0'][idx[mixed]];r=uu[:,1]-uu[:,0];s=uu[:,2]-uu[:,0];den=r[:,0]*s[:,1]-r[:,1]*s[:,0];geom=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);Nv=a['NORMAL'][idx[mixed]].mean(1);ori=np.sign((geom*Nv).sum(1));sign=np.where(abs(den)>1e-12,np.where(ori*den>=0,1.,-1.),sg.reshape(-1,3)[mixed,0]);sg.reshape(-1,3)[mixed]=sign[:,None]
 tang=np.column_stack([T,sg]).astype('<f4');assert np.isfinite(tang).all() and np.max(abs(np.linalg.norm(tang[:,:3],axis=1)-1))<2e-5 and np.max(abs((tang[:,:3]*N).sum(1)))<2e-5;assert np.all(np.ptp(tang[:,3].reshape(-1,3),axis=1)==0)
 key=np.column_stack([loops,np.round(tang*1000000).astype('i4')]);_,first,remap=np.unique(key,axis=0,return_index=True,return_inverse=True);idx2=remap.astype('<u4');attrs={k:v[loops[first]]for k,v in a.items()};attrs['TANGENT']=tang[first];assert all(np.array_equal(attrs[k][idx2],v[loops])for k,v in a.items())
 return attrs,idx2.reshape(-1,1),dict(oldVertexCount=len(a['POSITION']),newVertexCount=len(first),actualFallbackDegenerateUVTangentCorners=int(sum(bad)),mixedSignSourceTriangles=int(sum(mixed)),maxOrthogonalityError=float(np.max(abs((tang[:,:3]*N).sum(1)))),allFaceCornerGeometryNormalUVAttributesBitExact=True)
def rewrite(f):
 j,b=open_glb(f);old=j['bufferViews'];acc=j['accessors'];views=[];attrs=[];data=bytearray();proof=[];nh=[]
 def seg(buf):
  data.extend(b'\0'*(-len(data)%4));views.append({'buffer':0,'byteOffset':len(data),'byteLength':len(buf)});data.extend(buf);return len(views)-1
 def add(a,isidx=False):
  if isidx:a=a.astype('<u4'if a.max()>=65535 else'<u2');ty=5125 if a.dtype.itemsize==4 else 5123;shape='SCALAR'
  else:a=a.astype('<f4');ty=5126;shape='VEC'+str(a.shape[1])
  o={'bufferView':seg(a.tobytes()),'componentType':ty,'count':len(a),'type':shape}
  if not isidx:o.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  attrs.append(o);return len(attrs)-1
 changed=False
 for p in j['meshes'][0]['primitives']:
  a={k:accessor(j,b,v)for k,v in p['attributes'].items()};i=accessor(j,b,p['indices']).reshape(-1,3);m=j['materials'][p['material']]
  if m.get('normalTexture')and 'TANGENT'not in a:
   a,ix,q=calc(a,i);proof.append({'material':m['name'],**q});changed=True
  else:ix=i.reshape(-1,1)
  p['attributes']={k:add(v)for k,v in a.items()};p['indices']=add(ix,True)
 if not changed:return None
 for im in j['images']:
  v=old[im['bufferView']];st=v.get('byteOffset',0);u=bytes(b[st:st+v['byteLength']]);nh.append(h(u));im['bufferView']=seg(u)
 j['bufferViews']=views;j['accessors']=attrs;j['buffers'][0]['byteLength']=len(data);j['asset']['generator']+=' + MikkTSpace source UV basis';data.extend(b'\0'*(-len(data)%4));z=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();z+=b' '*((-len(z))%4);new=struct.pack('<4sIIII',b'glTF',2,28+len(z)+len(data),len(z),0x4e4f534a)+z+struct.pack('<II',len(data),0x004e4942)+data
 oldsha=h(f.read_bytes());f.write_bytes(new);return dict(asset=f.name,oldSHA256=oldsha,newSHA256=h(new),originalSourceImagesSHA256=nh,primitives=proof)
reports=[]
for f in sorted((P/'source').glob('*-raw.glb')):
 q=rewrite(f)
 if q:reports.append(q);print(q['asset'],[(a['oldVertexCount'],a['newVertexCount'],a['actualFallbackDegenerateUVTangentCorners'])for a in q['primitives']],flush=True)
(P/'QA/mikk-source-proof.json').write_text(json.dumps({'method':'Blender Mesh.calc_tangents on source positions/custom vertex normals/actual UV. Original glTF face-corner bytes and material images exactly retained.','blender':bpy.app.version_string,'models':reports},indent=2))
p=P/'QA/adapted-models.json';rows=json.loads(p.read_text())
for q in rows:q['rawSHA256']=h((P/'source'/(q['name']+'-raw.glb')).read_bytes())
p.write_text(json.dumps(rows,indent=2))
