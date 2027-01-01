#!/usr/bin/env python3
"""R16 Aki architecture repair. Preserves all measured source prim/accessors except machiya's unbound walls/openings and UV repair. Shared CC0 scans copied from verified R15 GLBs; signs original (Noto CJK OFL font)."""
from components import GLB,root
import numpy as np,math,struct,gzip,json,pathlib,copy,hashlib,io
from PIL import Image,ImageFont,ImageDraw
OUT=pathlib.Path(__file__).parent/'out';OUT.mkdir(exist_ok=True)
ref=GLB(root/'kyoto-south-r15.glb.gz').j
MATERIALS={
 'plaster':('Measured Kyoto physical | front lime plaster',[.91,.87,.78,1],0,.88,1.5),
 'darkwood':('Measured Kyoto physical | dark timber structural',[.31,.23,.16,1],0,.82,1.1),
 'cedar':('Measured Kyoto physical | front weathered cedar',[.69,.61,.49,1],0,.84,1.1),
 'brownwood':('Measured Kyoto physical | front aged timber',[.60,.44,.31,1],0,.79,1.1),
 'roof':('Measured Kyoto physical | ceramic kawara',[.62,.66,.71,1],0,.68,3),
 'steel':('Measured Kyoto physical | aged sheet steel',[.50,.49,.46,1],.72,.64,2.7),
 'pipe':('Measured Kyoto physical | front metal trim',[.23,.21,.18,1],0,.70,2.7),
 'greenpipe':('Measured Kyoto physical | front metal trim',[.35,.43,.39,1],0,.76,2.7),
 'bronze':('Measured Kyoto physical | window aged bronze',[.45,.36,.28,1],.55,.5,2.7),
 'aluminium':('Measured Kyoto physical | old aluminium sash',[.72,.74,.73,1],.72,.36,2.7),
 'linen':('Measured Kyoto physical | window off-white sheer fabric',[.95,.93,.87,1],0,.84,.30),
 'greyfabric':('Measured Kyoto physical | window grey sheer fabric',[.70,.76,.76,1],0,.88,.30),
 'concrete':('Measured Kyoto physical | front cement plinth',[.7,.69,.65,1],0,.87,1.0),
 'glass':(None,[.80,.88,.91,.16],0,.12,1),
 'dark':(None,[.07,.06,.052,1],0,.82,1),
 'black':(None,[.018,.021,.022,1],0,.9,1),
 'porcelain':(None,[.86,.84,.73,1],0,.49,1),
 'rubber':(None,[.035,.035,.032,1],0,.93,1)}

