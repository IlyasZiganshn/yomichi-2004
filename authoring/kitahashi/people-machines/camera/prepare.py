"""Bake oriented original component meshes; indexed UV/normal preserved by offline metric simplification.
Usage: python prepare.py <source GLB directory>. Run select.mjs once per source first.
"""
from geo import *
import copy,hashlib,sys,math,io,collections
from PIL import Image, ImageFile
ImageFile.MAXBLOCK=2*1024*1024
R=Path(__file__).resolve().parent;E=R/'export';E.mkdir(exist_ok=True);src=Path(sys.argv[1]);meta=json.loads((R/'source-index.json').read_text());out=[]
sha=lambda b:hashlib.sha256(b).hexdigest()
conf={'canon-ae1p':(90,0,.141,'x','Marc Sawyer documented RealityCapture scan. Canon museum 141 mm body width; original silver-and-black AE-1 Program, 1981.','https://global.canon/en/c-museum/product/film103.html'),'yashica-mat':(0,0,.148,'y','Original artist-modelled TLR. 148 mm height from Yashica MAT-124G instruction booklet.','https://cameramanuals.org/yashica_pdf/yashica_mat-124g_66.pdf'),'baby-pearl':(0,21.2,.103,'y','fujisan photogrammetry. Upright stored folding camera; 103 mm closed body long axis in this portrait stance. Recorded Japanese model launched 1934.','https://sts.kahaku.go.jp/sts/detail.php?no=103310371037'),'asahi-h2':(0,0,.143,'body','Source artist-modelled Asahi Pentax H2 in brown half-case; remove only unsupported loose ribbon and its fittings. 143 mm assumed period S2-family body width, not a vernier measurement.','https://www.pentax-slr.com/71760545.html'),'olympus-film':(180,0,.136,'x','Original photogrammetry of a period Olympus OM-system SLR with visible Zuiko Auto-S 50 mm f/1.8. Use 136 mm OM-family nominal body width; specific body suffix not identified.','https://www.om-digitalsolutions.com/en/product-history/om-1/')}
def pack(key):
 d=Doc(src/(key+'.glb'));g=d.g;ay,az,dim,axis,notes,ref=conf[key];a=math.radians(ay);b=math.radians(az);rot=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])@np.array([[math.cos(b),-math.sin(b),0],[math.sin(b),math.cos(b),0],[0,0,1]])
 rec=json.loads((R/'selection'/(key+'.json')).read_text());groups=collections.defaultdict(list);LL=[];HH=[];origFace=0;adaptFace=0;body=None
 for v in rec:
  i,pi=v['node'],v['primitive'];p=g['meshes'][g['nodes'][i]['mesh']]['primitives'][pi];a=p['attributes'];J=np.fromfile(R/'selection'/v['id'],dtype='<u4');K,inds=np.unique(J,return_inverse=True);P=d.attr(a['POSITION'])[K].astype('f8');mat=d.matrix(i);P=(P@mat[:3,:3].T+mat[:3,3])@rot.T;LL.append(P.min(0));HH.append(P.max(0));N=d.attr(a['NORMAL'])[K].astype('f8')@np.linalg.inv(mat[:3,:3])@rot.T;N/=np.linalg.norm(N,axis=1,keepdims=True).clip(1e-9);U=d.attr(a['TEXCOORD_0'])[K] if 'TEXCOORD_0'in a else np.zeros((len(K),2));I=inds.reshape(-1,3)
  if np.linalg.det(mat[:3,:3])<0:I=I[:,[0,2,1]].copy()
  if key=='asahi-h2'and g['nodes'][i]['name']=='Body_LP_Device_0':body=np.ptp(P,axis=0)[0]
  groups[p['material']].append([P,N,U,I]);origFace+=v['before'];adaptFace+=v['after']
 lo=np.min(LL,0);hi=np.max(HH,0);scale=dim/(body if axis=='body'else (hi-lo)[0 if axis=='x'else 1]);center=(hi+lo)*.5;center[1]=lo[1]
 V=[];AC=[];buf=bytearray();M=[];tex=[];im=[];mt={};tt={};ii={};pr=[]
 def view(bb,target=None,stride=None):
  buf.extend(b'\0'*(-len(buf)%4));v={'buffer':0,'byteOffset':len(buf),'byteLength':len(bb)};buf.extend(bb)
  if target:v['target']=target
  if stride:v['byteStride']=stride
  V.append(v);return len(V)-1
 def att(v,ct,ty,tar,normalized=False,bounds=False,stride=None):
  z={'bufferView':view(np.ascontiguousarray(v).tobytes(),tar,stride),'accessorHint':None,'componentType':ct,'count':len(v),'type':ty};del z['accessorHint'];
  if bounds:z.update(min=v[:,:3].min(0).tolist(),max=v[:,:3].max(0).tolist())
  if normalized:z['normalized']=True
  AC.append(z);return len(AC)-1
 def texture(v,kind):
  old=v['index']
  if old not in tt:
   t=copy.deepcopy(g['textures'][old]);oldI=t['source']
   if oldI not in ii:
    orig=d.im(oldI);pic=Image.open(io.BytesIO(orig));dim=512 if kind=='baseColorTexture' else 256;pic.thumbnail((dim,dim),Image.Resampling.LANCZOS);f=io.BytesIO();pic.convert('RGB').save(f,format='JPEG',quality=92 if kind=='baseColorTexture' else 93,subsampling=0,optimize=False);ii[oldI]=len(im);im.append({'bufferView':view(f.getvalue()),'mimeType':'image/jpeg','extras':{'sourceSHA256':sha(orig)}})
   t['source']=ii[oldI];tt[old]=len(tex);tex.append(t)
  v['index']=tt[old]
 Q=131072.
 for old,blocks in sorted(groups.items()):
  m=copy.deepcopy(g['materials'][old]);pbr=m.setdefault('pbrMetallicRoughness',{})
  if key=='canon-ae1p':m.pop('extensions',None);pbr.update(metallicFactor=.05,roughnessFactor=.73)
  if key in ('yashica-mat','baby-pearl'):m.pop('alphaMode',None)
  if key=='asahi-h2' and old==2:
   m.pop('extensions',None);pbr['roughnessFactor']=.13;pbr['metallicFactor']=.025
  if key=='olympus-film'and old in (0,3):
   # Original arbitrary purple layer behind lens/back plane is not an emissive surface.
   pbr['metallicFactor']=.12;pbr['roughnessFactor']=.19 if old==0 else .72;pbr['baseColorFactor']=[.033,.020,.045,1]if old==0 else[.025,.023,.021,1]
  if key=='olympus-film'and old==2:pbr['metallicFactor']=.015
  # Resolve all original source textures. SRGB colour, rough/metal and normal maps remain separate.
  for part in (pbr,m):
   for name,v in part.items():
    if name.endswith('Texture')and isinstance(v,dict)and 'index'in v:texture(v,name)
  mt[old]=len(M);M.append(m);P=np.concatenate([q[0]for q in blocks]);N=np.concatenate([q[1]for q in blocks]);U=np.concatenate([q[2]for q in blocks]);inds=[];cnt=0
  for q in blocks:inds.append(q[3]+cnt);cnt+=len(q[0])
  J=np.concatenate(inds).ravel();P=(P-center)*scale;po=np.pad(np.rint(P*Q).astype('<i2'),((0,0),(0,1)));nn=np.pad(np.rint(np.clip(N,-1,1)*127).astype('i1'),((0,0),(0,1)));A={'POSITION':att(po,5122,'VEC3',34962,bounds=True,stride=8),'NORMAL':att(nn,5120,'VEC3',34962,True,stride=4),'TEXCOORD_0':att(U.astype('<f4'),5126,'VEC2',34962)};pr.append({'attributes':A,'indices':att(J.astype('<u2'if cnt<65536 else'<u4'),5123 if cnt<65536 else 5125,'SCALAR',34963),'material':mt[old]})
 H={'asset':{'version':'2.0','generator':'Yomichi | licensed source display','extras':{'source':meta[key]['sourcePage'],'license':meta[key]['licenseURL'],'sourceSHA256':meta[key]['sha256']}},'extensionsUsed':['KHR_mesh_quantization'],'extensionsRequired':['KHR_mesh_quantization'],'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':key,'mesh':0,'scale':[1/Q]*3}],'meshes':[{'name':key,'primitives':pr}],'materials':M,'images':im,'textures':tex,'samplers':g.get('samplers',[]),'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(buf)}]};js=json.dumps(H,separators=(',',':')).encode();js+=b' '*(-len(js)%4);buf+=b'\0'*(-len(buf)%4);glb=b'glTF'+struct.pack('<II',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf;id='camera-'+key;(E/(id+'.glb')).write_bytes(glb);return dict(id=id,provenance=meta[key],originalTotal=meta[key]['triangles'],sourceSelected=origFace,triangles=adaptFace,bytes=len(glb),sha256=sha(glb),metricSize=(scale*(hi-lo)).round(6).tolist(),groundY=0,axis='Y up; frontage/lenses face local +Z',materialCount=len(M),notes=notes,periodAndScaleReference=ref)
for k in conf:
 o=pack(k);out.append(o);print(o['id'],o['triangles'],o['bytes'],o['metricSize'],flush=True)
(E/'camera-provenance.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
