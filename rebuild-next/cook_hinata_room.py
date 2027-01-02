#!/usr/bin/env python3
"""Exact interior surface replacement: public CC0 PBR scans and modeled period fittings.
No structural/collision edits, no reference photo, no old lighting. Deterministic GLB.
"""
import argparse,base64,gzip,hashlib,json,math,struct,urllib.request
from pathlib import Path
from collections import defaultdict
import numpy as np
from cook_hinata_appliances import SOURCE,NATIVE,key,require,sha
SCANS={
 'floor_tiles_08':{'scaleM':1.5,'author':'Rob Tuytel','map':{'Diffuse':'c618d589b732e22ae68d9a18af6baed551e1e736deb8d2039b2d8e7ffa320036','nor_gl':'93a800229fb4406d1206fd4eca7697459ea46bc5b811bb13fca274dab38c97aa','arm':'0ee65ff0ff6f4e1be2d739ef5127876407234ce72e77755c92901d67b45a8520'}},
 'white_plaster_02':{'scaleM':1.,'author':'Rob Tuytel','map':{'Diffuse':'a1ebbe091bd1ae93d2abd5de8d69f9003a8d0ee6532bcf9a87c2492c97051f23','nor_gl':'eb572ca3630d5bfde72e2601b1f02412da23ca005cd19384dced8690be4cb783','arm':'2bb1115821715dfd8bbd1c5a294a5bb43b97d5c46b1aa8aa8f744bcaf5eeeb10'}}}
EXPECTED=[27940,27941,27956,27957,27972,27973,27978,27979,27986,27987,*range(33312,33336)]
def surface_faces(street,native):
 require(sha(street)==SOURCE and sha(native)==NATIVE,'wrong source')
 targets={}
 for v,n,c,name,*_ in json.loads(gzip.decompress(street))['geo']:
  if not name.startswith('E3 Hinata laundry | '):continue
  obj=name.split(' | ')[1]
  if (obj=='laundry hall floor' and n[1]>.9) or (obj=='laundry hall ceiling' and n[1]<-.9) or (obj=='laundry hall left end' and n[2]>.9) or (obj=='laundry hall right end' and n[2]<-.9) or (obj=='laundry hall rear' and n[0]<-.9) or obj=='ceiling tubes':
   for idx in ((0,1,2),(0,2,3)):
    t=[v[j]for j in idx];k=key(t);require(k not in targets,'ambiguous');targets[k]=(obj,t,n)
 found={}
 for i in range(len(native)//84):
  k=key([struct.unpack_from('<3f',native,i*84+28*j)for j in range(3)])
  if k in targets:found[i]=targets.pop(k)
 require(not targets and sorted(found)==EXPECTED,'room exact source face mismatch');return found
def get_maps(cache):
 cache.mkdir(parents=True,exist_ok=True);out={}
 for asset,rec in SCANS.items():
  for role,hash0 in rec['map'].items():
   p=cache/f'{asset}-{role}.jpg';token='diff' if role=='Diffuse' else role
   u=f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_{token}_1k.jpg'
   if not p.exists():
    with urllib.request.urlopen(u,timeout=60) as r:p.write_bytes(r.read())
   data=p.read_bytes();require(sha(data)==hash0,'CC0 scan hash mismatch '+p.name);out[(asset,role)]=data
 return out
def m(name,c,r,metal=0):
 return dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=[*c,1],roughnessFactor=r,metallicFactor=metal))