class Writer:
 def __init__(self,name):
  self.name=name;self.src=GLB(root/(name+'.glb.gz'));self.j=copy.deepcopy(self.src.j);self.b=bytearray(self.src.b);self.mat={};self.parts={};self.changed=[];self.detail={};self.tally={};self.original_prims=len(self.j['meshes'][0]['primitives']);self.original_bytes=len(self.b)
 def addview(self,arr,target=None):
  while len(self.b)%4:self.b.append(0)
  data=arr if isinstance(arr,bytes) else arr.tobytes(order='C');v={'buffer':0,'byteOffset':len(self.b),'byteLength':len(data)};self.b.extend(data)
  if target:v['target']=target
  self.j['bufferViews'].append(v);return len(self.j['bufferViews'])-1
 def accessor(self,arr,typ,target,ct=5126):
  arr=np.array(arr,dtype={5126:'<f4',5125:'<u4'}[ct]);v=self.addview(arr,target);a={'bufferView':v,'componentType':ct,'type':typ,'count':len(arr)}
  if typ=='VEC3' and target==34962:a.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
  self.j['accessors'].append(a);return len(self.j['accessors'])-1
 def copytex(self,idx):
  tx=copy.deepcopy(ref['textures'][idx]);im=copy.deepcopy(ref['images'][tx['source']]);uri=im['uri'];ims=self.j.setdefault('images',[])
  found=next((i for i,a in enumerate(ims) if a.get('uri')==uri),None)
  if found is None:found=len(ims);ims.append(im)
  sam=copy.deepcopy(ref['samplers'][tx['sampler']]);sams=self.j.setdefault('samplers',[])
  if sam not in sams:sams.append(sam)
  tx['sampler']=sams.index(sam);tx['source']=found
  tex=self.j.setdefault('textures',[])
  if tx not in tex:tex.append(tx)
  return tex.index(tx)
 def material(self,key):
  if key in self.mat:return self.mat[key]
  source,c,metal,rough,scale=MATERIALS[key];m={'name':'R16 Aki | '+key,'pbrMetallicRoughness':{'baseColorFactor':c,'metallicFactor':metal,'roughnessFactor':rough}}
  if source:
   original=next(a for a in ref['materials'] if a['name']==source);p=original['pbrMetallicRoughness']
   for k in ['baseColorTexture','metallicRoughnessTexture']:
    if k in p:m['pbrMetallicRoughness'][k]={'index':self.copytex(p[k]['index'])}
   if 'normalTexture' in original:m['normalTexture']={'index':self.copytex(original['normalTexture']['index']),'scale':original['normalTexture'].get('scale',1)*.8}
  if key=='glass':m.update(alphaMode='BLEND',doubleSided=True)
  self.j['materials'].append(m);self.mat[key]=len(self.j['materials'])-1;return self.mat[key]
 def signmat(self,key,text,sub,bg,fg,w,h):
  W=1024;H=max(128,round(W*h/w));im=Image.new('RGB',(W,H),bg);draw=ImageDraw.Draw(im);fonts='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc';sz=round(H*.49 if sub else H*.60);font=ImageFont.truetype(fonts,sz,index=0)
  while draw.textbbox((0,0),text,font=font)[2]>W*.88:sz-=2;font=ImageFont.truetype(fonts,sz,index=0)
  draw.rounded_rectangle((10,10,W-10,H-10),radius=6,outline=fg,width=5)
  draw.text((W/2,H*.39 if sub else H*.50),text,font=font,fill=fg,anchor='mm')
  if sub:
   f2=ImageFont.truetype(fonts,round(H*.17),index=0);draw.text((W/2,H*.76),sub,font=f2,fill=fg,anchor='mm')
  buf=io.BytesIO();im.save(buf,format='PNG',optimize=True);raw=buf.getvalue();i=len(self.j.setdefault('images',[]));self.j['images'].append({'name':'Original '+key+' lettering','mimeType':'image/png','bufferView':self.addview(raw)});si=len(self.j.setdefault('samplers',[]));self.j['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071});t=len(self.j.setdefault('textures',[]));self.j['textures'].append({'source':i,'sampler':si});mi=len(self.j['materials']);self.j['materials'].append({'name':'R16 Aki | original '+key+' signage','pbrMetallicRoughness':{'baseColorTexture':{'index':t},'baseColorFactor':[1,1,1,1],'roughnessFactor':.72,'metallicFactor':0}});self.mat[key]=mi;return mi
 def tri(self,key,pts,normal=None,uv=None):
  p=np.array(pts,float);nn=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(nn)
  if l<1e-10:raise ValueError((key,pts,'degenerate'))
  nn/=l
  if normal is not None:
   n=np.array(normal,float);n/=np.linalg.norm(n)
   if np.dot(nn,n)<0:p=p[[0,2,1]];uv=np.array(uv)[[0,2,1]] if uv is not None else None;nn=-nn
  if uv is None:
   scale=MATERIALS[key][-1];axis=np.argmax(np.abs(nn));a,b=((2,1),(0,2),(0,1))[axis];U=p[:,[a,b]]/scale;U[:,1]*=-1
  else:U=np.array(uv,float)
  det=np.linalg.det(np.stack([U[1]-U[0],U[2]-U[0]]));
  if abs(det)<=1e-11:raise ValueError((key,pts,'UV degenerate',det))
  # Tangents from exact uv Jacobian, perpendicular to flat normal.
  duv1=U[1]-U[0];duv2=U[2]-U[0];T=((p[1]-p[0])*duv2[1]-(p[2]-p[0])*duv1[1])/det;B=((p[2]-p[0])*duv1[0]-(p[1]-p[0])*duv2[0])/det;T/=np.linalg.norm(T);hand=1 if np.dot(np.cross(nn,T),B)>=0 else -1
  part=self.parts.setdefault(key,[]);part.append((p,np.tile(nn,(3,1)),U,np.tile([*T,hand],(3,1))))
 def quad(self,key,pts,normal=None,uv=None):
  u=np.array(uv) if uv is not None else None;self.tri(key,[pts[i] for i in (0,1,2)],normal,None if u is None else u[[0,1,2]]);self.tri(key,[pts[i] for i in (0,2,3)],normal,None if u is None else u[[0,2,3]])
 def box(self,key,lo,hi,omit=()):
  x,y,z=lo;X,Y,Z=hi
  if min(X-x,Y-y,Z-z)<1e-5:raise ValueError(('box',lo,hi))
  p=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
  for axis,idx,n in [('back',(0,3,2,1),(0,0,-1)),('front',(4,5,6,7),(0,0,1)),('left',(0,4,7,3),(-1,0,0)),('right',(1,2,6,5),(1,0,0)),('bottom',(0,1,5,4),(0,-1,0)),('top',(3,7,6,2),(0,1,0))]:
   if axis not in omit:self.quad(key,[p[i] for i in idx],n)
 def pipe(self,key,points,r=.034,segments=12):
  # Swept cylindrical elbow, non-overlapping rings, continuous surface. Ends open into drain/gutter.
  P=np.array(points,float);rings=[];tans=[]
  for i,p in enumerate(P):
   t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]);t/=np.linalg.norm(t);tans.append(t);a=np.cross(t,[1,0,0]);
   if np.linalg.norm(a)<.1:a=np.cross(t,[0,0,1]);
   a/=np.linalg.norm(a);b=np.cross(t,a);ring=np.array([p+r*(a*math.cos(k*2*math.pi/segments)+b*math.sin(k*2*math.pi/segments)) for k in range(segments)]);rings.append(ring)
  for i in range(len(P)-1):
   for k in range(segments):
    n=(rings[i][k]+rings[i][(k+1)%segments])/2-P[i];a,b,c,d=(rings[i][k],rings[i+1][k],rings[i+1][(k+1)%segments],rings[i][(k+1)%segments]);self.quad(key,[a,b,c,d],n)
 def fac(self,axis,sign,u,y,w):return (w,y,u) if axis==0 else (u,y,w)
 def facebox(self,key,axis,sign,u0,u1,y0,y1,w0,w1,omit=()):
  a=self.fac(axis,sign,u0,y0,w0);b=self.fac(axis,sign,u1,y1,w1);self.box(key,tuple(np.minimum(a,b)),tuple(np.maximum(a,b)),omit)
 def window_hood(self,axis,sign,u0,u1,y,wall,depth=.15,key='steel'):
  # Sloped drip hood: thin folded metal panel, 5cm downturn at outward edge, folded side caps.
  n=sign;w1=wall+n*depth;w0=wall-n*.008;f=lambda u,v,w:self.fac(axis,sign,u,v,w)
  p=[f(u0,y+.045,w0),f(u1,y+.045,w0),f(u1,y,w1),f(u0,y,w1)];self.quad(key,p,(0,1,0));q=[f(u0,y-.025,w1),f(u1,y-.025,w1),p[2],p[3]];self.quad(key,q,(sign,0,0) if axis==0 else (0,0,sign))
  self.tri(key,[p[0],p[3],q[0]],(-1,0,0) if axis==2 else (0,0,-1));self.tri(key,[p[2],p[1],q[1]],(1,0,0) if axis==2 else (0,0,1))
 def drip_sill(self,axis,sign,u0,u1,y,wall,depth=.05,key='brownwood'):
  self.facebox(key,axis,sign,u0,u1,y-.035,y,wall-sign*.012,wall+sign*depth)
 def wall_shell(self,axis,sign,u0,u1,y0,y1,w,depth,holes,key):
  """Real open wall with outside and inside planes and reveal returns. No painted black rectangles."""
  inner=w-sign*depth;U=sorted(set([u0,u1]+[v for h in holes for v in h[:2]]));Y=sorted(set([y0,y1]+[v for h in holes for v in h[2:4]]));f=lambda u,y,w:self.fac(axis,sign,u,y,w);N=(sign,0,0) if axis==0 else (0,0,sign)
  for a,b in zip(U,U[1:]):
   for c,d in zip(Y,Y[1:]):
    if any(h[0]<(a+b)/2<h[1] and h[2]<(c+d)/2<h[3] for h in holes):continue
    self.quad(key,[f(a,c,w),f(b,c,w),f(b,d,w),f(a,d,w)],N);self.quad('darkwood',[f(a,c,inner),f(b,c,inner),f(b,d,inner),f(a,d,inner)],tuple(-x for x in N))
  for a,b,c,d in holes:
   self.quad('brownwood',[f(a,c,w),f(a,d,w),f(a,d,inner),f(a,c,inner)]);self.quad('brownwood',[f(b,c,w),f(b,d,w),f(b,d,inner),f(b,c,inner)]);self.quad('brownwood',[f(a,d,w),f(b,d,w),f(b,d,inner),f(a,d,inner)]);self.quad('brownwood',[f(a,c,w),f(b,c,w),f(b,c,inner),f(a,c,inner)])
 def window(self,axis,sign,h,w,style='lattice',tint='linen'):
  a,b,c,d=h;a+=.0016;b-=.0017;c+=.0018;d-=.0019;f=lambda u,y,r:self.fac(axis,sign,u,y,r);z=w-sign*.055;inside=w-sign*.145;trim=.055
  # frame mounted into actual carved opening; perimeter members don't overlap.
  for x0,x1,y0,y1 in [(a,a+trim,c,d),(b-trim,b,c,d),(a+trim,b-trim,c,c+trim),(a+trim,b-trim,d-trim,d)]:self.facebox('darkwood',axis,sign,x0,x1,y0,y1,z-sign*.035,z+sign*.025)
  aa,bb,cc,dd=a+trim,b-trim,c+trim,d-trim
  # Glass is one distinct physical plane, cloth behind folded, calm privacy.
  N=(sign,0,0) if axis==0 else (0,0,sign);self.quad('glass',[f(aa,cc,z),f(bb,cc,z),f(bb,dd,z),f(aa,dd,z)],N)
  if style=='door':
   # lower solid panel, upper paired sliding cedar shoji. Internal support behind panes.
   self.facebox('cedar',axis,sign,aa,bb,cc,cc+(dd-cc)*.36,z-sign*.03,z+sign*.015)
   cc=cc+(dd-cc)*.36+.035
  mid=(aa+bb)/2;self.facebox('brownwood',axis,sign,mid-.025,mid+.025,cc,dd,z+sign*.014,z+sign*.053)
  # Physical layered lattice slats on the exterior, narrower across each historical sliding sash.
  ns=max(3,round((bb-aa)/.14)) if style!='door' else max(4,round((bb-aa)/.18))
  for u in np.linspace(aa+.045,bb-.045,ns):
   if abs(u-mid)<.055:continue
   self.facebox('brownwood',axis,sign,u-.013,u+.013,cc+.007,dd-.007,z+sign*.014,z+sign*.067)
  for yy in ([cc+(dd-cc)*.44] if style!='door' else [cc+(dd-cc)*.50,cc+(dd-cc)*.78]):self.facebox('darkwood',axis,sign,aa,bb,yy-.016,yy+.016,z+sign*.0675,z+sign*.085)
  # Cloth folds behind panes; no opaque plane directly under glass. One narrow central gap gives depth.
  for l,r in [(aa,mid-.028),(mid+.045,bb)]:
   folds=max(6,round((r-l)/.07));pts=[]
   for i,u in enumerate(np.linspace(l,r,folds+1)):
    ww=inside+sign*.012*(1 if i%2 else -1);pts.append((f(u,cc+.014,ww),f(u,dd-.005,ww)))
   for (p,q),(r,s) in zip(pts,pts[1:]):self.quad(tint,[p,r,s,q],N)
  self.quad('dark',[f(aa,cc,inside-sign*.12),f(bb,cc,inside-sign*.12),f(bb,dd,inside-sign*.12),f(aa,dd,inside-sign*.12)],N)
  self.drip_sill(axis,sign,a-.025,b+.025,c-.003,w,.085)
 def signboard(self,key,text,sub,bg,fg,x0,x1,y0,y1,z):
  self.signmat(key,text,sub,bg,fg,x1-x0,y1-y0);self.box('pipe',(x0-.025,y0-.025,z-.035),(x1+.025,y1+.025,z),omit=('front',));self.quad(key,[(x0,y0,z+.001),(x1,y0,z+.001),(x1,y1,z+.001),(x0,y1,z+.001)],(0,0,1),[(0,1),(1,1),(1,0),(0,0)])
  # four folded border strips, actual corner joints with separate edges
  for lo,hi in [((x0-.025,y0-.025,z),(x1+.025,y0,z+.012)),((x0-.025,y1,z),(x1+.025,y1+.025,z+.012)),((x0-.025,y0+.0004,z),(x0,y1-.0004,z+.012)),((x1,y0+.0004,z),(x1+.025,y1-.0004,z+.012))]:self.box('aluminium',lo,hi)
 def vent(self,axis,sign,u0,u1,y0,y1,w):
  self.facebox('steel',axis,sign,u0,u1,y0,y1,w-sign*.006,w+sign*.025)
  for y in np.linspace(y0+.06,y1-.04,6):self.facebox('black',axis,sign,u0+.035,u1-.035,y-.012,y+.012,w+sign*.026,w+sign*.033)
 def append_primitive(self,key,part):
  p,n,u,t=[np.concatenate([v[i] for v in part],axis=0) for i in range(4)];a={'POSITION':self.accessor(p,'VEC3',34962),'NORMAL':self.accessor(n,'VEC3',34962),'TEXCOORD_0':self.accessor(u,'VEC2',34962),'TANGENT':self.accessor(t,'VEC4',34962)};idx=self.accessor(np.arange(len(p)),'SCALAR',34963,5125);return {'attributes':a,'indices':idx,'material':self.mat[key] if key in self.mat else self.material(key)}
 def reproj_roof(self,indices=(0,5)):
  # Keep source ordered triangle corners and normals exactly (float32). UV-only seam reconstruction for collapsed roof island.
  for pi in indices:
   op=self.j['meshes'][0]['primitives'][pi];P,I=self.src.faces(op);N=self.src.read(op['attributes']['NORMAL']);f=P[I];ns=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);area=np.linalg.norm(ns,axis=1);axis=np.argmax(np.abs(ns),axis=1);nv=[];nn=[];uv=[];reindex=[];mapping={}
   for i,tri in enumerate(I):
    new=[]
    for k in tri:
     key=(int(k),int(axis[i]));v= mapping.get(key)
     if v is None:
      v=len(nv);mapping[key]=v;nv.append(P[k]);nn.append(N[k]);aa,bb=((2,1),(0,2),(0,1))[axis[i]];uv.append([P[k,aa]/3,-P[k,bb]/3])
     new.append(v)
    reindex.extend(new)
   p=np.array(nv);n=np.array(nn);u=np.array(uv);idx=np.array(reindex,dtype=np.uint32);assert np.array_equal(p[idx].reshape(-1,3,3),f);assert np.array_equal(n[idx].reshape(-1,3,3),N[I]);det=np.cross(u[idx].reshape(-1,3,2)[:,1]-u[idx].reshape(-1,3,2)[:,0],u[idx].reshape(-1,3,2)[:,2]-u[idx].reshape(-1,3,2)[:,0]);print(self.name,'roof UV',pi,'faces',len(I),'collapsed',np.count_nonzero(abs(det)<1e-11),flush=True)
   prim=dict(attributes={'POSITION':self.accessor(p,'VEC3',34962),'NORMAL':self.accessor(n,'VEC3',34962),'TEXCOORD_0':self.accessor(u,'VEC2',34962)},indices=self.accessor(idx,'SCALAR',34963,5125),material=self.material('roof'));self.j['meshes'][0]['primitives'][pi]=prim;self.changed.append(pi)
 def finalize(self,remove=()):
  prims=self.j['meshes'][0]['primitives'];old=[p for i,p in enumerate(prims) if i not in remove];self.changed.extend(remove);self.j['meshes'][0]['primitives']=old;new=[]
  for key,part in self.parts.items():
   new.append(self.append_primitive(key,part));self.tally[key]=len(part)
  self.j['meshes'][0]['primitives'].extend(new)
  # retain all original attrs and binary buffer prefix, including contact UV. No mutation of source bytes.
  assert bytes(self.b[:self.original_bytes])==self.src.b;self.j['buffers'][0]['byteLength']=len(self.b);J=json.dumps(self.j,ensure_ascii=False,separators=(',',':')).encode();J+=b' '*((-len(J))%4);B=bytes(self.b);B+=b'\0'*((-len(B))%4);raw=struct.pack('<III',0x46546c67,2,12+8+len(J)+8+len(B))+struct.pack('<II',len(J),0x4e4f534a)+J+struct.pack('<II',len(B),0x004e4942)+B
  name=self.name+'.glb.gz';(OUT/name).write_bytes(gzip.compress(raw,mtime=0,compresslevel=9));re=GLB(OUT/name);assert re.raw==raw
  rec={'model':self.name,'originalSha256':hashlib.sha256(self.src.raw).hexdigest(),'adaptedSourceSha256':hashlib.sha256(raw).hexdigest(),'gzipSha256':hashlib.sha256((OUT/name).read_bytes()).hexdigest(),'decodedBytes':len(raw),'transferBytes':(OUT/name).stat().st_size,'addedTriangles':sum(self.tally.values()),'addedMaterialTriangles':self.tally,'originalPrimitivesChanged':self.changed,'newPrimitives':len(new),'details':self.detail,'originalBinaryPrefixExact':True}
  (OUT/(self.name+'.json')).write_text(json.dumps(rec,indent=2,ensure_ascii=False));print(self.name,'added',rec['addedTriangles'],'bytes',rec['transferBytes'],flush=True)

