"""Convert a licensed source crossing into baked static exact GLB and moving native ABI. Does NOT convert unsupported 20m coach."""
from pathlib import Path
import numpy as np,struct,json,hashlib,copy,collections,math,gzip,io
from PIL import Image
R=Path(__file__).resolve().parent;S=json.loads((R/'crossing-source.json').read_text());b=(R/'crossing-source.glb').read_bytes();assert hashlib.sha256(b).hexdigest()==S['sha256'];nt=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+nt]);raw=memoryview(b)[28+nt:];E=R/'export';E.mkdir(exist_ok=True);T={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'};D={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def ar(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];t=np.dtype(T[a['componentType']]);d=D[a['type']];return np.ndarray((a['count'],d),t,buffer=raw,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d*t.itemsize),t.itemsize))
def img(i):
 v=g['bufferViews'][g['images'][i]['bufferView']];st=v.get('byteOffset',0);return raw[st:st+v['byteLength']]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def loc(n):
 m=np.eye(4);x,y,z,w=n.get('rotation',[0,0,0,1]);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m
W={};parents={i:j for j,n in enumerate(g['nodes'])for i in n.get('children',[])}
def world(i):
 if i not in W:W[i]=world(parents[i])@loc(g['nodes'][i]) if i in parents else loc(g['nodes'][i])
 return W[i]
nds={n['name']:i for i,n in enumerate(g['nodes'])};hub=nds['RLB_CrankHub'];move={hub,*g['nodes'][hub]['children']};pivot=world(hub)[:3,3];assert np.allclose(pivot,[1.15,.95,.30],atol=.00001)
def vals(i):
 n=g['nodes'][i];m=world(i)
 for p in g['meshes'][n['mesh']]['primitives']:
  a=p['attributes'];P=ar(a['POSITION']).astype('f8')@m[:3,:3].T+m[:3,3];N=ar(a['NORMAL']).astype('f8')@np.linalg.inv(m[:3,:3]);U=ar(a['TEXCOORD_0']).astype('f8');I=ar(p['indices']).ravel().astype('i4');yield P,N,U,I,p['material']
def stable(name):
 sel=[i for i,n in enumerate(g['nodes'])if ((name=='rail-mast' and n['name'].startswith('RLW_') and not n['name'].startswith(('RLW_LampLens','RLW_IndicatorArrow')))or(name=='rail-gearbox' and n['name'].startswith('RLB_')and i not in move))]
 buf=bytearray();views=[];acc=[];mat=[];tex=[];ims=[];mm={};tt={};ii={};packs=collections.defaultdict(list);pr=[];points=[]
 def view(bb,target=None,stride=0):
  buf.extend(b'\0'*(-len(buf)%4));v=dict(buffer=0,byteOffset=len(buf),byteLength=len(bb));buf.extend(bb)
  if target:v['target']=target
  if stride:v['byteStride']=stride
  views.append(v);return len(views)-1
 def put(x,ty,ct,target,n=False,box=False,stride=0):
  z=dict(bufferView=view(np.asarray(x,dtype=T[ct],order='C').tobytes(),target,stride),count=len(x),type=ty,componentType=ct)
  if n:z['normalized']=True
  if box:z.update(min=x[:,:3].min(0).tolist(),max=x[:,:3].max(0).tolist())
  acc.append(z);return len(acc)-1
 def texture(ref):
  old=ref['index']
  if old not in tt:
   o=copy.deepcopy(g['textures'][old]);idx=o['source']
   if idx not in ii:
    im=copy.deepcopy(g['images'][idx]);im['bufferView']=view(img(idx));ii[idx]=len(ims);ims.append(im)
   o['source']=ii[idx];tt[old]=len(tex);tex.append(o)
  ref['index']=tt[old]
 for k in sel:
  nm=g['nodes'][k]['name']
  for P,N,U,J,mid in vals(k):
   if nm=='RLW_Footing':
    hi=P[:,1].max();lo=P[:,1].min();fac=(hi-lo+.06)/(hi-lo);P[:,1]=lo-.06+(P[:,1]-lo)*fac;N[:,1]/=fac
   if name=='rail-gearbox':
    P[:,[0,2]]-=pivot[[0,2]]
    if nm=='RLB_Plinth':
     hi=P[:,1].max();lo=P[:,1].min();fac=1+.26/(hi-lo);P[:,1]=lo-.06+(P[:,1]-lo)*fac;N[:,1]/=fac
    else:P[:,1]+=.20
   M=np.linalg.norm(N,axis=1,keepdims=True);N=N/np.maximum(M,1e-12)
   points.append(P);packs[mid].append((P,N,U,J))
 for mid,blocks in sorted(packs.items()):
  m=copy.deepcopy(g['materials'][mid]);pbr=m.get('pbrMetallicRoughness',{})
  for q in (pbr,m):
   for k,v in q.items():
    if k.endswith('Texture')and isinstance(v,dict)and'index'in v:texture(v)
  mi=len(mat);mat.append(m);cnt=0;inds=[]
  for P,N,U,J in blocks:inds.append(J+cnt);cnt+=len(P)
  P=np.concatenate([a[0]for a in blocks]);N=np.concatenate([a[1]for a in blocks]);U=np.concatenate([a[2]for a in blocks]);Q=4096;po=np.pad(np.rint(P*Q).astype('<i2'),((0,0),(0,1)));nn=np.pad(np.rint(np.clip(N,-1,1)*127).astype('i1'),((0,0),(0,1)));po=put(po,'VEC3',5122,34962,box=True,stride=8);nn=put(nn,'VEC3',5120,34962,n=True,stride=4);uv=put(U,'VEC2',5126,34962);ind=put(np.concatenate(inds),'SCALAR',5123 if cnt<65536 else 5125,34963);pr.append({'attributes':{'POSITION':po,'NORMAL':nn,'TEXCOORD_0':uv},'indices':ind,'material':mi})
 h=dict(asset={'version':'2.0','generator':'Yomichi | actual CC0 rail signal','extras':{'author':S['creator'],'source':S['url'],'license':S['license'],'sourceSHA256':S['sha256']}},extensionsRequired=['KHR_mesh_quantization'],extensionsUsed=['KHR_mesh_quantization'],scene=0,scenes=[{'nodes':[0]}],nodes=[{'name':name,'mesh':0,'scale':[1/4096]*3}],meshes=[{'name':name,'primitives':pr}],materials=mat,textures=tex,images=ims,samplers=g['samplers'],accessors=acc,bufferViews=views,buffers=[{'byteLength':len(buf)}]);doc=json.dumps(h,separators=(',',':')).encode();doc+=b' '*(-len(doc)%4);buf+=b'\0'*(-len(buf)%4);out=E/(name+'.glb');out.write_bytes(b'glTF'+struct.pack('<II',2,28+len(doc)+len(buf))+struct.pack('<I4s',len(doc),b'JSON')+doc+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
 P=np.concatenate(points);return dict(id=name,sourceNodes=len(sel),materials=len(mat),bounds=[P.min(0).round(6).tolist(),P.max(0).round(6).tolist()],bytes=out.stat().st_size,sha256=sha(out),triangles=sum(len(a[3])//3 for b in packs.values()for a in b))
def dynamic():
 # Read only the small two actual map atlases used by the moving source (no shadow bake).
 txcache={}
 def sampled(t,U):
  ti=g['textures'][t['index']]['source']
  if ti not in txcache:
   a=Image.open(io.BytesIO(img(ti)));a.thumbnail((1024,1024),Image.Resampling.BOX);txcache[ti]=np.array(a.convert('RGB'))
  a=txcache[ti];h,w=a.shape[:2];x=np.clip(U[:,0],0,1)*(w-1);y=np.clip(U[:,1],0,1)*(h-1);i=x.astype(int);j=y.astype(int);f=(x-i)[:,None];v=(y-j)[:,None];return ((1-f)*(1-v)*a[j,i]+f*(1-v)*a[j,np.minimum(i+1,w-1)]+(1-f)*v*a[np.minimum(j+1,h-1),i]+f*v*a[np.minimum(j+1,h-1),np.minimum(i+1,w-1)])/255.
 def cut(poly,x,lo):
  if not poly:return []
  o=[];a=poly[-1];ai=a[0]>=x if lo else a[0]<=x
  for b0 in poly:
   bi=b0[0]>=x if lo else b0[0]<=x
   if ai!=bi:
    w=(x-a[0])/(b0[0]-a[0]);o.append(a+(b0-a)*w)
   if bi:o.append(b0)
   a=b0;ai=bi
  return o
 def slices(A):
  t=.055;lo=A[:,0].min();hi=A[:,0].max()
  if hi-lo<t:return [A]
  out=[]
  for tile in range(math.floor(lo/t),math.ceil(hi/t)):
   pp=cut(cut(list(A),tile*t,True),(tile+1)*t,False)
   for i in range(1,len(pp)-1):
    fg=np.array([pp[0],pp[i],pp[i+1]])
    if np.linalg.norm(np.cross(fg[1,:3]-fg[0,:3],fg[2,:3]-fg[0,:3]))>1e-11:out.append(fg)
  return out
 extent=max(vals0[0][:,0].max() for i in move for vals0 in vals(i))-pivot[0];fixed=.46;scale=(3.45-fixed)/(extent-fixed)
 def pack(key,indices,origin,flag,adjust):
  data=[];bounds=[];nc=0;nsrc=0
  dtype=np.dtype([('p','<f4',3),('n','i1',3),('joint','i1'),('rgb','u1',3),('alpha','u1'),('r','u1'),('m','u1'),('light','u1'),('pad','u1')]);assert dtype.itemsize==24
  for i in sorted(indices):
   nm=g['nodes'][i]['name']
   for P,N,U,J,mid in vals(i):
    nsrc+=len(J)//3;P-=origin
    if adjust and nm in ('RLB_Boom','RLB_BoomTip','RLB_BoomRings'):
     srcx=P[:,0].copy();idx=srcx>fixed;P[idx,0]=fixed+(srcx[idx]-fixed)*scale;N[idx,0]/=scale
    a=np.column_stack((P,N,U))[J].reshape(-1,3,8)
    if adjust and nm.startswith('RLB_Boom'):a=np.concatenate([T for pair in a for T in slices(pair)]).reshape(-1,3,8)
    a=a.reshape(-1,8);P,N,U=a[:,:3],a[:,3:6],a[:,6:];N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);pbr=g['materials'][mid].get('pbrMetallicRoughness',{});rgb=pbr.get('baseColorFactor',[1,1,1,1])[:3]
    if 'baseColorTexture'in pbr:
     z=sampled(pbr['baseColorTexture'],U);lin=np.where(z<=.04045,z/12.92,((z+.055)/1.055)**2.4)*rgb
    else:lin=np.tile(rgb,(len(P),1))
    # The authored lens is red; its electrical emission is governed only by the live crossing clock.
    if flag==3:lin*=.23
    elif flag==4:lin[:]=[.12,.043,.008]
    srgb=np.where(lin<.0031308,lin*12.92,1.055*lin**(1/2.4)-.055)
    r=pbr.get('roughnessFactor',1.);m=pbr.get('metallicFactor',1.)
    if 'metallicRoughnessTexture'in pbr:
     z=sampled(pbr['metallicRoughnessTexture'],U);r=r*z[:,1];m=m*z[:,2]
    b0=np.zeros(len(P),dtype);b0['p']=P;b0['n']=np.rint(np.clip(N,-1,1)*127).astype('i1');b0['rgb']=np.rint(np.clip(srgb,0,1)*255).astype('u1');b0['alpha']=255;b0['r']=np.rint(np.clip(r,0,1)*255).astype('u1');b0['m']=np.rint(np.clip(m,0,1)*255).astype('u1');b0['light']=flag;data.append(b0.tobytes());nc+=len(b0);bounds.append((P.min(0),P.max(0)))
  out=E/(key+'.bin.gz');body=b''.join(data);out.write_bytes(gzip.compress(body,compresslevel=6,mtime=0));lo=np.min([a[0]for a in bounds],axis=0);hi=np.max([a[1]for a in bounds],axis=0);return dict(id=key,originalFaces=nsrc,faces=nc//3,bytes=out.stat().st_size,decodedBytes=len(body),sha256=sha(out),bounds=[lo.round(6).tolist(),hi.round(6).tolist()],originMeters=origin.round(6).tolist())
 aa=pack('rail-source-moving-arm',move,pivot,0,True);assert abs(aa['bounds'][1][0]-3.45)<1e-5
 lights=[]
 for o in ['Left','Right']:
  i=nds['RLW_LampLens'+o];P=list(vals(i))[0][0];origin=(P.min(0)+P.max(0))/2;lights.append(pack('rail-source-lens-'+o.lower(),[i],origin,3,False))
 arrows=[]
 for o in ['Left','Right']:
  i=nds['RLW_IndicatorArrow'+o];P=list(vals(i))[0][0];origin=(P.min(0)+P.max(0))/2;arrows.append(pack('rail-source-arrow-'+o.lower(),[i],origin,4,False))
 return [aa,*lights,*arrows]
if __name__=='__main__':
 stat=[stable(k)for k in ('rail-mast','rail-gearbox')];dy=dynamic();facts={'source':S,'static':stat,'kinematic':dy,'sourcePivot':pivot.tolist(),'calibratedWorldHeight':1.15,'armLength':3.45,'notes':'Only branch source parts with original crank hub and counterweight articulate. Original pole, buck, bell, terminal, control cabinet, hinges, plinth and lamp optics remain distinct physical geometry. Source base colour/ORM sampled on native moving triangles; long painted surfaces subdivided without changing their source shape; unmodified full PBR atlas on the fixed mast and housing. Bases extend 0.06 m into the verified sloped edge grade. Motor concrete riser raised 0.20 m to match existing hinge elevation; sleeves shortened at original spindle to existing 3.45 m road half-width. Does not replace the original local train or alter track, gate clock, barrier collision, sound or rail motion.'};(E/'rail-infrastructure-provenance.json').write_text(json.dumps(facts,indent=2));print(json.dumps(facts,ensure_ascii=False)[:3500])
