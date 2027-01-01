#!/usr/bin/env python3
"""Exact R17 district-road geometry; material and verified metric UV refinement only."""
import sys,json,struct,gzip,hashlib,io
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,'../commerce-r16');from detail_inspect import read,tridata
ROOT=Path('../r17-light');BASE=ROOT/'imports/infra/district-road.glb.gz'
OUT=Path('out');OUT.mkdir(exist_ok=True);MAP=OUT/'maps';MAP.mkdir(exist_ok=True)
raw=gzip.decompress(BASE.read_bytes());L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);data=bytearray(raw[28+L:]);orig=bytes(data)
maps={}
def sha(x):return hashlib.sha256(x).hexdigest()
def srgb(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def img(x):return Image.open(x).convert('RGB')
def save(name,a):
 if not isinstance(a,Image.Image):a=Image.fromarray(np.uint8(np.clip(a,0,1)*255+.5))
 z=io.BytesIO();a.save(z,'JPEG',quality=96,optimize=True,subsampling=0);b=z.getvalue();h=sha(b);(MAP/(h+'.jpg')).write_bytes(b)
 im=dict(name=name,uri='../facade-model-maps/'+h+'.jpg',mimeType='image/jpeg',extras={'yomichiRaster':{'id':h,'refs':{}}})
 i=len(j['images']);j['images'].append(im);t=len(j['textures']);j['textures'].append(dict(source=i,sampler=0));maps[name]={'file':h+'.jpg','dims':a.size,'image':i,'texture':t};return t
def resize_normal(a):
 # Area resample full vector then renormalize, exactly preserve physical direction.
 n=np.array(a,float)/255*2-1
 q=np.stack([np.array(Image.fromarray(n[:,:,c].astype(np.float32),'F').resize((1024,1024),Image.Resampling.BOX),float) for c in range(3)],2)
 q/=np.maximum(1e-9,np.linalg.norm(q,axis=2,keepdims=True));return q*.5+.5
def native(id):
 root=ROOT/'materials/road';a=img(root/f'surface{id}-color.webp');p=np.asarray(img(root/f'surface{id}-nrough.webp'),float)/255.
 xy=p[:,:,:2]*2-1;zz=np.sqrt(np.clip(1-np.sum(xy*xy,2),1e-6,1));n=np.dstack((xy,zz));n/=np.maximum(1e-8,np.linalg.norm(n,axis=2,keepdims=True))
 mr=np.dstack((np.ones_like(p[:,:,2]),p[:,:,2],np.zeros_like(p[:,:,2])))
 name=['Poly Haven asphalt_04 metric aged aggregate','Poly Haven asphalt_02 metric reinstatement'][id]
 return [save(name+' diffuse',a),save(name+' normal GL',n*.5+.5),save(name+' dielectric roughness',mr)],np.array(a,float)/255,n,mr
def concrete(id):
 root=Path('scans');al=img(root/f'{id}_diff_2k.jpg').resize((1024,1024),Image.Resampling.BOX);N=resize_normal(img(root/f'{id}_nor_gl_2k.jpg'));arm=np.array(img(root/f'{id}_arm_2k.jpg').resize((1024,1024),Image.Resampling.BOX),float)/255.;arm[:,:,2]=0
 return [save('Poly Haven '+id+' metric diffuse',al),save('Poly Haven '+id+' metric normal GL',N),save('Poly Haven '+id+' dielectric roughness',arm)],np.asarray(al,float)/255,N*2-1,arm
assets={0:native(0),2:native(1),1:concrete('brushed_concrete_2'),3:concrete('gravel_concrete_04')}
# Calibrate against legacy effective diffuse reflectance; no screen tint. A
# gently aged asphalt base around .064-.073 (linear) and repairs 10% darker.
factor={0:[.26,.26,.26],2:[.49,.49,.49],1:[.82,.86,.95],3:[.81,.88,.94]}
normal={0:.80,2:.78,1:.82,3:.78}
repeat={0:4.0,2:3.0,1:2.5,3:2.0}
for mi,asset in assets.items():
 t=asset[0];m=j['materials'][mi];p=m['pbrMetallicRoughness'];p.update(baseColorFactor=[*factor[mi],1],metallicFactor=0,roughnessFactor=1,baseColorTexture={'index':t[0]},metallicRoughnessTexture={'index':t[2]});m['normalTexture']={'index':t[1],'scale':normal[mi]}
def append_uv(uv):
 a=np.ascontiguousarray(uv,dtype='<f4');data.extend(b'\0'*((-len(data))%4));off=len(data);b=a.tobytes();data.extend(b);i=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=len(b),target=34962));ai=len(j['accessors']);j['accessors'].append(dict(bufferView=i,componentType=5126,count=len(a),type='VEC2',min=a.min(0).tolist(),max=a.max(0).tolist()));return ai
