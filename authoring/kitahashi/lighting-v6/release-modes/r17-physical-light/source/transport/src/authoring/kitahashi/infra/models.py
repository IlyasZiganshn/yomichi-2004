"""Build web-ready, Y-up static assets from freely licensed Japanese source kits.
Source positions/normals/UVs are preserved. Only selected complete assemblies are
used; submeshes sharing one material are joined offline, not individually drawn.
The source originals can be downloaded with source-lock.json (SHA-256 verified).
"""
import json, struct, math, io, hashlib, copy, sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFile
ImageFile.MAXBLOCK=32*1024*1024
P=pathlib.Path;HERE=P(__file__).resolve().parent
class GLB:
 def __init__(self):
  self.data=bytearray(); self.d={'asset':{'version':'2.0','generator':'Yomichi municipal kit adapter'},'buffers':[{}],'bufferViews':[],'accessors':[],'materials':[],'textures':[],'images':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'nodes':[],'meshes':[],'scenes':[{'nodes':[0]}],'scene':0}
 def segment(self,b):
  while len(self.data)%4:self.data.append(0)
  self.d['bufferViews'].append({'buffer':0,'byteOffset':len(self.data),'byteLength':len(b)});self.data.extend(b);return len(self.d['bufferViews'])-1
 def acc(self,a,isidx=False):
  if isidx:a=a.astype('<u4' if a.max()>=65535 else '<u2');typ=5125 if a.dtype.itemsize==4 else 5123;size='SCALAR'
  else:a=np.array(a,dtype='<f4');typ=5126;size='VEC'+str(a.shape[1])
  view=self.segment(a.tobytes()); item={'bufferView':view,'componentType':typ,'count':len(a),'type':size}
  if not isidx:item.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  self.d['accessors'].append(item);return len(self.d['accessors'])-1
 def tex(self,image,mime,name):
  self.d['images'].append({'bufferView':self.segment(image),'name':name,'mimeType':mime});self.d['textures'].append({'source':len(self.d['images'])-1,'sampler':0});return len(self.d['textures'])-1
 def prim(self,group,mat):
  k=next(iter(group));n=len(group[k]);indices=[];offset=0
  for i in range(n):
   indices.append(np.asarray(group['idx'][i],dtype=np.uint32)+offset);offset+=len(group['POSITION'][i])
  return {'attributes':{k:self.acc(np.concatenate(v,axis=0))for k,v in group.items()if k!='idx'},'indices':self.acc(np.concatenate(indices),True),'material':mat}
 def write(self,out,prims):
  self.d['nodes']=[{'mesh':0,'name':out.stem}];self.d['meshes']=[{'name':out.stem,'primitives':prims}];self.d['buffers'][0]['byteLength']=len(self.data);whilepad=(-len(self.data))%4;self.data+=b'\0'*whilepad
  js=json.dumps(self.d,ensure_ascii=False,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(self.data),len(js),0x4e4f534a)+js+struct.pack('<II',len(self.data),0x004e4942)+self.data)
def texture(im,maxsize=768,alpha=False,quality=90):
 im.thumbnail((maxsize,maxsize),Image.Resampling.LANCZOS);buf=io.BytesIO()
 if alpha and ('A' in im.getbands() and im.getchannel('A').getextrema()[0]<249):im.save(buf,'PNG',optimize=True);return buf.getvalue(),'image/png'
 im.convert('RGB').save(buf,'JPEG',quality=quality,optimize=True,subsampling=0);return buf.getvalue(),'image/jpeg'
def font(sz,bold=False):
 p='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc'
 return ImageFont.truetype(p,sz,index=0)
def graphic(typ):
 if typ=='gate':
  im=Image.new('RGB',(1240,330),'#244942');d=ImageDraw.Draw(im);d.rectangle((18,18,1220,308),outline='#a29c77',width=4)
  d.text((620,133),'北橋商店街',font=font(162,True),anchor='mm',fill='#ede5cb');d.text((620,256),'KITAHASHI  ·  SHŌTENGAI',font=font(31,True),anchor='mm',fill='#d3c89f');return im
 im=Image.new('RGB',(1024,800),'#d6d1b9');d=ImageDraw.Draw(im);d.rectangle((0,0,1024,96),fill='#234c46');d.text((32,44),'北橋・秋通り　街区案内',font=font(42,True),anchor='lm',fill='#ece9d9');d.text((988,52),'2004',font=font(28),anchor='rm',fill='#e3c991')
 def pt(x,z):return (int(210+(x+2)*10),int(160+(z+61)*6))
 roads=[[(0,24),(60,24)],[(0,24),(0,-36),(3,-44),(2,-56),(0,-62),(-8,-63),(-13,-60),(-13,-44),(-10,-39),(0,-39)]]
 for path in roads:
  pp=[pt(*v)for v in path];d.line(pp, fill='#878878',width=17);d.line(pp,fill='#f0ead1',width=13)
 garden_path=HERE.parent/'courtyard/contact-samples.json'
 if garden_path.is_file():
  gp=json.loads(garden_path.read_text());gg=[pt(gp[0][0],24)]+[pt(x,z) for x,z,r in gp]+[pt(gp[-1][0],24)];d.line(gg,fill='#667d4d',width=11);d.line(gg,fill='#c3d29c',width=6);a,b=pt(20.2,8.75);d.text((a+25,b-17),'花の庭',font=font(18,True),fill='#455d3c')
  a,b=pt(57.16,20.95);d.rectangle((a-4,b-4,a+4,b+4),fill='#607566');d.text((a-40,b-29),'旧商家',font=font(18),fill='#3a453f')
 for o in [-2,2]:d.line([pt(-17,-29+o*.28),pt(62,-29+o*.28)],fill='#5c6360',width=2)
 for x in range(-16,61,2):d.line([pt(x,-29.65),pt(x,-28.35)],fill='#626763',width=2)
 for x,z,jp,where in [(2,7,'星野写真館',(10,-22)),(-4,-2,'菊屋',(-64,-6)),(-3,-63,'小松青果',(2,-27)),(-16,-60,'自転車店',(-47,14)),(32,21,'北橋商店街',(5,-30))]:
  a,b=pt(x,z);d.rectangle([a-4,b-4,a+4,b+4],fill='#607566');d.text((a+where[0],b+where[1]),jp,font=font(18),fill='#3a453f')
 a,b=pt(13.3,22.2);d.ellipse((a-7,b-7,a+7,b+7),fill='#b54832');d.text((a,b+14),'現在地',font=font(19,True),fill='#923d31')
 d.rectangle((32,723,990,726),fill='#778273');d.text((32,752),'秋通り自治会　　平成十六年八月',font=font(21),fill='#495b4d')
 return im
