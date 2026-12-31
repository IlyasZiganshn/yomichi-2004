"""Targeted same-material exact coplanar source appearance comparison.
Actual source UV roles, source pixel values with actual sampler wrapping,
vertex tint and transformed shading normals at geometrically shared points.
Only substantial meaningful deltas go to actual ordinary-eye ray test.
No input changes, no inference that all same-material geometry is a defect.
"""
from pathlib import Path
import numpy as np,json,struct,gzip,io,math,argparse,collections
from PIL import Image
from scipy.spatial.transform import Rotation
P=argparse.ArgumentParser();P.add_argument('runtime',type=Path);P.add_argument('audit',type=Path);P.add_argument('pairs',type=Path);P.add_argument('out',type=Path);a=P.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True);root=a.runtime/'imports';ex=json.load(open(a.audit/'extraction.json'));world=json.load(open(a.runtime/'world.json'));models={x['id']:x['url']for x in json.load(open(root/'placements.json'))['models']}
D=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);Q=np.dtype([('a','<u4'),('b','<u4'),('exactArea','<f4'),('maxSep','<f4'),('dot','<f4')]);L=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);tr=np.memmap(a.audit/'world-triangles.bin',D,mode='r');ps=np.memmap(a.pairs,Q,mode='r')if a.pairs.stat().st_size else np.empty(0,Q);legacy=np.frombuffer(gzip.decompress((a.runtime/'scene.bin.gz').read_bytes()),L).reshape(-1,3)
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def load(f):
 b=f.read_bytes();b=gzip.decompress(b)if b[:2]==b'\x1f\x8b'else b;n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),memoryview(b)[28+n:]
def ac(j,b,i,integer=False):
 q=j['accessors'][i];dt=np.dtype(DT[q['componentType']]);d=DIM[q['type']];v=j['bufferViews'][q['bufferView']];assert not q.get('sparse');x=np.ndarray((q['count'],d),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+q.get('byteOffset',0),strides=(v.get('byteStride',d*dt.itemsize),dt.itemsize)).copy()
 if not integer:
  if q.get('normalized')and q['componentType']!=5126:x=np.clip(x.astype('f8')/np.iinfo(dt).max,-1,1)
  else:x=x.astype('f8')
 return x
def norm(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-20)
def normal_matrix(n):
 if 'matrix'in n:return np.asarray(n['matrix'],'f8').reshape(4,4).T
 M=np.eye(4);M[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1]*3));M[:3,3]=n.get('translation',[0]*3);return M
def instM(q):
 if 'matrix'in q:return normal_matrix(q)
 y=q.get('yaw',0)/2;s=q.get('scale',1);s=[s]*3 if isinstance(s,(float,int))else s
 return normal_matrix({'translation':q.get('position',[0]*3),'rotation':q.get('quaternion',[0,math.sin(y),0,math.cos(y)]),'scale':s})
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
def half(p,fn):
 if not len(p):return p
 out=[];x=p[-1];dx=fn(x)
 for y in p:
  dy=fn(y)
  if (dx>=-1e-12)!=(dy>=-1e-12):out.append(x+(y-x)*(dx/(dx-dy)))
  if dy>=-1e-12:out.append(y)
  x=y;dx=dy
 return np.asarray(out,'f8').reshape(-1,2)
def poly(A,B):
 n=norm(np.cross(A[1]-A[0],A[2]-A[0]));m=norm(np.cross(B[1]-B[0],B[2]-B[0]));ax=abs(n).argmax();u,v=(ax+1)%3,(ax+2)%3;P=A[:,[u,v]];Q=B[:,[u,v]];sign=1 if cross2(Q[1]-Q[0],Q[2]-Q[0])>0 else -1
 for x,y in zip(Q,np.roll(Q,-1,axis=0)):P=half(P,lambda p:sign*cross2(y-x,p-x))
 if len(P)<3:return None
 da=n@A[0];db=m@B[0]
 def sep(q):return ((da-n[u]*q[0]-n[v]*q[1])/n[ax]-(db-m[u]*q[0]-m[v]*q[1])/m[ax])*abs(n[ax])
 P=half(P,lambda q:.00015-sep(q));P=half(P,lambda q:.00015+sep(q))
 if len(P)<3:return None
 c=P.mean(0);q=np.concatenate([c[None],c[None]*.35+P*.65],axis=0)
 def bc(T):
  M=T[:,[u,v]];E=np.stack([M[1]-M[0],M[2]-M[0]]);z=(q-M[0])@np.linalg.inv(E);return np.c_[1-z.sum(1),z]
 return bc(A),bc(B)
