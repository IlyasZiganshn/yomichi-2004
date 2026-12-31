"""Add model-local ambient visibility to the licensed original meshes. Source texture detail is retained by sampling authored substrate AO at native UVs and blending it into UV1. Only indirect term; NO painted daylight or change of leaf diffuse color. Native GLB core, no custom runtime path.
Usage: python bake_canopy.py <source-glb> <output-glb> [samples]
"""
from pathlib import Path
import io,sys,os,json,struct,subprocess,hashlib,tempfile
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
def read(f):
 b=f.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);return j,bytearray(b[28+n:])
def write(p,j,b):
 j['buffers'][0]['byteLength']=len(b);s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4);b+=b'\0'*(-len(b)%4);p.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(s)+len(b),len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x4e4942)+b)
def build(src,out,samples=80):
 j,b=read(src);assert len(j['nodes'])==1 and not any(k in j['nodes'][0] for k in ('matrix','translation','scale','rotation'))
 def addview(data,target=None):
  b.extend(b'\0'*(-len(b)%4));v={'buffer':0,'byteOffset':len(b),'byteLength':len(data)};b.extend(data)
  if target:v['target']=target
  j['bufferViews'].append(v);return len(j['bufferViews'])-1
 def accessor(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
  n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];d=np.dtype(t);u=np.ndarray((a['count'],n),dtype=d,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',n*d.itemsize),d.itemsize)).copy()
  if a.get('normalized'):u=u/(np.iinfo(d).max)
  return u
 def image(tex):
  t=j['textures'][tex['index']];im=j['images'][t['source']];v=j['bufferViews'][im['bufferView']];off=v.get('byteOffset',0);return Image.open(io.BytesIO(b[off:off+v['byteLength']])).convert('RGBA')
 mats=[];ao=[];tri=[];qs=[];meta=[]
 for m in j['materials']:
  mask=m.get('alphaMode')=='MASK';n=m['name'].lower();thin=mask or any(x in n for x in ('leaves','foliage','frond'))
  # Real leaf layers transmit a small fraction of broad-band indirect; opaque wood does not.
  maskpx=image(m['pbrMetallicRoughness']['baseColorTexture']).getchannel('A') if mask else None
  if maskpx:maskpx.thumbnail((512,512),Image.Resampling.BOX)
  mats.append(struct.pack('<iiff',*(maskpx.size if maskpx else (0,0)),m.get('alphaCutoff',.5),.13 if thin else 0.)+(maskpx.tobytes() if maskpx else b''))
  ao.append(np.asarray(image(m['occlusionTexture']))[:,:,0] if m.get('occlusionTexture') else np.full((1,1),255,np.uint8))
 for mesh in j['meshes']:
  for p in mesh['primitives']:
   att=p['attributes'];assert 'TEXCOORD_1' not in att
   pos=accessor(att['POSITION']);norm=accessor(att['NORMAL']);uv=accessor(att['TEXCOORD_0']);ids=accessor(p['indices']).reshape(-1,3);mat=p['material']
   tri.append(np.column_stack([pos[ids].reshape(-1,9),uv[ids].reshape(-1,6),np.full(len(ids),mat,dtype='<i4').view('<f4')]).astype('<f4'))
   qs.append(np.column_stack([pos,norm,np.full(len(pos),mat,dtype='<i4').view('<f4')]).astype('<f4'))
   au=ao[mat];H,W=au.shape;u=(uv[:,0]%1.)*W-.5;v=(uv[:,1]%1.)*H-.5;ix=np.floor(u).astype(int);iy=np.floor(v).astype(int);dx=u-ix;dy=v-iy
   tex=(au[iy%H,ix%W]*(1-dx)+au[iy%H,(ix+1)%W]*dx)*(1-dy)+(au[(iy+1)%H,ix%W]*(1-dx)+au[(iy+1)%H,(ix+1)%W]*dx)*dy;meta.append((p,len(pos),tex/255.))
 tri=np.concatenate(tri);qs=np.concatenate(qs); Q,ix=np.unique(qs.view(np.dtype((np.void,28))),return_index=True);Q=qs[ix];# preserve exact bit pattern of packed material id
 qm={q.tobytes():i for i,q in enumerate(Q)};inv=np.fromiter((qm[q.tobytes()] for q in qs),int,count=len(qs))
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);f=(t/'in').open('wb');f.write(struct.pack('<4i',len(mats),len(tri),len(Q),samples));f.write(b''.join(mats));f.write(tri.tobytes());f.write(Q.tobytes());f.close()
  subprocess.run([str(P/'canopy'),str(t/'in'),str(t/'out')],env=dict(os.environ,OMP_NUM_THREADS=os.environ.get('CANOPY_THREADS','2')),check=True)
  raw=np.fromfile(t/'out',dtype='<f4');assert len(raw)==len(Q) and np.isfinite(raw).all();vis=raw[inv]
 # Combine sky visibility with a conservative multiple-scatter floor. The receiver still gets separate real sunlight, transmission, probe irradiance and reflections.
 # Standard glTF occlusion at new UV set; an 8-bit LUT replaces no diffuse or roughness maps.
 N=192;x=np.linspace(0,1,N);lut=np.uint8(np.clip((.28+.72*x)[None,:]*x[:,None]*255+.5,0,255));buf=io.BytesIO();Image.fromarray(lut).save(buf,format='PNG',optimize=True)
 bi=addview(buf.getvalue());j['images'].append({'name':'canopy-ambient-visibility','bufferView':bi,'mimeType':'image/png'});sam=len(j.setdefault('samplers',[]));j['samplers'].append({'magFilter':9729,'minFilter':9729,'wrapS':33071,'wrapT':33071});ti=len(j['textures']);j['textures'].append({'sampler':sam,'source':len(j['images'])-1})
 for m in j['materials']:m['occlusionTexture']={'index':ti,'texCoord':1,'strength':1.}
 layer=[];ptr=0
 for p,k,tex in meta:
  q=np.column_stack([vis[ptr:ptr+k],tex]);q=(.5+q*(N-1))/N
  vv=addview(np.uint16(np.clip(q,0,1)*65535+.5).astype('<u2').tobytes(),34962);j['accessors'].append({'bufferView':vv,'componentType':5123,'count':k,'normalized':True,'type':'VEC2'});p['attributes']['TEXCOORD_1']=len(j['accessors'])-1;ptr+=k
  layer.append({'material':j['materials'][p['material']]['name'],'p10_median_p90':list(map(float,np.quantile(vis[ptr-k:ptr],[.1,.5,.9])))})
 j['asset']['generator']+=' + district canopy transport';write(out,j,b)
 return dict(file=src.name,uniquePositionsNormals=len(Q),samples=samples,triangles=len(tri),inputSHA=hashlib.sha256(src.read_bytes()).hexdigest(),outputSHA=hashlib.sha256(out.read_bytes()).hexdigest(),summary=layer)
if __name__=='__main__':print(json.dumps(build(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 80)),flush=True)
