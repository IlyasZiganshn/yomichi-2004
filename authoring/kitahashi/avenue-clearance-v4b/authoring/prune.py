"""Compact only complete selected source boughs/cards; retain attribute component bytes and all source PBR maps; rebake model-local transport."""
from pathlib import Path
import numpy as np,json,sys,tempfile,copy,hashlib,subprocess,os,shutil
from bake_canopy import read,write
D=Path(__file__).resolve().parent.parent
def prune(src,cuts,topo,out):
 j,b=read(src);old=j['bufferViews'];acc=j['accessors'];new=[];acs=[];buf=bytearray();masks=[np.isin(topo['bark'],cuts['woodMask']),np.isin(topo['leaves'],cuts['leafMask'])]
 def add(v,data):
  buf.extend(b'\0'*(-len(buf)%4));v=copy.copy(v);v.update(byteOffset=len(buf),byteLength=len(data));new.append(v);buf.extend(data);return len(new)-1
 def source(id):
  a=acc[id];v=old[a['bufferView']];d=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']]);n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],n),d,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d.itemsize*n),d.itemsize))
 def aa(idx,t):
  a=copy.copy(acc[idx]);v={'buffer':0};a['count']=len(t);a.pop('byteOffset',None);a['bufferView']=add(v,t.copy().tobytes())
  for key in ['max','min']:
   if key in a:a[key]=getattr(t,key)(axis=0).tolist()
  acs.append(a);return len(acs)-1
 pproof=[]
 for idx,p in enumerate(j['meshes'][0]['primitives']):
  ix=source(p['indices']).reshape(-1,3);kept=ix[masks[idx]];vi,ix2=np.unique(kept,return_inverse=True);ix2=ix2.reshape(-1,3);assert np.array_equal(kept,vi[ix2]);hashes={}
  for u,a in list(p['attributes'].items()):
   ar=source(a);sub=ar[vi];p['attributes'][u]=aa(a,sub);assert np.array_equal(sub[ix2],ar[kept]);hashes[u]=hashlib.sha256(ar[kept].tobytes()).hexdigest()
  p['indices']=aa(p['indices'],ix2.astype(ix.dtype).reshape(-1,1));pproof.append({'originalTriangles':len(ix),'kept':len(kept),'retainedFaceCornerAttributeSHA256':hashes})
 ih=[]
 for img in j['images']:
  v=old[img['bufferView']];off=v.get('byteOffset',0);data=b[off:off+v['byteLength']];img['bufferView']=add({'buffer':0},data);ih.append(hashlib.sha256(data).hexdigest())
 j['bufferViews']=new;j['accessors']=acs;j['asset']['generator']+=' + source bough clearance';write(out,j,buf);return {'materialGroups':pproof,'sourceImageSha256':ih}
if __name__=='__main__':
 import bake_canopy
 src=Path(sys.argv[1]);topo=np.load(D/'source/topology.npz');cuts=json.loads((D/'source/decisions.json').read_text());facts={}
 with tempfile.TemporaryDirectory()as name:
  T=Path(name);shutil.copy(Path(__file__).parent/'canopy.cpp',T/'canopy.cpp');subprocess.run(['g++','-O3','-fopenmp','-std=c++17',str(T/'canopy.cpp'),'-o',str(T/'canopy')],check=True);bake_canopy.P=T
  for k,v in cuts.items():
   out=D/'pack/nature'/('yamazakura-'+k+'.glb');raw=T/out.name;row=prune(src,v,topo,raw);facts[k]={**row,'transport':bake_canopy.build(raw,out,80),'sourceGLBSHA256':hashlib.sha256(src.read_bytes()).hexdigest()}
 (D/'QA/retained-source-geometry.json').write_text(json.dumps(facts,indent=2))
