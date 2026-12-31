"""Exact authored geometry addressing and raw glTF chart attribute packing."""
from pathlib import Path
import json,hashlib,struct,math,gzip,sys,copy
import numpy as np
HERE=Path(__file__).resolve().parent
for p in ('surface-gi','native','infra'):sys.path.insert(0,str(HERE.parent/p))
import surface_receivers as S
from pack_mixed import oldD
SHA=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
DT={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5120:'i1',5122:'<i2'}
DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
JOB=np.dtype([('p','<f4',3),('ng','<f4',3),('ns','<f4',3),('face','<u4')])
VIS=np.dtype([('eye','<f4',3),('p','<f4',3),('face','<u4')])
assert JOB.itemsize==40 and VIS.itemsize==28

def raw_attr(j,b,i):
 a=j['accessors'][i];assert 'sparse' not in a;v=j['bufferViews'][a['bufferView']];assert v['buffer']==0
 dt=np.dtype(DT[a['componentType']]);k=DIM[a['type']]
 return np.ndarray((a['count'],k),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize))

def chunks(j,parent=np.eye(4)):
 def rec(i,M):
  n=j['nodes'][i];X=M@S.trs(n)
  for c in n.get('children',[]):yield from rec(c,X) # exactly pack_mixed children-first
  if 'mesh'in n:
   for pi,p in enumerate(j['meshes'][n['mesh']]['primitives']):yield i,n['mesh'],pi,p,X
 for n in j['scenes'][j.get('scene',0)]['nodes']:yield from rec(n,parent)

def ranges(D,doc):
 raw=gzip.decompress((D/'scene.bin.gz').read_bytes());old=np.frombuffer(raw,dtype=oldD).reshape(-1,3)
 first=int(np.sum(old['flag'][:,0]!=-1));legacy=first;del raw,old;out={}
 for m in doc['models']:
  j,b=S.decode(D/'imports'/m['url']);cs=list(chunks(j))
  for idx,o in enumerate(doc['instances']):
   if o['model']!=m['id']:continue
   for ni,mi,pi,p,X in cs:
    n=j['accessors'][p.get('indices',p['attributes']['POSITION'])]['count'];mode=p.get('mode',4)
    assert mode in (4,5,6);ct=n//3 if mode==4 else n-2;k=(idx,m['id'],ni,mi,pi)
    assert k not in out;out[k]=(first,ct);first+=ct
 return legacy,first,out