def arakawa():
 w=Writer('aki-arakawa');w.detail={'building':'postwar detached suburban gabled house','preserved':'complete exterior roof/slate tiles, real sash boxes and both furnished floors','new':'front roof drainage to building corner; rear/side pressed-steel drip heads and sills, service box for side elevation; new physically curved gutters and fittings where absent'}
 # Existing front gutter center z=-.266, y4.99, x=1.992 terminal. New 55mm rain leaders run to lower service corner, against blank party-side return. Source lower wall x2.053, upper x1.802.
 w.pipe('pipe',[(1.914,4.984,-.265),(1.914,4.92,-.265),(1.842,4.76,-.365),(1.842,4.59,-.47),(1.842,3.03,-.47),(1.92,2.92,-.46),(2.10,2.78,-.46),(2.10,2.55,-.46),(2.10,.30,-.46),(2.10,.17,-.43)],.028)
 for y in [4.35,3.55]:w.box('steel',(1.809,y-.025,-.492),(1.863,y+.025,-.444))
 for y in [2.30,1.15,.42]:w.box('steel',(2.036,y-.026,-.487),(2.113,y+.026,-.433))
 # Rear sash heads (upper) and side sash reveal flashing. Existing frames extend to x±1.818,z-4.296.
 for a,b in [(-1.38,-.42),(.42,1.38)]:w.window_hood(2,-1,a,b,4.60,-4.295,.115,'steel');w.drip_sill(2,-1,a,b,3.61,-4.286,.055,'steel')
 w.window_hood(0,1,-3.47,-2.81,4.61,1.818,.13,'steel');w.drip_sill(0,1,-3.46,-2.81,3.61,1.816,.07,'steel')
 w.window_hood(0,-1,-2.14,-1.47,4.61,-1.818,.13,'steel');w.drip_sill(0,-1,-2.14,-1.47,3.61,-1.816,.07,'steel')
 # Service junction box on side wall away from actual openings (source blank near z=-.85).
 w.box('pipe',(2.052,1.37,-1.08),(2.09,1.72,-.82));w.box('porcelain',(2.091,1.42,-1.045),(2.122,1.67,-.852));w.pipe('pipe',[(2.075,1.40,-.95),(2.075,1.03,-.95),(2.075,.29,-.95)],.013)
 w.finalize()