def srgb(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def enc(x):x=np.clip(x,0,1);return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def sample(im,U,sampler):
 # Match GL repeat/clamp/mirrored-repeat, linear filtering at actual texel center.
 W,H=im.shape[1],im.shape[0];u=U.copy()
 def wrap(v,mode):
  if mode==33071:return np.clip(v,0,1)
  if mode==33648:return 1-abs((v%2)-1)
  return v%1
 u[:,0]=wrap(u[:,0],sampler.get('wrapS',10497));u[:,1]=wrap(u[:,1],sampler.get('wrapT',10497));x=u[:,0]*W-.5;y=u[:,1]*H-.5;x0=np.floor(x).astype(int);y0=np.floor(y).astype(int);dx=x-x0;dy=y-y0
 def coord(v,n,mode):
  return v%n if mode==10497 else np.clip(v,0,n-1)
 X0=coord(x0,W,sampler.get('wrapS',10497));X1=coord(x0+1,W,sampler.get('wrapS',10497));Y0=coord(y0,H,sampler.get('wrapT',10497));Y1=coord(y0+1,H,sampler.get('wrapT',10497))
 return ((im[Y0,X0].astype('f8')*(1-dx[:,None])+im[Y0,X1]*dx[:,None])*(1-dy[:,None])+(im[Y1,X0].astype('f8')*(1-dx[:,None])+im[Y1,X1]*dx[:,None])*dy[:,None])/255.
cache={};imagecache={};legacyimages={};facecache=collections.OrderedDict();Mcache={};prims=collections.defaultdict(list)
for p in ex['primitives']:prims[p['model']].append(p)
def model(mid):
 if mid in cache:return cache[mid]
 j,b=load(root/models[mid]);nodeM={}
 def visit(i,M):
  n=j['nodes'][i];m=M@normal_matrix(n);nodeM[i]=m
  for ch in n.get('children',[]):visit(ch,m)
 for i in j['scenes'][j.get('scene',0)]['nodes']:visit(i,np.eye(4))
 cache[mid]=(j,b,nodeM,{})
 return cache[mid]
def texture(mid,j,b,info):
 tx=j['textures'][info['index']];i=tx.get('extensions',{}).get('EXT_texture_webp',{}).get('source',tx.get('source'));key=(mid,i)
 if key not in imagecache:
  im=j['images'][i]
  if 'bufferView'in im:
   v=j['bufferViews'][im['bufferView']];off=v.get('byteOffset',0);raw=bytes(b[off:off+v['byteLength']])
  else:
   f=(root/models[mid]).parent/im['uri'];raw=f.read_bytes()
   if 'yomichiFallback'in im.get('extras',{}):
    z=im['extras']['yomichiFallback'];raw=raw[z['offset']:z['offset']+z['packedBytes']]
  imagecache[key]=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'))
 return imagecache[key],j.get('samplers',[{}])[tx['sampler']]if 'sampler'in tx else {}
def imported_face(i):
 ow=ex['owners'][int(tr[i]['owner'])];mid=ow['model'];f=int(tr[i]['face']);j,b,nM,A=model(mid);p=next(z for z in prims[mid]if z['firstFace']<=f<z['firstFace']+z['faces']);key=(p['mesh'],p['primitive'])
 if key not in A:
  q=j['meshes'][p['mesh']]['primitives'][p['primitive']];at=q['attributes'];idx=ac(j,b,q['indices'],True).reshape(-1,3).astype('i8');vals={k:ac(j,b,x)for k,x in at.items()};A[key]=(q,idx,vals)
 q,idx,vals=A[key];ii=idx[f-p['firstFace']];v={k:x[ii]for k,x in vals.items()};mat=j['materials'][q['material']];o=int(tr[i]['owner']);mk=(o,p['node'])
 if mk not in Mcache:Mcache[mk]=np.linalg.inv((instM(ow['placement'])@nM[p['node']])[:3,:3])
 return mid,j,b,v,mat,Mcache[mk]
def grad_normal(P,U,N,tn):
 E=np.stack([P[1]-P[0],P[2]-P[0]]);V=U[1:]-U[0]
 if abs(np.linalg.det(V))<1e-9:return N
 J=np.linalg.solve(V,E);T=J[0]-np.sum(N*J[0],axis=1,keepdims=True)*N;T=norm(T);B=norm(np.cross(N,T));B*=np.sign(B@J[1])[:,None];return norm(T*tn[:,0,None]+B*tn[:,1,None]+N*tn[:,2,None])
def appearance(i,bary,orient=1):
 T=tr[i]['xyz'].astype('f8');mw=ex['materials'][int(tr[i]['material'])];ow=ex['owners'][int(tr[i]['owner'])];n=len(bary);G=np.repeat(norm(np.cross(T[1]-T[0],T[2]-T[0]))[None],n,axis=0)*orient
 if ow['kind']=='legacy':
  v=legacy[int(tr[i]['face'])];tile=int(v['tile'][0]);U=v['uv'].astype('f8');uv=bary@U;C=bary@(v['c'].astype('f8')/255.);N=norm(bary@(v['n'].astype('f8')/127.))*orient
  if tile not in legacyimages:legacyimages[tile]=[np.asarray(Image.open(a.runtime/'maps'/f'{tile}-{k}.webp').convert('RGB'))for k in ('c','n')]
  im,nm=legacyimages[tile];c=sample(im,uv,{});s=sample(nm,uv,{});base=np.clip(c if 14<=tile<=19 else C*(1 if tile==0 else c/np.maximum(.1,world['averages'][tile])),.008,1)
  if tile!=0:
   xy=(s[:,:2]*2-1)*.64;tn=np.c_[xy,np.sqrt(np.maximum(.02,1-(xy*xy).sum(1)))];N=grad_normal(T,U,N,tn)
  return base,N,s[:,2],np.zeros(n),np.ones(n),uv
 mid,j,b,v,m,normalM=imported_face(i);pbr=m.get('pbrMetallicRoughness',{});C=bary@v.get('COLOR_0',np.ones((3,3)))[:,:3];N=norm((bary@v['NORMAL'])@normalM)*orient if 'NORMAL'in v else G
 def layer(info):
  if info is None:return None,None,None
  tf=info.get('extensions',{}).get('KHR_texture_transform',{});U=v[f"TEXCOORD_{tf.get('texCoord',info.get('texCoord',0))}"];sx,sy=tf.get('scale',[1,1]);r=tf.get('rotation',0);co,si=math.cos(r),math.sin(r);U=U@np.array([[sx*co,sx*si],[-sy*si,sy*co]])+tf.get('offset',[0,0]);uv=bary@U;im,sm=texture(mid,j,b,info);return sample(im,uv,sm),U,uv
 base,Bu,Buv=layer(pbr.get('baseColorTexture'));base=enc((srgb(base)if base is not None else 1)*C*np.array(pbr.get('baseColorFactor',[1,1,1,1])[:3]));ns,Nu,_=layer(m.get('normalTexture'))
 if ns is not None:
  tn=ns*2-1;tn[:,:2]*=m['normalTexture'].get('scale',1);tn=norm(tn);info=m['normalTexture'];tf=info.get('extensions',{}).get('KHR_texture_transform',{});sc=tf.get('scale',[1,1])
  # Actual shader chooses authored tangent only for unrotated positive UV0.
  useTan='TANGENT'in v and tf.get('texCoord',info.get('texCoord',0))==0 and abs(tf.get('rotation',0))<1e-9 and sc[0]>0 and sc[1]>0
  if useTan:
   linear=np.linalg.inv(normalM);tan=(bary@v['TANGENT'][:,:3])@linear.T;tan=norm(tan-np.sum(tan*N,axis=1,keepdims=True)*N);bitan=norm(np.cross(N,tan));bitan*=np.sign((bary@v['TANGENT'][:,3])*np.linalg.det(linear))[:,None];N=norm(tan*tn[:,0,None]+bitan*tn[:,1,None]+N*tn[:,2,None])
  else:N=grad_normal(T,Nu,N,tn)
 orm,_,_=layer(pbr.get('metallicRoughnessTexture'));rough=(orm[:,1]if orm is not None else np.ones(n))*pbr.get('roughnessFactor',1);metal=(orm[:,2]if orm is not None else np.ones(n))*pbr.get('metallicFactor',1)
 ao,_,_=layer(m.get('occlusionTexture'));oc=1-(1-(ao[:,0]if ao is not None else np.ones(n)))*m.get('occlusionTexture',{}).get('strength',1)
 return base,N,rough,metal,oc,Buv
stats=collections.Counter();targets=[];ledger=[]
for k,r in enumerate(ps):
 Aidx,Bidx=int(r['a']),int(r['b']);A,B=tr[Aidx],tr[Bidx]
 if r['exactArea']<.0005:stats['microPairSkipped']+=1;continue
 assert A['material']==B['material'];p=poly(A['xyz'].astype('f8'),B['xyz'].astype('f8'))
 if p is None:stats['nonOverlapNumerical']+=1;continue
 ba,bb=p;x=appearance(Aidx,ba,1);y=appearance(Bidx,bb,1 if r['dot']>0 else -1);c=np.max(abs(x[0]-y[0]),axis=1);ang=np.degrees(np.arccos(np.clip(np.sum(x[1]*y[1],axis=1),-1,1)));rough=abs(x[2]-y[2]);metal=abs(x[3]-y[3]);ao=abs(x[4]-y[4]);uv=None
 if x[5]is not None and y[5]is not None:
  z=x[5]-y[5];z-=np.round(z);uv=float(np.max(abs(z)))
 significant=bool(np.median(c)>.08 or (c.max()>.16 and c.mean()>.055)or np.median(ang)>18 or np.median(rough)>.2 or np.median(metal)>.2 or np.median(ao)>.18)
 if not significant:
  if max(c.max(),rough.max(),metal.max(),ao.max())<.02 and ang.max()<3:stats['sourceAppearanceEquivalent']+=1
  else:stats['minorSourceDifferenceNotTargeted']+=1
  continue
 score=c+ang/100+rough*.25+metal*.25+ao*.25;idx=int(score.argmax());point=((ba[idx]@A['xyz'])+(bb[idx]@B['xyz']))*.5
 g=len(ledger);targets.append((Aidx,Bidx,float(r['exactArea']),*point.tolist(),g));ledger.append({'worldA':Aidx,'worldB':Bidx,'exactAreaM2':float(r['exactArea']),'material':ex['materials'][int(A['material'])],'ownerA':ex['owners'][int(A['owner'])],'ownerB':ex['owners'][int(B['owner'])],'pointXYZ':point.tolist(),'baseColorDeltaMedian':float(np.median(c)),'baseColorDeltaMax':float(c.max()),'normalAngleMedianDeg':float(np.median(ang)),'normalAngleMaxDeg':float(ang.max()),'roughnessDeltaMedian':float(np.median(rough)),'metalDeltaMedian':float(np.median(metal)),'aoDeltaMedian':float(np.median(ao)),'repeatUvModDelta':uv,'sourceFaceA':int(A['face']),'sourceFaceB':int(B['face'])})
 stats['meaningfulSourceDifference']+=1
 if k%1000==0:print('compared',k,'targeted',len(targets),flush=True)
with (O/'appearance-targets.tsv').open('w')as f:
 for r in targets:f.write(' '.join(map(str,r))+'\n')
(O/'appearance-ledger.json').write_text(json.dumps({'scope':'Same material exact opaque groups >.01m² max overlap. Pairs <.0005m² skipped as microcontacts; actual source texture/vertex tint/normal/roughness/metal/AO sampling at overlap interior points. Meaningful deltas prefilter actual public-eye source appearance triage, not final raster defect proof. Identical appearance does not prove identical baked irradiance.','stats':dict(stats),'pairs':len(ps),'targets':ledger},indent=2));print(stats,'target count',len(targets))