class Room:
 def __init__(self):self.data=defaultdict(list)
 def tri(self,k,a,b,c,n=None,uv=None):
  p=np.array([a,b,c],float);v=np.cross(p[1]-p[0],p[2]-p[0]);require(np.linalg.norm(v)>1e-10,'degenerate room triangle')
  if n is not None and np.dot(v,n)<0:
   p=p[[0,2,1]];v=-v
   if uv is not None:uv=np.asarray(uv)[[0,2,1]]
  v=v/np.linalg.norm(v)
  if uv is None:
   ax=int(np.argmax(np.abs(v)));axes=((2,1),(0,2),(0,1))[ax];scale=1.5 if k==0 else 1.;uv=p[:,axes]/scale
   # UV frame positive determinant relative to normal for correct normal-map basis.
   if np.cross(p[1]-p[0],p[2]-p[0])[ax]<0:uv[:,0]*=-1
  for pp,t in zip(p,uv):self.data[k].append((*pp,*v,*t))
 def quad(self,k,a,b,c,d,n=None):
  self.tri(k,a,b,c,n);self.tri(k,a,c,d,n)
 def box(self,k,x0,x1,y0,y1,z0,z1):
  p=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
  for ids,n in [((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))]:self.quad(k,*(p[i] for i in ids),n)
 def pipe(self,k,a,b,r,segments=24,endcaps=True):
  a,b=np.array(a),np.array(b);d=b-a;d=d/np.linalg.norm(d);u=np.cross(d,[0,0,1] if abs(d[2])<.85 else [0,1,0]);u=u/np.linalg.norm(u);v=np.cross(d,u)
  for j in range(segments):
   t=2*np.pi*j/segments;s=2*np.pi*(j+1)/segments
   q=r*(u*np.cos(t)+v*np.sin(t));s=r*(u*np.cos(s)+v*np.sin(s))
   self.quad(k,a+q,a+s,b+s,b+q,q+s)
   if endcaps:self.tri(k,a,a+q,a+s,-d);self.tri(k,b,b+q,b+s,d)
 def build(self,faces):
  for _,(obj,t,n) in sorted(faces.items()):
   if obj=='ceiling tubes':continue
   self.tri(0 if obj=='laundry hall floor' else 1,*t,n)
  # Glued, physically modeled skirting and seam cover strips, constrained to existing solid walls.
  self.box(2,7.852,7.870,.145,.245,-9.935,-4.175)
  self.box(2,3.59,7.852,.145,.245,-9.935,-9.917)
  self.box(2,3.59,7.852,.145,.245,-4.193,-4.175)
  # Two c.2004 two-lamp fluorescent fittings in the original fixture locations.
  for z in (-7.99,-5.95):
   self.box(3,4.30,5.50,2.795,2.84,z-.095,z+.095)
   for zz in (z-.043,z+.043):
    self.pipe(4,(4.355,2.772,zz),(5.445,2.772,zz),.016,32,False)
    self.pipe(3,(4.322,2.772,zz),(4.355,2.772,zz),.017,24)
    self.pipe(3,(5.445,2.772,zz),(5.478,2.772,zz),.017,24)
   self.box(3,4.31,4.355,2.765,2.82,z-.078,z+.078)
   self.box(3,5.445,5.49,2.765,2.82,z-.078,z+.078)
  # Water and electrical distribution real conduit behind machines, never in walkable aisle.
  for y,k,r in [(1.24,5,.019),(1.35,6,.020),(1.50,3,.013)]:
   self.pipe(k,(6.61,y,-9.73),(6.61,y,-4.37),r,20)
  for z in (-9.205,-8.415,-7.625,-6.835,-6.065,-5.295,-4.575):
   self.pipe(5,(6.61,1.24,z),(6.50,.74,z),.013,16)
   self.pipe(6,(6.61,1.35,z+.13),(6.49,.78,z+.13),.014,16)
   self.box(3,6.57,6.65,1.47,1.55,z-.045,z+.045)
  # Rear-wall electrical riser and service panel, visibly installed rather than floating.
  self.pipe(3,(7.855,2.75,-6.15),(7.855,1.88,-6.15),.019,20)
  self.box(3,7.81,7.87,1.51,1.89,-6.34,-5.97)
  self.box(2,7.802,7.81,1.53,1.87,-6.32,-5.99)
  # Wall-mounted folding/price board in view above machines: physical frame,
  # off-white paper and original diagram/elements (no external image or brand).
  x0,x1=7.839,7.87;z0,z1=-8.02,-6.38;y0,y1=1.70,2.35
  self.box(3,x0,x1,y0,y1,z0,z1)
  # Original sign raster, oriented toward street: right on screen is +Z.
  a=(x0-.004,y1-.025,z0+.025);b=(x0-.004,y0+.025,z0+.025);c=(x0-.004,y0+.025,z1-.025);d=(x0-.004,y1-.025,z1-.025)
  self.tri(7,a,b,c,(-1,0,0),[(0,0),(0,1),(1,1)]);self.tri(7,a,c,d,(-1,0,0),[(0,0),(1,1),(1,0)])
  return self
