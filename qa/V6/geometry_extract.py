"""Independent static world audit. Exact GLB instances + retained native triangles; no renderer or source modifications."""
import numpy as np, gzip,json,struct,hashlib,math, argparse
from pathlib import Path
from scipy.spatial.transform import Rotation
import collections,io
from PIL import Image
P=argparse.ArgumentParser();P.add_argument('dist',type=Path);P.add_argument('source',type=Path);P.add_argument('out',type=Path);a=P.parse_args();root=a.dist.resolve();out=a.out;out.mkdir(parents=True,exist_ok=True)
src=a.source/'authoring/kitahashi/manifests'
TRI=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);assert TRI.itemsize==52
LEG=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);assert LEG.itemsize==28
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT2':4,'MAT3':9,'MAT4':16}
FLAG={'OPAQUE':0,'MASK':1,'BLEND':2}
sha=lambda x:hashlib.sha256(x).hexdigest()
def glb(p):
 b=p.read_bytes();raw=gzip.decompress(b)if b[:2]==b'\x1f\x8b' else b
 magic,ver,total,ln,tag=struct.unpack_from('<4sIIII',raw);assert (magic,ver,total,tag)==(b'glTF',2,len(raw),0x4e4f534a)
 doc=json.loads(raw[20:20+ln]);binlen,bt=struct.unpack_from('<II',raw,20+ln);assert bt==0x004e4942 and 28+ln+binlen<=len(raw);return doc,memoryview(raw)[28+ln:28+ln+binlen],sha(raw)
def acc(j,b,i,integer=False):
 q=j['accessors'][i];dt=np.dtype(DT[q['componentType']]);d=DIM[q['type']];n=q['count']
 def view(v,off,n,d,dt,step=None):
  v=j['bufferViews'][v];assert v['buffer']==0;stride=step or v.get('byteStride',dt.itemsize*d);assert off>=0 and off+(n-1)*stride+d*dt.itemsize<=v['byteLength']
  return np.ndarray((n,d),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+off,strides=(stride,dt.itemsize)).copy()
 x=view(q['bufferView'],q.get('byteOffset',0),n,d,dt)if 'bufferView'in q else np.zeros((n,d),dt)
 if q.get('sparse'):
  s=q['sparse'];k=s['indices'];idt=np.dtype(DT[k['componentType']]);ids=view(k['bufferView'],k.get('byteOffset',0),s['count'],1,idt).ravel();assert ids.min()>=0 and ids.max()<n;v=s['values'];x[ids]=view(v['bufferView'],v.get('byteOffset',0),len(ids),d,dt)
 if not integer:
  if q.get('normalized')and np.issubdtype(dt,np.integer):x=np.clip(x.astype('f4')/np.iinfo(dt).max,-1,1)
  else:x=x.astype('f4')
 assert np.isfinite(x).all()
 return x
def mat(n):
 if 'matrix'in n:return np.asarray(n['matrix'],dtype=np.float64).reshape(4,4).T
 t=np.eye(4);r=n.get('rotation',[0,0,0,1]);t[:3,:3]=Rotation.from_quat(r).as_matrix()@np.diag(n.get('scale',[1,1,1]));t[:3,3]=n.get('translation',[0,0,0]);return t
def instance(q):
 if 'matrix'in q:return mat(q)
 y=q.get('yaw',0)/2;sc=q.get('scale',1);return mat({'translation':q.get('position',[0]*3),'rotation':q.get('quaternion',[0,math.sin(y),0,math.cos(y)]),'scale':[sc]*3 if np.isscalar(sc)else sc})
def area3(t):return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)*.5
def area2(t):
 u=t[:,1]-t[:,0];v=t[:,2]-t[:,0];return np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])*.5