def hinata():
 w=Writer('aki-hinata');w.detail={'building':'1990s/early 2000s tiled coin laundry storefront (original mesh is measured front infill only, room and shell live in world geometry)','preserved':'both physical entrances, glass, fluorescent fixtures, wall tiles, thresholds and open public route','new':'replacement original Japanese enamel fascia sign with actual frame/returns, twin notice plaques by side piers, gutter runoff and projecting sill'}
 # New sign covers existing low-res sign face. Exact frontage 6.15m, sign y~2.62–3.08.
 w.signboard('hinata-sign','ひなた コインランドリー','COIN LAUNDRY  ·  6:00–23:00',(226,225,207),(38,82,76),-2.43,2.43,2.535,3.112,.600)
 # narrow side drain only, behind the sign fascia and outside opening extents x ±2.86
 w.pipe('pipe',[(3.013,2.61,.16),(3.013,2.54,.16),(3.012,2.32,.048),(3.012,1.73,.035),(3.012,.24,.035),(3.012,.18,.075)],.022)
 # Vertical tile pier plaque, realistic service plate with small original text.
 w.signboard('hinata-notice','ご案内','洗濯・乾燥',(230,227,212),(29,70,65),-3.022,-2.891,1.42,1.62,.026)
 # actual protruding underside metal drip at both window plinths only
 for x0,x1 in [(-2.84,-.48),(1.095,2.825)]:w.facebox('aluminium',2,1,x0,x1,.573,.592,.004,.051)
 w.finalize()