def make_glb(room,maps):
 mats=[m('CC0 Floor Tiles 08, metric 1.5m',[1,1,1],1),m('CC0 White Plaster 02, metric 1m',[1,1,1],1),m('dark grey PVC trim',[.12,.14,.13],.68),m('warm white enamel fitting',[.79,.77,.71],.38),m('daylight fluorescent glass',[.74,.76,.70],.34),m('brass water line',[.52,.34,.13],.44,.86),m('galvanized line',[.49,.51,.53],.51,.8),m('original cream notice board',[.77,.74,.62],.84)]
 mats[4]['emissiveFactor']=[1,.96,.83];mats[4]['extensions']={'KHR_materials_emissive_strength':{'emissiveStrength':1.8}}
 d={'asset':{'version':'2.0','generator':'Yomichi original room asset cook'},'extensionsUsed':['KHR_materials_emissive_strength'],'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Hinata laundry room fitted surfaces'}],'meshes':[{'primitives':[]}],'materials':mats,'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]}
 buf=bytearray()
 def view(b,target=None):
  buf.extend(b'\0'*(-len(buf)%4));q={'buffer':0,'byteOffset':len(buf),'byteLength':len(b)}
  if target:q['target']=target
  i=len(d['bufferViews']);d['bufferViews'].append(q);buf.extend(b);return i
 def accessor(a,t):
  j=len(d['accessors']);d['accessors'].append(dict(bufferView=view(a.astype('<f4').tobytes(),34962),componentType=5126,count=len(a),type=t,min=a.min(0).tolist(),max=a.max(0).tolist()));return j
 for i,asset in enumerate(SCANS):
  for role in ('Diffuse','nor_gl','arm'):
   x=len(d['images']);d['images'].append({'name':asset+' '+role,'mimeType':'image/jpeg','bufferView':view(maps[asset,role])});ti=len(d['textures']);d['textures'].append({'source':x,'sampler':0})
   if role=='Diffuse':mats[i]['pbrMetallicRoughness']['baseColorTexture']={'index':ti}
   elif role=='nor_gl':mats[i]['normalTexture']={'index':ti,'scale':.75 if i==0 else .42}
   else:mats[i]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':ti};mats[i]['occlusionTexture']={'index':ti,'strength':1}
 notice=json.loads((Path(__file__).parent/'art/hinata-notice.json').read_text());raster=base64.b64decode(notice['jpegBase64'],validate=True);require(sha(raster)==notice['sha256'],'notice source mismatch')
 i=len(d['images']);d['images'].append({'name':'Original fictional Hinata notice','mimeType':'image/jpeg','bufferView':view(raster)});ti=len(d['textures']);d['textures'].append({'source':i,'sampler':0});mats[7]['pbrMetallicRoughness']['baseColorTexture']={'index':ti};mats[7]['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1]
 counts={}
 for k,vs in sorted(room.data.items()):
  a=np.array(vs,np.float32);p=a[:,:3];n=a[:,3:6];t=p.reshape(-1,3,3);c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);require(np.isfinite(a).all() and (np.linalg.norm(c,axis=1)>1e-11).all() and (np.einsum('ij,ij->i',c,n[::3])>0).all(),'float32 geometry')
  d['meshes'][0]['primitives'].append({'attributes':{'POSITION':accessor(p,'VEC3'),'NORMAL':accessor(n,'VEC3'),'TEXCOORD_0':accessor(a[:,6:],'VEC2')},'material':k,'mode':4});counts[mats[k]['name']]=len(a)//3
 d['buffers']=[{'byteLength':len(buf)}];j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=bytes(buf);b+=b'\0'*(-len(b)%4)
 return struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b,counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--street',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 native=gzip.decompress((a.root/'scene.bin.gz').read_bytes());faces=surface_faces(a.street.read_bytes(),native);require(not set(faces)&set(json.loads((a.root/'kosen-static-mask.json').read_text())['ids']),'mask overlap')
 raw,counts=make_glb(Room().build(faces),get_maps(a.cache));packed=gzip.compress(raw,mtime=0);a.out.mkdir(parents=True,exist_ok=True);(a.out/'hinata-room.glb.gz').write_bytes(packed)
 meta={'schema':'yomichi/hinata-room-candidate/1','authoringSourceSHA256':SOURCE,'nativeRawSHA256':NATIVE,'sourceCollisionSHA256':sha((a.root/'world.json').read_bytes()),'sourceFaceIDs':sorted(faces),'sourceFaces':len(faces),'glbSHA256':sha(raw),'packedSHA256':sha(packed),'packedBytes':len(packed),'triangles':sum(counts.values()),'materialTriangles':counts,'scans':SCANS,'license':'CC0, https://polyhaven.com/license','emitter':'Four original T8/T12-inspired tubes with 1.8 scene-linear emission; actual light transport pending fresh exact art optical bake, not calibrated lux claim','scope':'Exact replacement of interior-facing surfaces, actual original tubes, period service fittings; preserved structural outer faces and collision; no old GI'}
 (a.out/'hinata-room.json').write_text(json.dumps(meta,separators=(',',':'))+'\n');print(json.dumps(meta,indent=2))
if __name__=='__main__':main()