def info(m):
 base=m.get('pbrMetallicRoughness',{})
 return [(k,r)for k,r in [('base',base.get('baseColorTexture')),('metalRough',base.get('metallicRoughnessTexture')),('normal',m.get('normalTexture')),('ao',m.get('occlusionTexture')),('emissive',m.get('emissiveTexture'))]if r]
def lpaths():
 return [p for p in root.rglob('*')if p.is_file()]
w=json.load(open(root/'world.json'));pl=json.load(open(root/'imports/placements.json'))
owners=[{'label':'reserved'}];mats=[];hard=[];review=[];counts=collections.Counter();primitives=[];groups={};decodedImages={};modelResults=[]
ids=np.frombuffer(gzip.decompress((src/'ids.u16.gz').read_bytes()),'<u2');names=json.load(open(src/'names.json'))
legacy=np.frombuffer(gzip.decompress((root/'scene.bin.gz').read_bytes()),LEG).reshape(-1,3);assert len(legacy)==len(ids)==w['tris']
for label in names:owners.append({'kind':'legacy','label':label})
with (out/'world-triangles.bin').open('wb')as f:
 mask=legacy['flag'][:,0]!=-1;orig=np.flatnonzero(mask);lv=legacy[mask];l=np.empty(len(lv),dtype=TRI);l['xyz']=lv['p'];l['owner']=ids[mask].astype('u4')+1;l['face']=orig;l['flags']=0
 for fl,tile in np.unique(np.c_[lv['flag'][:,0],lv['tile'][:,0]].astype(int),axis=0):
  sel=(lv['flag'][:,0]==fl)&(lv['tile'][:,0]==tile);material=len(mats);mats.append({'kind':'legacy','label':w['materials'][tile],'tile':int(tile),'legacyFlag':int(fl),'alpha':'BLEND'if fl==1 else 'MASK'if fl==2 and tile>=8 else 'OPAQUE','doubleSided':True})
  l['material'][sel]=material;l['flags'][sel]=2 if fl==1 else 1 if fl==2 and tile>=8 else 0
 bad=area3(l['xyz'])<=1e-10
 if bad.any():review.append({'kind':'legacy_degenerate','count':int(bad.sum()),'faces':orig[bad][:40].tolist()})
 uvbad=(area2(lv['uv'])<=1e-12)&~bad
 if uvbad.any():review.append({'kind':'legacy_zero_uv','count':int(uvbad.sum()),'faces':orig[uvbad][:40].tolist()})
 l.tofile(f);counts['legacy']=len(l);del l,lv
 instanceOwners=[]
 for i,q in enumerate(pl['instances']):
  instanceOwners.append(len(owners));owners.append({'kind':'imported','label':q.get('label',q.get('landmark',q['model'])),'instance':i,'model':q['model'],'placement':q})
 for row in pl['models']:
  mid=row['id'];p=root/'imports'/row['url'];j,b,h=glb(p)
  if row.get('sourceSha256')and row['sourceSha256']!=h:hard.append({'model':mid,'kind':'source_hash'})
  for i,v in enumerate(j.get('bufferViews',[])):
   if v.get('buffer')!=0 or v.get('byteOffset',0)+v['byteLength']>len(b):hard.append({'model':mid,'kind':'bad_buffer_view','index':i})
  for i,im in enumerate(j.get('images',[])):
   try:
    if 'bufferView'in im:
     v=j['bufferViews'][im['bufferView']];off=v.get('byteOffset',0);imbytes=bytes(b[off:off+v['byteLength']])
    elif 'uri'in im and im.get('extras',{}).get('yomichiFallback'):
     m=im['extras']['yomichiFallback'];g=(p.parent/im['uri']).resolve();assert g.is_relative_to(root)
     if g not in groups:
      gb=g.read_bytes();assert len(gb)==m['groupBytes'] and sha(gb)==m['groupSha256'];groups[g]=gb
     imbytes=groups[g][m['offset']:m['offset']+m['packedBytes']];assert len(imbytes)==m['bytes'] and sha(imbytes)==m['sha256']
    elif 'uri'in im:
     g=(p.parent/im['uri']).resolve();assert g.is_relative_to(root) and g.is_file();imbytes=g.read_bytes()
    else:raise ValueError('missing image reference')
    ih=sha(imbytes)
    if ih not in decodedImages:
     im0=Image.open(io.BytesIO(imbytes));im0.verify();im1=Image.open(io.BytesIO(imbytes));im1.load();decodedImages[ih]={'dims':im1.size,'mode':im1.mode,'format':im1.format,'bytes':len(imbytes)}
   except Exception as e:hard.append({'model':mid,'kind':'missing_or_corrupt_texture','index':i,'error':repr(e)})
  materialIds=[]
  for i,m in enumerate(j.get('materials',[])+[{}]):
   materialIds.append(len(mats));mats.append({'kind':'imported','model':mid,'index':i,'label':m.get('name',''),'alpha':m.get('alphaMode','OPAQUE'),'doubleSided':m.get('doubleSided',False),'textureRoles':[k for k,_ in info(m)],'dynamic':m.get('name')=='Kitahashi | physical rotary grip'})
  local=[]
  def nodes(i,parent):
   n=j['nodes'][i];M=parent@mat(n)
   for ch in n.get('children',[]):yield from nodes(ch,M)
   if 'mesh' not in n:return
   mesh=j['meshes'][n['mesh']]
   for pi,q in enumerate(mesh['primitives']):
    at=q['attributes'];mode=q.get('mode',4);P=acc(j,b,at['POSITION'])
    idx=acc(j,b,q['indices'],True).ravel().astype('i8')if 'indices'in q else np.arange(len(P))
    if not len(idx)or idx.min()<0 or idx.max()>=len(P):raise ValueError('index bounds')
    if mode==4:ix=idx.reshape(-1,3)
    elif mode==5:
     ix=np.stack([idx[:-2],idx[1:-1],idx[2:]],1);ix[1::2,:2]=ix[1::2,1::-1].copy()
    elif mode==6:ix=np.stack([np.repeat(idx[0],len(idx)-2),idx[1:-1],idx[2:]],1)
    else:raise ValueError('unsupported primitive mode')
    mi=q.get('material',-1);m=j['materials'][mi]if mi>=0 else {};MId=materialIds[mi];geom=(P@M[:3,:3].T+M[:3,3])[ix].astype('f4');areas=area3(geom)
    label={'model':mid,'node':i,'mesh':n['mesh'],'primitive':pi,'material':mi,'materialLabel':m.get('name',''),'firstFace':sum(len(z[0])for z in local),'faces':len(ix)}
    if not m.get('name'):review.append({'kind':'unnamed_material',**label})
    deg=areas<=1e-10
    if deg.any():review.append({'kind':'degenerate_faces',**label,'count':int(deg.sum())})
    if 'NORMAL'in at:
     normal=acc(j,b,at['NORMAL']);norm=np.linalg.norm(normal.astype('f8'),axis=1);z=np.count_nonzero(norm<1e-6);na=j['accessors'][at['NORMAL']];ct=na['componentType'];quant=bool(na.get('normalized'))and ct in (5120,5122)
     # Normalized integer attributes quantize a unit vector on a finite grid.
     # Official Khronos validator remains authoritative; don't misreport normal
     # 8-bit unit rounding as a visual/source defect.
     tol=max(.001,math.sqrt(3)/(2*np.iinfo(np.dtype(DT[ct])).max)+1e-5) if quant else .001
     u=np.count_nonzero(abs(norm-1)>tol)
     if z or u:hard.append({'kind':'nonunit_or_zero_normal',**label,'zero':int(z),'nonunit':int(u),'vertexCount':len(norm),'componentType':ct,'normalized':bool(na.get('normalized')),'unitTolerance':tol,'maxUnitResidual':float(np.max(abs(norm-1)))})
    else:review.append({'kind':'generated_normals',**label})
    for role,t in info(m):
     try:
      tex=j['textures'][t['index']];img=tex.get('extensions',{}).get('EXT_texture_webp',{}).get('source',tex.get('source'));assert img is not None and img<len(j['images']);tr=t.get('extensions',{}).get('KHR_texture_transform',{});uv=tr.get('texCoord',t.get('texCoord',0));name=f'TEXCOORD_{uv}';assert name in at and uv<=1
      U=acc(j,b,at[name]);assert U.shape==(len(P),2);su,sv=tr.get('scale',[1,1]);assert np.isfinite([su,sv]).all() and abs(su*sv)>1e-10
      r=tr.get('rotation',0);co,si=math.cos(r),math.sin(r);U=U@np.array([[su*co,su*si],[-sv*si,sv*co]])+tr.get('offset',[0,0]);ua=area2(U[ix]);bad=(ua<=1e-12)&~deg
      if bad.any():review.append({'kind':'collapsed_textured_uv',**label,'role':role,'count':int(bad.sum()),'surfaceAreaM2':float(areas[bad].sum())})
      sam=j['samplers'][tex['sampler']]if 'sampler'in tex else {};wrap=[sam.get('wrapS',10497),sam.get('wrapT',10497)]
      if any(i==33071 for i in wrap):
       clamped=np.any(((U<-.001)|(U>1.001))[:,[i==33071 for i in wrap]],axis=1);frac=float(np.mean(clamped))
       if frac>.01:review.append({'kind':'clamp_uv_outside','fractionVertices':frac,**label,'role':role,'min':U.min(axis=0).tolist(),'max':U.max(axis=0).tolist()})
     except Exception as e:hard.append({'kind':'invalid_texture_or_uv_binding',**label,'role':role,'error':repr(e)})
    flags=FLAG.get(m.get('alphaMode','OPAQUE'),0)|(4 if m.get('doubleSided',False)else 0)|(8 if mats[MId]['dynamic']else 0)
    local.append((geom,MId,flags,label));primitives.append(label)
  try:
   for i in j['scenes'][j.get('scene',0)]['nodes']:list(nodes(i,np.eye(4)))
  except Exception as e:hard.append({'model':mid,'kind':'geometry_parse_error','error':repr(e)});continue
  num=sum(len(t[0])for t in local);occ=0
  for i,q in enumerate(pl['instances']):
   if q['model']!=mid:continue
   X=instance(q);occ+=1
   for t,MId,flags,label in local:
    tri=np.empty(len(t),dtype=TRI);tri['xyz']=t@X[:3,:3].T+X[:3,3];tri['owner']=instanceOwners[i];tri['material']=MId;tri['flags']=flags;tri['face']=np.arange(label['firstFace'],label['firstFace']+len(t),dtype='u4');tri.tofile(f);counts[mid]+=len(t)
  modelResults.append({'model':mid,'uniqueFaces':num,'instances':occ,'sha':h})
  print(mid,num,occ,flush=True)
r={'scope':'Exact retained native triangle flags and all placed static imported scene meshes; both UV sets and image fallback hashes. Dynamic train/people separate, no browser; material/UV flags not all visible defects.','worldSha256':sha((root/'world.json').read_bytes()),'sceneSha256':sha((root/'scene.bin.gz').read_bytes()),'placementsSha256':sha((root/'imports/placements.json').read_bytes()),'triangleCount':sum(counts.values()),'byModel':dict(counts),'owners':owners,'materials':mats,'primitives':primitives,'models':modelResults,'hard':hard,'review':review,'uniqueDecodedImages':len(decodedImages),'fallbackGroups':len(groups)};(out/'extraction.json').write_text(json.dumps(r,ensure_ascii=False,indent=1));print('done',r['triangleCount'],'triangles',len(hard),'hard',len(review),'review',len(decodedImages),'images')
