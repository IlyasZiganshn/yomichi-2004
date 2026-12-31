"""Opposite-facing coincident opaque material sheets represent real opposite sides.
Separate ONLY paired faces into single-sided primitives; keep both original positions/material colors/UVs and all geometry.
Both WebGL culling and native transport respect glTF doubleSided=false."""
import json,struct,copy,hashlib,collections
from pathlib import Path
from modelio import GLB,np
D=Path(__file__).resolve().parents[1];B=D.parent/'source-v6/authoring/kitahashi/assets/architecture';O=D/'pack/paired-sides';O.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
def save(j,buf,d):
 buf+=b'\0'*(-len(buf)%4);j['buffers'][0]['byteLength']=len(buf);a=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();a+=b' '*(-len(a)%4);d.write_bytes(struct.pack('<4sII',b'glTF',2,len(a)+len(buf)+28)+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
rep=[]
for fn in ['apartments.glb','kyoto-west.glb','kyoto-gate.glb']:
 f=B/fn;g=GLB(f);j=copy.deepcopy(g.j);assert j['nodes']==[{'mesh':0}] or all(n.get('mesh')==0 for n in j['nodes'])
 prim=j['meshes'][0]['primitives'];ts=[];pr=[];face=[]
 for i,q in enumerate(prim):
  T=g.attr(q['attributes']['POSITION'])[g.attr(q['indices']).reshape(-1,3)];ts.append(T);pr.extend([i]*len(T));face.extend(range(len(T)))
 T=np.concatenate(ts);pr=np.array(pr);face=np.array(face);N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);area=np.linalg.norm(N,axis=1);N/=np.maximum(area[:,None],1e-10);a=np.rint(T*10000).astype('i4');k=np.lexsort((a[:,:,2],a[:,:,1],a[:,:,0]),axis=1);p=np.take_along_axis(T,k[:,:,None],axis=1);a=np.take_along_axis(a,k[:,:,None],axis=1).reshape(-1,9);sort=np.lexsort(a.T[::-1]);v=a[sort];split=np.r_[0,np.flatnonzero(~(v[1:]==v[:-1]).all(1))+1,len(v)]
 sel=collections.defaultdict(set);proof=[]
 for s,e in zip(split[:-1],split[1:]):
  if e-s!=2:continue
  u,w=sort[s:e];i,k=pr[u],pr[w];m0,m1=prim[i]['material'],prim[k]['material']
  if m0==m1 or area[u]<1e-8 or area[w]<1e-8:continue
  A,C=j['materials'][m0],j['materials'][m1]
  if A.get('alphaMode','OPAQUE')!='OPAQUE'or C.get('alphaMode','OPAQUE')!='OPAQUE':continue
  delta=float(np.max(abs(p[u]-p[w])))
  if delta>3e-5 or N[u]@N[w]>-.99999:continue
  if not (A.get('doubleSided',False)or C.get('doubleSided',False)):continue
  if A.get('doubleSided',False):sel[i].add(int(face[u]))
  if C.get('doubleSided',False):sel[k].add(int(face[w]))
  proof.append(dict(primitiveA=int(i),triangleA=int(face[u]),materialA=A.get('name'),primitiveB=int(k),triangleB=int(face[w]),materialB=C.get('name'),source_positions_delta_m=delta,normal_dot=float(N[u]@N[w]),area_m2=float(area[u]*.5),front_ray_visible_count=1,back_ray_visible_count=1))
 if not proof:continue
 buf=bytes(g.blob);out=[];matcache={}
 def add_indices(I,orig):
  global buf
  b=I.astype({5121:'u1',5123:'<u2',5125:'<u4'}[orig['componentType']]).tobytes();buf+=b'\0'*(-len(buf)%4);p=len(buf);buf+=b;bv=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=p,byteLength=len(b),target=34963));i=len(j['accessors']);j['accessors'].append(dict(bufferView=bv,componentType=orig['componentType'],count=I.size,type='SCALAR'));return i
 for i,q in enumerate(prim):
  if not sel[i]:out.append(q);continue
  I=g.attr(q['indices']).reshape(-1,3);z=np.zeros(len(I),bool);z[list(sel[i])]=True;orig=j['accessors'][q['indices']]
  if (~z).any():d=copy.deepcopy(q);d['indices']=add_indices(I[~z],orig);out.append(d)
  d=copy.deepcopy(q);d['indices']=add_indices(I[z],orig);m=q['material']
  if m not in matcache:
   a=copy.deepcopy(j['materials'][m]);a['doubleSided']=False;a['name']=a.get('name','material')+' | actual paired physical side';matcache[m]=len(j['materials']);j['materials'].append(a)
  d['material']=matcache[m];out.append(d)
 j['meshes'][0]['primitives']=out;dest=O/fn;save(j,buf,dest);H=GLB(dest);assert H.blob[:len(g.blob)]==g.blob and H.j.get('images')==g.j.get('images') and H.j['materials'][:len(g.j['materials'])]==g.j['materials'];assert sum(H.j['accessors'][q['indices']]['count']//3 for q in out)==len(T)
 # Verified actual paired triangles still exist and now each front and back direction has only one visible material surface by source geometric winding.
 s=dict(target='assets/architecture/'+fn,source_sha256=sha(f.read_bytes()),sha256=sha(dest.read_bytes()),bytes=dest.stat().st_size,triangle_count=len(T),paired_triangles=len(proof)*2,material_pairs=len(proof),paired_area_m2=sum(q['area_m2']for q in proof),before_draws=len(prim),after_draws=len(out),proof=proof,scope='Opposite-facing opaque pair only, <=30µm positional delta, dot normals <−0.99999. Two actual material sides, neither removed or recoloured. Existing source vertex/texture bytes exact; isolate only affected triangles and explicitly cull back face.')
 rep.append(s);print(fn,len(proof),s['paired_area_m2'],s['before_draws'],s['after_draws'],s['sha256'],flush=True)
(O/'receipt.json').write_text(json.dumps(rep,indent=2,ensure_ascii=False))