def imai():
 w=Writer('aki-imai');w.detail={'building':'1938 domestic machiya and side working joinery bay','preserved':'29k tile triangles, two projecting upper bays with working glass and sash, entry door and machinery, curtains and furnished interiors','new':'aged chestnut vertical lattice protecting one upper oriel, deeper dimensional jamb/lintel and sill, actual rain leaders meeting existing horizontal kawara pent-eave gutter, side service flashing'}
 # Historic timber screen in front of left residential oriel only: front of glass plane z~-.49. Behind rain hood ends z=-.405, posts extend z=-.419 (not into eave roof).
 a,b,y0,y1=-2.79,-.79,3.79,4.605;z0,z1=-.459,-.419
 for x in np.linspace(a+.03,b-.03,17):w.box('brownwood',(x-.013,y0,z0),(x+.013,y1,z1))
 for yy in [3.802,4.194,4.594]:w.box('darkwood',(a,yy-.015,z1+.001),(b,yy+.015,z1+.026))
 w.box('brownwood',(a-.055,y0-.04,z0-.008),(a-.005,y1+.06,z1+.018));w.box('brownwood',(b+.005,y0-.04,z0-.008),(b+.055,y1+.06,z1+.018))
 # Side and front gutter leader; actual source roof outlet front y3.02,z1.10. End through wall-side pipe away from public entrance and open workshop.
 w.pipe('pipe',[(4.405,3.025,1.087),(4.405,2.977,1.087),(4.405,2.83,.94),(4.405,2.77,.45),(4.405,2.65,.09),(4.405,.20,.09),(4.405,.155,.145)],.024)
 for yy in [2.12,1.2,.45]:w.box('bronze',(4.375,yy-.02,.025),(4.434,yy+.021,.117))
 # Rear side narrow window drip on joining wall (left western party wall). Source side upper exterior x=-3.548; keep above trim and out of roof.
 w.window_hood(0,-1,-2.65,-1.76,4.50,-3.548,.12,'steel')
 w.finalize()

