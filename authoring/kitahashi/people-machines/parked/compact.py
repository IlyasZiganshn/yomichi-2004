"""Compact standard GLB2: metric mesh quantization, original UVs, readable PBR atlases, embedded provenance; no network at runtime."""
import numpy as np,json,struct,io,hashlib,math,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];dst=R/'export/imports/district';dst.mkdir(exist_ok=True,parents=True)
def rd(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
def stamp(sz=(512,512),idx=0):
 im=Image.new('RGBA',sz,(238,224,178,255));d=ImageDraw.Draw(im);w,h=sz
 def font(fr):
  return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',max(7,int(h*fr)),index=0)
 d.rectangle([0,0,w,h*.28],fill='#28494b');d.text((w*.03,h*.025),'北橋商店街',font=font(.137),fill='#fff6cf')
 d.text((w*.04,h*.30),'夏のおまもり',font=font(.135),fill='#9b4c2a')
 d.line([(w*.06,h*.56),(w*.92,h*.56)],fill='#a89363',width=max(1,int(w*.008)))
 d.text((w*.04,h*.62),['八月の風','朝の踏切','梨の葉','風鈴','雨上がり','店先の灯'][idx%6],font=font(.102),fill='#28494b')
 d.text((w*.05,h*.81),'全六種   一回 100 円',font=font(.071),fill='#9b4c2a');return im
types={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def pack(k):
 g,raw=rd(R/'intermediate'/f'{k}.glb');src,srcraw=rd(R/'source'/f'{k}.glb');extras=src['asset']['extras'];g['asset']['extras']={**extras,'modifications':'Adapted for Yomichi 2004: metric scale, grounding, material calibration, mesh optimization and texture re-encoding. See imports/PROP-CREDITS.txt.'}
 mats=g['materials'];oldacc=g['accessors'];oldv=g['bufferViews'];newa=[];newv=[];buf=bytearray()
 def view(x,target=None,stride=None):
  while len(buf)%4:buf.append(0)
  vi=len(newv); d=dict(buffer=0,byteOffset=len(buf),byteLength=len(x));buf.extend(x)
  if target:d['target']=target
  if stride:d['byteStride']=stride
  newv.append(d);return vi
 def ar(i):
  a=oldacc[i];v=oldv[a['bufferView']];t=np.dtype(types[a['componentType']]);d=dims[a['type']];off=v.get('byteOffset',0)+a.get('byteOffset',0);return np.ndarray((a['count'],d),dtype=t,buffer=raw,offset=off,strides=(v.get('byteStride',t.itemsize*d),t.itemsize))
 def newar(arr,kt,typ,dim,target,norm=False,limits=False,stride=None):
  out={'bufferView':view(arr.tobytes(),target,stride),'componentType':kt,'count':len(arr),'type':typ};
  if norm:out['normalized']=True
  if limits:out.update(min=arr[:,:dim].min(0).tolist(),max=arr[:,:dim].max(0).tolist())
  newa.append(out);return len(newa)-1
 g['extensionsUsed']=list(set(g.get('extensionsUsed',[]))|{'KHR_mesh_quantization'});g['extensionsRequired']=list(set(g.get('extensionsRequired',[]))|{'KHR_mesh_quantization'})
 if k=='shop':
  # The capture already contains some ambient shading. Give it the same sunlight, shadow and exposure as its new neighbourhood, with no self-illumination.
  mats[0].pop('extensions',None);mats[0]['doubleSided']=True;mats[0]['pbrMetallicRoughness']['roughnessFactor']=.86
  for e in ('extensionsUsed','extensionsRequired'):
   g[e]=[a for a in g.get(e,[]) if a!='KHR_materials_unlit']
 if k=='payphone':
  for m in mats:
   if m['name']!='glass':m.pop('alphaMode',None)
 if k=='delivery':
  for m in mats:
   if m['name']=='UCB_GLASS_CLEAN':p=m['pbrMetallicRoughness'];p['baseColorFactor']=[.52,.63,.61,.165];p['roughnessFactor']=.12
   elif m['name']=='Numberplates':m['pbrMetallicRoughness']['roughnessFactor']=.43
 if k=='vending':
  for m in mats:
   if m['name']=='Material.012':
    p=m['pbrMetallicRoughness'];p['baseColorFactor']=[.77,.87,.83,.14];p['roughnessFactor']=.12;p['metallicFactor']=.06
   elif m['name']=='Material.013':m['pbrMetallicRoughness']['metallicFactor']=.24;m['pbrMetallicRoughness']['roughnessFactor']=.42
 if k=='capsule':
  for m in mats:
   if m['name']=='Glass':p=m['pbrMetallicRoughness'];p['baseColorFactor']=[.66,.75,.72,.15];p['roughnessFactor']=.13
   if m['name'].lower().startswith('final') or m['name']=='Main-Sticker':m.pop('alphaMode',None)
 # Index assets once; in many imported scans the original file has one vertex per face corner, with duplicate normals causing unnecessary vertex storage.
 Q=min(8192,2**math.floor(math.log2(32000/max(abs(ar(p['attributes']['POSITION'])).max() for mesh in g['meshes'] for p in mesh['primitives']))))
 for node in g['nodes']:
  if 'mesh'in node:assert not set(node)&{'matrix','rotation','translation','scale'};node['scale']=[1./Q]*3
 for mesh in g['meshes']:
  for pr in mesh['primitives']:
   attrs=pr['attributes'];target=34962
   pos=np.round(ar(attrs['POSITION'])*Q).astype('<i2');pa=np.pad(pos,((0,0),(0,1)));ns=np.round(np.clip(ar(attrs['NORMAL']),-1,1)*127).astype('i1');na=np.pad(ns,((0,0),(0,1)))
   data=[pa.view('u1').reshape(len(pa),-1),na.view('u1').reshape(len(pa),-1)];uv=ar(attrs['TEXCOORD_0']) if 'TEXCOORD_0'in attrs else None;compact=uv is not None and uv.min()>=0 and uv.max()<=1
   if uv is not None:uv=np.round(uv*65535).astype('<u2') if compact else uv.astype('<f4');data.append(uv.view('u1').reshape(len(uv),-1))
   # Preserve detached islands: duplicated vertex coordinates can only weld when the PBR normal and the UV also agree.
   record=np.ascontiguousarray(np.column_stack(data));_,keep,remap=np.unique(record.view(np.dtype((np.void,record.shape[1]))).ravel(),return_index=True,return_inverse=True)
   indices=remap[ar(pr['indices']).ravel()].reshape(-1,1);ik=5123 if len(keep)<=65535 else 5125
   pr['indices']=newar(indices.astype(types[ik]),ik,'SCALAR',1,34963);pr['attributes']={'POSITION':newar(pa[keep],5122,'VEC3',3,target,limits=True,stride=8),'NORMAL':newar(na[keep],5120,'VEC3',3,target,norm=True,stride=4)}
   if uv is not None:pr['attributes']['TEXCOORD_0']=newar(uv[keep],5123 if compact else 5126,'VEC2',2,target,norm=compact)
 covers={}
 if k=='capsule':
  for i,m in enumerate(mats):
   if m['name'].lower().startswith('final') or m['name']=='Main-Sticker':t=m['pbrMetallicRoughness']['baseColorTexture']['index'];covers[g['textures'][t]['source']]=i
 alpha={};normals=set()
 for m in mats:
  if 'normalTexture'in m:normals.add(g['textures'][m['normalTexture']['index']]['source'])
  t=(m.get('pbrMetallicRoughness',{}).get('baseColorTexture') or {}).get('index')
  if t is not None and m.get('alphaMode') in ['MASK','BLEND']:alpha[g['textures'][t]['source']]=True
 for i,im in enumerate(g.get('images',[])):
  bv=oldv[im['bufferView']];b=raw[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']];pic=Image.open(io.BytesIO(b));pic.load()
  dim=1024 if k=='shop' else 768 if k in ('vending','payphone') else 512
  if i in covers:pic=stamp((max(128,min(512,pic.width)),max(96,min(512,pic.height))),covers[i])
  pic.thumbnail((dim,dim),Image.Resampling.LANCZOS)
  needalpha=i in alpha and 'A'in pic.getbands() and pic.getchannel('A').getextrema()[0]<254;out=io.BytesIO()
  if needalpha:pic.convert('RGBA').save(out,format='PNG',optimize=True);im['mimeType']='image/png'
  else:pic.convert('RGB').save(out,format='JPEG',quality=92 if k=='shop' else 88 if i in normals else 86,subsampling=0 if i in normals else 2,optimize=True);im['mimeType']='image/jpeg'
  im['bufferView']=view(out.getvalue())
 g.update(accessors=newa,bufferViews=newv);g['buffers']=[{'byteLength':len(buf)}]
 while len(buf)%4:buf.append(0)
 js=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode()
 while len(js)%4:js+=b' '
 b=b'glTF'+struct.pack('<II',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf
 path=dst/(k+'.glb');path.write_bytes(b);print(k,len(b),Q,sum(newa[p['indices']]['count']//3 for mesh in g['meshes'] for p in mesh['primitives']),hashlib.sha256(b).hexdigest())
if __name__=='__main__':
 for k in sys.argv[1:]:pack(k)