def readglb(f):
 b=f.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),memoryview(b)[28+n:]
def av(j,b,idx):
 a=j['accessors'][idx];v=j['bufferViews'][a['bufferView']];t={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']];dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt=np.dtype(t);off=v.get('byteOffset',0)+a.get('byteOffset',0);ar=np.ndarray((a['count'],dim),dtype=dt,buffer=b,offset=off,strides=(v.get('byteStride',dim*dt.itemsize),dt.itemsize))
 return ar if not a.get('normalized') else np.maximum(ar.astype(float)/np.iinfo(dt).max,-1)
def adapt(src,out,prefix,pivot=None,maxtex=768,replaceart=None,adjust=None):
 j,b=readglb(src);o=GLB();cache={};mids={};grp={};bounds=[]
 for node in j['nodes']:
  if not node['name'].startswith(prefix):continue
  assert not any(k in node for k in ['matrix','scale','children'])
  from scipy.spatial.transform import Rotation
  rm=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix();tr=np.array(node.get('translation',[0,0,0]))
  if adjust:rm,tr=adjust(node,rm,tr)
  for pr in j['meshes'][node['mesh']]['primitives']:
   attrs={k:av(j,b,i) for k,i in pr['attributes'].items() if k in ['POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','COLOR_0','TANGENT']};attrs['POSITION']=attrs['POSITION']@rm.T+tr
   if 'NORMAL'in attrs:attrs['NORMAL']=attrs['NORMAL']@rm.T
   if 'TANGENT'in attrs:attrs['TANGENT']=np.column_stack((attrs['TANGENT'][:,:3]@rm.T,attrs['TANGENT'][:,3]))
   bounds.extend([attrs['POSITION'].min(0),attrs['POSITION'].max(0)])
   attrs['idx']=av(j,b,pr['indices']).reshape(-1);g=grp.setdefault(pr['material'],{}); 
   for k,v in attrs.items():g.setdefault(k,[]).append(v)
 q=np.array(bounds);lo=q.min(0);hi=q.max(0);pivot=np.array(pivot if pivot is not None else [(lo[0]+hi[0])/2,lo[1],(lo[2]+hi[2])/2])
 prims=[]
 for mid,g in grp.items():
  m=copy.deepcopy(j['materials'][mid]);m.pop('extras',None);m.pop('extensions',None);m.pop('emissiveTexture',None);m.pop('emissiveFactor',None)
  def texs(d):
   for k,s in d.items():
    if isinstance(s,dict):
     if k.endswith('Texture') and 'index' in s:
      oi=j['textures'][s['index']]['source'];art=replaceart if ('Artwork' in m['name'] or 'Map_Art' in m['name']) and k=='baseColorTexture' else None
      key=(oi,art)
      if key not in cache:
       im=j['images'][oi];v=j['bufferViews'][im['bufferView']];off=v.get('byteOffset',0);img=graphic(art) if art else Image.open(io.BytesIO(b[off:off+v['byteLength']])).copy();data,mime=texture(img,max(1024,maxtex)if art else maxtex,m.get('alphaMode','OPAQUE')!='OPAQUE');cache[key]=o.tex(data,mime,im.get('name','') if not art else art)
      s['index']=cache[key]
     else:texs(s)
  texs(m);mids[mid]=len(o.d['materials']);o.d['materials'].append(m)
  g['POSITION']=[a-pivot for a in g['POSITION']];prims.append(o.prim(g,mids[mid]))
 o.write(out,prims);print(out.name,'draws',len(prims),'KiB',out.stat().st_size//1024,'bounds',np.around([lo-pivot,hi-pivot],3).tolist());return {'min':(lo-pivot).tolist(),'max':(hi-pivot).tolist()}
ASSETS=[('kitahashi-gate','tokyo-shotengai-arcade-kit','AGT_',None,768,'gate'),('arcade-entry','tokyo-shotengai-arcade-kit','AEN_',None,512,None),('arcade-span','tokyo-shotengai-arcade-kit','ASP_',None,512,None),('suzuran-light','town-shotengai-decorative-streetlight','SZ_',[-2.5,0,0],512,None),('banner-light','town-shotengai-decorative-streetlight','BN_',[2.5,0,0],512,None),('kitahashi-map','town-area-wayfinding-map-board','AMB_',None,768,'map'),('block-wall','town-concrete-block-wall-kit','BWD6L_',None,512,None),('vent-wall','town-concrete-block-wall-kit','BWB6_',None,512,None)]
if __name__=='__main__':
 src,out=map(P,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True);meta={}
 for name,folder,prefix,pivot,texsize,art in ASSETS:meta[name]=adapt(src/folder/'glb.glb',out/(name+'.glb'),prefix,pivot,texsize,art)
 (out/'bounds.json').write_text(json.dumps(meta,indent=2))