def nakatani():
 w=Writer('aki-nakatani');w.detail={'building':'1949 one-floor home with recessed genkan and small domestic kitchen','preserved':'tile roofs, actual kitchen, timber eave, entry doors, physical sliding sashes and side glazing','new':'continuous rain leader, side-window weather hoods and projecting sills, rear domestic exhaust/service junction, subtle plinth and utility details'}
 # Source front gutter drains through partial elbow to (2.26,2.676,-.36); extend the actual leader rather than add second hanging pipe.
 w.pipe('pipe',[(2.255,2.684,-.332),(2.255,2.63,-.332),(2.255,2.53,-.332),(2.255,.22,-.332),(2.255,.15,-.275)],.024)
 for y in [2.30,1.40,.51]:w.box('bronze',(2.226,y-.025,-.355),(2.284,y+.025,-.311))
 # Existing two side windows: left x~-2.34 z[-2.53,-2.03], z[-.87,-.62]. A small hood and sill cast natural shadows.
 for u0,u1,top,bot in [(-2.57,-1.99,2.39,1.246),(-.91,-.58,2.345,1.788)]:
  w.window_hood(0,-1,u0,u1,top,-2.366,.135,'steel');w.drip_sill(0,-1,u0,u1,bot,-2.361,.07,'steel')
 # Rear wall original geometry x .273 to 1.679, z=-3.016. Real pressed ventilation louver and gas service pipe.
 w.vent(2,-1,.67,1.17,2.32,2.62,-3.017);w.box('pipe',(1.16,.82,-3.065),(1.46,1.22,-3.018));w.pipe('pipe',[(1.305,.84,-3.057),(1.305,.45,-3.057),(1.305,.16,-3.057)],.018)
 w.finalize()

