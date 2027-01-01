"""Remove proven fully hidden imported architecture undersides where an actual closed native structural box covers entire face.
Single placed model only; exact original source bytes preserved except appended index accessors."""
import json,struct,gzip,copy,hashlib,collections,math
from pathlib import Path
from modelio import GLB,np,Rotation
D=Path(__file__).resolve().parents[1];B=D.parent/'source-v6/authoring/kitahashi';QA=D.parent/'qa-v6/v5-audit';A=D.parent/'v5-raw-recovered';O=D/'pack/contact-imports';O.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')])
def unzip(p):return gzip.decompress(Path(p).read_bytes())
p=np.frombuffer(unzip(A/'scene.bin.gz'),dt).reshape(-1,3)['p'].copy();l=np.frombuffer(unzip(A/'scene.bin.gz'),dt).reshape(-1,3)['flag'][:,0];ids=np.frombuffer(unzip(B/'manifests/ids.u16.gz'),'<u2');names=json.loads((B/'manifests/names.json').read_text())
r=json.loads((D/'pack/native-repair-r2.json').read_text())
for q in r['changes']:
 if q['after']is not None:p[q['face']]=q['after']
rows=[q for q in json.loads((QA/'overlap-detailed.json').read_text())if q['priority']=='P0_VALIDATE_VISUAL'and q['sourceA']['kind']=='legacy'and q['sourceB']['kind']=='imported' and q['sourceB']['model'].startswith(('aki-','arch-'))and q['opposedWinding']]
P=json.loads((B/'manifests/architecture-placements.json').read_text());files={q['id']:q['url']for q in P['models']};bys=collections.defaultdict(list)
for q in rows:bys[q['sourceB']['model']].append(q)
def boxes(n):
 idx=np.flatnonzero((ids==n)&(l!=-1));out=[]
 if len(idx)%12:return out
 for ix in idx.reshape(-1,12):
  t=p[ix];lo=t.min((0,1));hi=t.max((0,1));cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);u=np.linalg.norm(cr,axis=1);N=cr/np.maximum(u[:,None],1e-10);ok=True
  if (hi-lo<.002).any() or not ((abs(t-lo)<1e-5)|(abs(t-hi)<1e-5)).all():continue
  for ax in range(3):
   for s in (-1,1):
    x=lo[ax]if s<0 else hi[ax];sel=(abs(t[:,:,ax]-x)<1e-5).all(1)&(N[:,ax]*s>.999)
    if sel.sum()!=2 or abs(u[sel].sum()*.5-np.prod(np.delete(hi-lo,ax)))>1e-6:ok=False
  if ok:out.append((lo,hi))
 return out
def mat(n):
 if 'matrix'in n:return np.asarray(n['matrix']).reshape(4,4).T
 M=np.eye(4);M[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));M[:3,3]=n.get('translation',[0,0,0]);return M
def save(j,buf,d):
 buf+=b'\0'*(-len(buf)%4);j['buffers'][0]['byteLength']=len(buf);a=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();a+=b' '*(-len(a)%4)
 d.write_bytes(struct.pack('<4sII',b'glTF',2,len(a)+len(buf)+28)+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
out=[]
for mid,rr in bys.items():
 ins=[v for v in P['instances']if v['model']==mid]
 if len(ins)!=1:continue
 inst=ins[0];f=B/'assets'/files[mid];g=GLB(f);j=copy.deepcopy(g.j);buf=bytes(g.blob);sc=inst.get('scale',1);sc=[sc]*3 if np.isscalar(sc)else sc;ang=inst.get('yaw',0)*.5;X=mat({'translation':inst['position'],'rotation':[0,math.sin(ang),0,math.cos(ang)],'scale':sc})
 # Model may instantiate shared primitive multiple times; only one scene-instance, and each actual mesh primitive must have one node placement.
 placements=[]
 def walk(i,M):
  n=j['nodes'][i];M=M@mat(n)
  if 'mesh'in n:placements.append((n['mesh'],M))
  for ch in n.get('children',[]):walk(ch,M)
 for i in j['scenes'][j.get('scene',0)]['nodes']:walk(i,X)
 mc=collections.Counter(i for i,M in placements);report=[]
 for mi,M in placements:
  if mc[mi]!=1:continue
  for k,q in enumerate(j['meshes'][mi]['primitives']):
   if q.get('mode',4)!=4 or 'indices'not in q:continue
   m=j['materials'][q['material']];label=m.get('name');A0=g.attr(q['attributes']['POSITION']);I=g.attr(q['indices']).reshape(-1,3);T=(A0@M[:3,:3].T+M[:3,3])[I];x=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A1=np.linalg.norm(x,axis=1);N=x/np.maximum(A1[:,None],1e-12);keep=np.ones(len(I),bool);proof=[]
   for row in rr:
    if label!=row['materialB']['label']:continue
    owner=row['ownerA']-1
    if any(w in names[owner].lower()for w in ('pump','bicycle','lever','train','signal')):continue
    prev=int(keep.sum())
    for lo,hi in boxes(owner):
     for ax in range(3):
      oth=[i for i in range(3)if i!=ax]
      for s in [-1,1]:
       z=lo[ax]if s<0 else hi[ax];mask=(abs(T[:,:,ax]-z)<.00008).all(1)&(N[:,ax]*s<-.9999)&(T[:,:,oth].min(1)>=lo[oth]-.000002).all(1)&(T[:,:,oth].max(1)<=hi[oth]+.000002).all(1)&(A1>1e-10)
       sel=keep&mask
       if sel.any():keep[sel]=False;proof.append(dict(native_owner=owner,semantic=names[owner],native_box=[lo.tolist(),hi.tolist()],axis=ax,plane=float(z),native_outward_sign=s,source_faces=np.flatnonzero(sel).tolist(),hidden_area_m2=float(A1[sel].sum()*.5),proof='entire original triangle opposite orientation exactly inside real opaque closed native support, no exposed area removed'))
   if keep.all():continue
   orig=j['accessors'][q['indices']];ni=I[keep].astype({5121:'u1',5123:'<u2',5125:'<u4'}[orig['componentType']]);assert len(ni)>0
   buf+=b'\0'*(-len(buf)%4);off=len(buf);data=ni.tobytes();buf+=data;bv=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data),'target':34963});q['indices']=len(j['accessors']);j['accessors'].append({'bufferView':bv,'componentType':orig['componentType'],'count':int(ni.size),'type':'SCALAR'})
   report.append(dict(mesh=mi,primitive=k,material=label,before=len(I),after=len(ni),removed=int((~keep).sum()),proof=proof))
 if not report:continue
 dest=O/f.name;save(j,buf,dest);ng=GLB(dest);assert ng.blob[:len(g.blob)]==g.blob and ng.j['materials']==g.j['materials'] and ng.j['images']==g.j['images'] and ng.j['accessors'][:len(g.j['accessors'])]==g.j['accessors']
 rr2=dict(id=mid,target='assets/'+files[mid],file=f.name,before_sha256=sha(f.read_bytes()),sha256=sha(dest.read_bytes()),bytes=dest.stat().st_size,triangles_removed=sum(q['removed']for q in report),removed_area_m2=sum(k['hidden_area_m2']for q in report for k in q['proof']),details=report)
 out.append(rr2);print(mid,rr2['triangles_removed'],rr2['removed_area_m2'],rr2['sha256'],flush=True)
(O/'receipt.json').write_text(json.dumps(dict(models=out,triangles_removed=sum(q['triangles_removed']for q in out)),indent=2,ensure_ascii=False))