def uvmetric(v,n,s,offset):
 # Author separately indexed face charts: top and bottom horizontal, and
 # vertical box returns. Metric world metres; no giant flattened sidewall UV.
 axis=np.argmax(abs(n),axis=1);uv=np.zeros((len(v),2),float)
 for k,axes in [(0,(2,1)),(1,(0,2)),(2,(0,1))]:
  sel=axis==k;uv[sel,0]=v[sel,axes[0]]/s;uv[sel,1]=-v[sel,axes[1]]/s
 uv+=offset
 return uv
receipt={}
for i,p in enumerate(j['meshes'][0]['primitives']):
 mi=p['material']
 if mi not in assets:continue
 v,ix,t,n,A=tridata(j,orig,p);uvold=read(j,orig,p['attributes']['TEXCOORD_0']);N=read(j,orig,p['attributes']['NORMAL']);assert np.all(np.argmax(abs(N[ix]),axis=2)==np.argmax(abs(n),axis=1)[:,None])
 offset={0:(.17,.56),2:(.43,.24),1:(.37,.16),3:(.21,.83)}[mi];uv=uvmetric(v,N,repeat[mi],offset);p['attributes']['TEXCOORD_0']=append_uv(uv)
 def measure(U):
  E=U[ix].astype(float);D=E[:,1:,:]-E[:,0:1,:];P=t[:,1:,:]-t[:,0:1,:];det=np.linalg.det(D);assert np.min(abs(det))>1e-9
  S=np.linalg.svd(np.linalg.solve(D,P),compute_uv=False)
  return dict(uvSingularMetersMin=S.min(0).tolist(),uvSingularMetersMax=S.max(0).tolist(),uvSingularMetersMedian=np.median(S,0).tolist(),degenerateUV=int(np.sum(abs(det)<1e-10)))
 a=assets[mi];receipt[str(i)]={'material':j['materials'][mi]['name'],'retainedTriangles':len(t),'oldUV':measure(uvold),'newUV':measure(uv.astype('<f4')),'authoredScanMetres':repeat[mi],'effectiveBaseLinearMean':(srgb(a[1]).mean((0,1))*np.array(factor[mi])).tolist(),'effectiveNormalXYStd':(a[2][:,:,:2].std((0,1))*normal[mi]).tolist(),'roughnessMean':a[3][:,:,1].mean().item()}
j['buffers'][0]['byteLength']=len(data);data.extend(b'\0'*((-len(data))%4));J=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();J+=b' '*((-len(J))%4)
raw=struct.pack('<4sII',b'glTF',2,28+len(J)+len(data))+struct.pack('<I4s',len(J),b'JSON')+J+struct.pack('<I4s',len(data),b'BIN\0')+data
(OUT/'district-road.glb').write_bytes(raw);gz=gzip.compress(raw,9,mtime=0);(OUT/'district-road.glb.gz').write_bytes(gz)
receipt={'inputGzipSHA256':sha(BASE.read_bytes()),'rawSHA256':sha(raw),'gzipSHA256':sha(gz),'gzipBytes':len(gz),'mapCount':len(maps),'maps':maps,'primitives':receipt}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt,indent=2))