def tada():
 w=Writer('aki-tada');w.detail={'building':'1979 two-floor occupied veranda-style family house','preserved':'all original contact chart and measured primitives, tile roof, eaves, complete windows, kitchen/futon/glazing topology','new':'continuation of projecting pent-eave drainage, fabricated exterior head flashing and drip sills on south/rear-facing upper windows, Japanese household ventilation grille and junction box on side'}
 # Existing gutter ends y2.483 x2.88 z-.01; continue to clean drain socket.
 w.pipe('pipe',[(2.884,2.492,-.011),(2.884,2.43,-.011),(2.884,2.32,-.011),(2.884,.245,-.011),(2.884,.20,.055)],.025)
 for y in [2.11,1.41,.48]:w.box('bronze',(2.855,y-.023,-.035),(2.913,y+.023,.010))
 # rear actual glazing near z=-4.653; side upper frame x=-3.073.
 for a,b,top,bot in [(-2.28,-1.56,4.38,3.875),(.005,1.825,4.365,3.522)]:w.window_hood(2,-1,a,b,top,-4.655,.123,'steel');w.drip_sill(2,-1,a,b,bot,-4.654,.078,'steel')
 w.window_hood(0,-1,-2.62,-1.48,4.365,-3.076,.135,'steel');w.drip_sill(0,-1,-2.62,-1.48,3.527,-3.074,.07,'steel')
 # bathroom vent at side blank strip; genuine louver casing, not fake glazing
 w.vent(0,1,-3.7,-3.27,2.16,2.43,3.038);w.box('pipe',(3.041,1.02,-4.22),(3.113,1.33,-3.98));w.pipe('pipe',[(3.074,1.027,-4.10),(3.074,.55,-4.10),(3.074,.17,-4.1)],.016)
 w.finalize()

def moriyama():
 w=Writer('aki-moriyama');w.detail={'building':'folded steel Showa workshop, cycle repair and live pump','preserved':'all contact-chart primitives exactly; original corrugated individual sheets, roof folds, skylight, machinery and open rolling shutter unchanged','new':'real front and back half-round roof gutters, curved downpipes and straps, formed side flashing/ventilation, original small enamel repair-shop nameplate on solid panel'}
 # gutter profile open semicircle, laid below roof drip edge at z .055 / -4.794. Local x rain gutters from side to side, surface normal inward not a fake plane.
 for side,z in [(1,.085),(-1,-4.755)]:
  y=3.165;R=.047;a,b=-2.88,2.88
  arc=[(y+R*math.sin(math.pi+math.pi*k/12),z+R*math.cos(math.pi+math.pi*k/12)) for k in range(13)]
  for (Y,Z),(V,W) in zip(arc,arc[1:]):w.quad('greenpipe',[(a,Y,Z),(b,Y,Z),(b,V,W),(a,V,W)])
  for x in [-2.67,-1.33,0,1.33,2.67]:
   w.box('steel',(x-.014,3.11,z-.037),(x+.014,3.16,z+.038))
  # at right/rear just outside corrugated wall, no obstruction of workshop entrance.
  pp=[(2.86,3.127,z),(2.86,3.03,z),(2.86,2.92,z-side*.085),(2.86,2.71,z-side*.13),(2.86,.30,z-side*.13),(2.86,.21,z-side*.07)]
  w.pipe('greenpipe',pp,.027)
  for y in [.64,1.55,2.53]:w.box('steel',(2.797,y-.021,z-side*.13-.025),(2.873,y+.021,z-side*.13+.025))
 w.signboard('moriyama-sign','森山サイクル','自転車修理・空気入れ',(225,225,203),(39,75,69),-2.57,-1.055,2.565,2.764,.058)
 # Extern wall ventilation hood on non-windowed rear upper corrugated panel.
 w.vent(2,-1,-2.45,-1.95,2.53,2.88,-4.626);w.vent(0,1,-3.93,-3.44,2.57,2.95,2.805)
 w.finalize()

