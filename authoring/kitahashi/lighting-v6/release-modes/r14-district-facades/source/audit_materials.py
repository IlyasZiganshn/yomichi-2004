from pathlib import Path
import gzip,struct,json,collections
import numpy as np
def glb(f):
 b=gzip.decompress(f.read_bytes());n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
def accessor(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];cs={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt=np.dtype(cs[a['componentType']]);off=v.get('byteOffset',0)+a.get('byteOffset',0);s=v.get('byteStride',dim*dt.itemsize);x=np.ndarray((a['count'],dim),dtype=dt,buffer=b,offset=off,strides=(s,dt.itemsize)).copy().astype(np.float64)
 if a.get('normalized'):x=x/np.iinfo(dt).max
 return x
root=Path('r13/imports');rows=[]
for f in sorted((root/'architecture').glob('*.gz'))+[root/'district/shop.glb.gz']:
 d,b=glb(f); mats=collections.defaultdict(lambda: {'tris':0,'area':0,'deg':0,'uvarea':0,'nuv':0,'normal':np.zeros(3)})
 for mesh in d['meshes']:
  for p in mesh['primitives']:
   a=p['attributes']; ps=accessor(d,b,a['POSITION']);idx=accessor(d,b,p['indices']).astype(np.int64).reshape(-1,3) if 'indices' in p else np.arange(len(ps)).reshape(-1,3)
   ts=ps[idx];cross=np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0]);area=np.linalg.norm(cross,axis=1)*.5;v=mats[p.get('material',-1)];v['tris']+=len(idx);v['area']+=area.sum(); v['normal']+=np.abs(cross).sum(axis=0)/2
   if 'TEXCOORD_0'in a:
    uv=accessor(d,b,a['TEXCOORD_0'])[idx]; u=uv[:,1]-uv[:,0];z=uv[:,2]-uv[:,0];uvarea=abs(u[:,0]*z[:,1]-u[:,1]*z[:,0])*.5;v['deg']+=area[uvarea<1e-10].sum();v['uvarea']+=uvarea.sum()
   else:v['deg']+=area.sum();v['nuv']+=len(idx)
 for i,m in enumerate(d.get('materials',[])):
  v=mats[i];p=m.get('pbrMetallicRoughness',{});maps={k:p.get(k) for k in ['baseColorTexture','metallicRoughnessTexture']}; maps.update({k:m.get(k) for k in ['normalTexture','occlusionTexture']})
  names={}
  for k,q in maps.items():
   if q:
    t=d['textures'][q['index']];im=d['images'][t.get('extensions',{}).get('EXT_texture_webp',{}).get('source',t.get('source'))];names[k]=[im.get('name'),im.get('uri'),im.get('extras',{}).get('yomichiRaster',{}).get('id')]
  rows.append({'file':f.name,'index':i,'name':m.get('name',''),'mode':m.get('alphaMode','OPAQUE'),'base':p.get('baseColorFactor',[1,1,1,1]),'metal':p.get('metallicFactor',1),'rough':p.get('roughnessFactor',1),'maps':names,'triangles':v['tris'],'area':round(v['area'],3),'degArea':round(v['deg'],3),'uvArea':round(v['uvarea'],3),'normal':v['normal'].round(2).tolist()})
Path('materials-audit.json').write_text(json.dumps(rows,indent=2))
for row in sorted(rows,key=lambda r:r['area'],reverse=True):
 if row['mode']=='OPAQUE' and row['area']>3 and ('baseColorTexture' not in row['maps'] or 'normalTexture' not in row['maps'] or row['degArea']>row['area']*.3):print(f"{row['file']:28s} {row['index']:2d} {row['name'][:42]:42s} area{row['area']:9.2f} deg{row['degArea']:8.2f} base{('Y' if 'baseColorTexture' in row['maps'] else '-')} norm{('Y' if 'normalTexture' in row['maps'] else '-')} rough{row['rough']:.2f} rgb{[round(x,2) for x in row['base'][:3]]}")