def append(j,buf,arr,template,index=False):
 A=np.ascontiguousarray(arr);a=copy.deepcopy(template);a.pop('byteOffset',None);a.pop('sparse',None);a['count']=len(A)
 dim=A.shape[1] if A.ndim==2 else 1;row=dim*A.dtype.itemsize;stride=row if index else ((row+3)//4)*4
 buf.extend(b'\0'*((-len(buf))%4));off=len(buf);v={'buffer':0,'byteOffset':off}
 if stride!=row:
  z=np.zeros((len(A),stride),dtype='u1');z[:,:row]=A.view('u1').reshape(len(A),row);bb=z.tobytes();v['byteStride']=stride
 else:bb=A.tobytes()
 v['byteLength']=len(bb);a['bufferView']=len(j['bufferViews']);j['bufferViews'].append(v);buf.extend(bb)
 if 'min'in a:a['min']=A.reshape(len(A),dim).min(0).tolist()
 if 'max'in a:a['max']=A.reshape(len(A),dim).max(0).tolist()
 ix=len(j['accessors']);j['accessors'].append(a);return ix

def glb(j,buf):
 j['buffers'][0]['byteLength']=len(buf);js=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*((-len(js))%4)
 buf.extend(b'\0'*((-len(buf))%4));return struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(buf),len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf

def derive(src,dst,draws,charts,W,H,layoutKey):
 j,b=S.decode(src);j=copy.deepcopy(j);buf=bytearray(b);entries=[]
 prefix=SHA(bytes(b));graph=SHA(enc({k:j.get(k)for k in ['materials','textures','images','samplers','nodes','scenes']}))
 sourceSha=SHA(src.read_bytes());changed=set()
 for key,d in draws.items():
  ci=d['chart']
  if not np.any(ci>=0):continue
  idx,model,ni,mi,pi=key;p=j['meshes'][mi]['primitives'][pi]
  assert (mi,pi)not in changed and p.get('mode',4)==4 and 'targets'not in p and '_YOMI_LIGHT_UV'not in p['attributes']
  changed.add((mi,pi));I=d['I'];K=np.c_[I.ravel(),np.repeat(ci,3)];U,inv=np.unique(K,axis=0,return_inverse=True);J=inv.reshape(-1,3)
  old=dict(p['attributes']);attrs={};proof={}
  for semantic,ac in old.items():
   raw=raw_attr(j,b,ac);a=raw[U[:,0]];original=raw[I].tobytes();assert original==a[J].tobytes(),(model,mi,pi,semantic)
   proof[semantic]=SHA(original);attrs[semantic]=append(j,buf,a,j['accessors'][ac])
  uv=np.full((len(U),2),-1,dtype='<f4')
  for c in np.unique(U[:,1]):
   if c<0:continue
   s=U[:,1]==c;q=charts[int(c)];P=d['W'][U[s,0]]
   uv[s]=(np.array(q['offset'])+(P@np.array(q['basis']).T)/q['pitch']-np.array(q['origin']))/[W,H]
  assert np.all((uv==-1).all(1)|((uv>=0)&(uv<=1)).all(1))
  flags=uv[:,0]>=0;assert np.all(flags[J]==flags[J[:,0]][:,None]);assert int(flags[J[:,0]].sum())==int((ci>=0).sum())
  p['attributes']=attrs;p['attributes']['_YOMI_LIGHT_UV']=append(j,buf,uv,{'componentType':5126,'type':'VEC2'})
  dtype='<u2' if len(U)<=65536 else '<u4';p['indices']=append(j,buf,J.ravel().astype(dtype),{'componentType':5123 if dtype=='<u2' else 5125,'type':'SCALAR'},True)
  p['mode']=4
  entries.append({'instanceIndex':idx,'modelId':model,'nodeIndex':ni,'meshIndex':mi,'primitiveIndex':pi,'vertexCount':len(U),'uvAccessor':p['attributes']['_YOMI_LIGHT_UV'],'validTriangles':int((ci>=0).sum()),'sourceTriangles':len(I),'sourceVertexCount':len(d['W']),'orderedRawAttributeSHA256':proof})
 assert entries and SHA(bytes(buf[:len(b)]))==prefix and SHA(enc({k:j.get(k)for k in ['materials','textures','images','samplers','nodes','scenes']}))==graph
 j['asset']['extras']=dict(j['asset'].get('extras',{}),yomichiContactChart={'sourceSha256':sourceSha,'layoutKey':layoutKey,'originalBinPrefixSHA256':prefix,'unchangedGraphSHA256':graph})
 dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(glb(j,buf));newSha=SHA(dst.read_bytes())
 for e in entries:e['adaptedSourceSha256']=newSha
 # Independently re-read the actual derived GLB, not the in-memory arrays.
 j2,b2=S.decode(dst);assert SHA(bytes(b2[:len(b)]))==prefix
 for e in entries:
  pr=j2['meshes'][e['meshIndex']]['primitives'][e['primitiveIndex']];I2=S.triangle_indices(j2,b2,pr)
  assert len(I2)==e['sourceTriangles']
  for semantic,h in e['orderedRawAttributeSHA256'].items():assert SHA(raw_attr(j2,b2,pr['attributes'][semantic])[I2].tobytes())==h
 return entries,{'sourceSHA256':sourceSha,'derivedSHA256':newSha,'originalBinPrefixSHA256':prefix,'unchangedGraphSHA256':graph}