def machiya():
 w=Writer('machiya');w.detail={'building':'traditional two-storey machiya, ceramic tile roof and timber frame','preserved':'approximately 41.6k actual root tiles, ridge, roof structure & underside, timber corner posts; exact original roof positions/normals','new':'replaced the original 29-triangle flat wall shell and 24-triangle emissive window planes with four thick facade walls, 12 true recessed carved glazed/shoji openings and front/back genkan doors, physical sill/lintel, folded cloth behind panes, dimensional lattice, cedar/plaster cladding, lower board courses, upper horizontal framing, drainage; UV repair on original kawara.'}
 w.reproj_roof()
 xmin,xmax=-2.249,2.249;zmin,zmax=-5.256,-.760
 # Exterior shape within original wall bounds; slightly inset from timber frame corner posts avoids fighting/overlapping identical faces.
 frontlower=[(-1.59,-.99,1.095,1.96),(-.38,.86,.14,1.95)]
 backlower=[(-1.842,-.588,.14,1.95),(.105,1.606,1.10,1.93)]
 leftlower=[(-3.72,-2.12,1.10,1.93)];rightlower=[(-3.87,-2.33,1.10,1.93)]
 frontupper=[(-1.61,-.31,3.26,4.345),(.51,1.65,3.26,4.345)]
 backupper=[(-1.64,-.50,3.26,4.345),(.245,1.59,3.26,4.345)]
 leftupper=[(-4.62,-3.30,3.26,4.56),(-2.49,-1.44,3.26,4.56)]
 rightupper=[(-4.55,-3.52,3.26,4.56),(-2.725,-1.39,3.26,4.56)]
 for axis,sign,u0,u1,wcoord,lower,upper in [(2,1,xmin+.01,xmax-.01,zmax-.006,frontlower,frontupper),(2,-1,xmin+.01,xmax-.01,zmin+.006,backlower,backupper),(0,-1,zmin+.01,zmax-.01,xmin+.006,leftlower,leftupper),(0,1,zmin+.01,zmax-.01,xmax-.006,rightlower,rightupper)]:
  # Floor 1 wooden lower, real wall thickness 140mm, upper plaster; roofline original gables.
  w.wall_shell(axis,sign,u0,u1,.135,2.163,wcoord,.14,lower,'cedar')
  w.wall_shell(axis,sign,u0,u1,2.855,4.758,wcoord,.145,upper,'plaster')
  for h in lower:w.window(axis,sign,h,wcoord,'door' if h[2]<.3 else 'lattice','linen')
  for idx,h in enumerate(upper):w.window(axis,sign,h,wcoord,'lattice','greyfabric' if idx%2 else 'linen')
  # Framing headers and foundation ledge, lower panel seam profile. Keep source old pillars intact.
  for y,ht in [(2.08,.06),(2.91,.075),(4.65,.085)]:w.facebox('darkwood',axis,sign,u0+.025,u1-.025,y,y+ht,wcoord-sign*.008,wcoord+sign*.047)
  w.facebox('concrete',axis,sign,u0+.032,u1-.032,.03,.132,wcoord-sign*.02,wcoord+sign*.037)
  # Authentic narrow vertical board seams, only below windows and never across actual doorway openings.
  for xx in np.linspace(u0+.095,u1-.095,round((u1-u0)/.18)):
   hi=min([h[2]-.025 for h in lower if h[0]-.02<xx<h[1]+.02]+[.985])
   if hi>.22:w.facebox('brownwood',axis,sign,xx-.009,xx+.009,.152,hi,wcoord+sign*.003,wcoord+sign*.019)
 # Gable above side storeys follows retained source side pillar midpoint original roof.
 for sign,x in [(-1,xmin+.007),(1,xmax-.007)]:
  w.tri('plaster',[(x,4.761,zmin+.015),(x,5.882,-3.008),(x,4.761,zmax-.015)],(sign,0,0))
  for z in [-4.62,-4.05,-3.48,-2.54,-1.97,-1.40]:
   top=5.882-(abs(z+3.008)/2.24)*1.12
   if top>4.88:w.facebox('darkwood',0,sign,z-.019,z+.019,4.765,top-.03,x-sign*.006,x+sign*.039)
 # Secondary rain eave original roof all around ground storey. Construct black half-round rainwater downpipe concealed at rear corner.
 w.pipe('pipe',[(2.75,2.24,-5.846),(2.75,2.18,-5.846),(2.50,2.08,-5.61),(2.335,1.94,-5.39),(2.335,.22,-5.39),(2.335,.16,-5.31)],.025)
 # source old front entrance sill is grade-level, actual timber doorstep and stone threshold within original boundary.
 w.box('concrete',(-.405,.045,-.820),(.89,.120,-.62));w.box('brownwood',(-.376,.121,-.79),(.856,.139,-.66))
 w.finalize(remove=(2,6,7,8,9))

if __name__=='__main__':
 arakawa();hinata();imai();nakatani();tada();moriyama();machiya()
