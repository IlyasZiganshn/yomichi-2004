"""Low-cost orthographic source inspection of exact native shop meshes, props, and new GLB instead of a runtime screenshot.
No browser/GPU/renderer ownership; does not estimate final HDR or game-exposure acceptance.
"""
import ctypes,sys,os,io,gzip,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'authoring'));from model_parts import MGLB,rmat
PACK=Path(sys.argv[1]);BASE=Path(sys.argv[2]);SEM=Path(sys.argv[3]);SO=Path(sys.argv[4]);OUT=Path(sys.argv[5]);OUT.mkdir(exist_ok=True,parents=True)
fn=ctypes.CDLL(str(SO)).tri;fp=ctypes.c_void_p;ip=ctypes.c_int;fn.argtypes=[ip,ip,fp,fp,fp,fp,fp,fp,ip,fp,ip,ip,fp]
ptr=lambda v:ctypes.c_void_p(v.ctypes.data);co=lambda a,t:np.ascontiguousarray(a,dtype=t)
names=json.loads((SEM/'names.json').read_text());ids=np.frombuffer(gzip.decompress((SEM/'ids.u16.gz').read_bytes()),'<u2');rm=set(json.loads((PACK/'aki-north-removals.json').read_text())['objectNames']);W,H=420,308
spec=[('komatsu',['Komatsu family fruit shop'],0,(-2.25,0,-64.67),[0,1.82,-1.3],8.50,-17),('weaver',['Weaver household loom room','Weaver compound'],90,(-16.56,0,-51.90),[0,2.10,-1.25],9.2,14),('tada',['Tada household court','Tada home'],-90,(5.49,0,-58.10),[0,2.94,-1.4],8.7,-22),('moriyama',['North trade lane | Moriyama cycle repairs','Moriyama'],90,(-15.56,0,-59.675),[0,2.13,-1.65],7.72,16)]
MOUNT=Path(sys.argv[6]);props=json.loads((MOUNT/'manifests/prop-placements.json').read_text());oldrm=set(json.loads((MOUNT/'manifests/architecture-removals.json').read_text())['objectNames']);models={a['id']:a['url']for a in props['models']}
gt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);maps={};white=np.full((1,1,4),255,'u1')
def tex(i):
 if i not in maps:
  im=Image.open(BASE/'maps'/f'{i}-c.webp').convert('RGBA');im.thumbnail((384,384));t=np.asarray(im);maps[i]=[t,np.maximum(.13,t[:,:,:3].mean(axis=(0,1))/255)]
 return maps[i]
def nativeparts(shop,pos,rot):
 sel=np.array([any(n.startswith(x+' |')for x in shop)and n not in oldrm for n in names]);out=[]
 with gzip.open(BASE/'scene.bin.gz','rb')as f:
  for j in range(0,len(ids),4096):
   idv=ids[j:j+4096];raw=f.read(84*len(idv));ok=sel[idv]
   if not ok.any():continue
   v=np.frombuffer(raw,gt).reshape(-1,3)[ok];idv=idv[ok]
   for i in np.unique(idv):
    vs=v[idv==i];vs=vs[vs['flag'][:,0]>=0]
    if not len(vs):continue
    m=(vs['tile'][:,0].astype('u8')<<32)|(vs['flag'][:,0].astype('u8')<<24)|(vs['c'][:,0,0].astype('u8')<<16)|(vs['c'][:,0,1].astype('u8')<<8)|vs['c'][:,0,2].astype('u8')
    for mk in np.unique(m):
     vv=vs[m==mk].reshape(-1);tile=vv['tile'][0];mode=vv['flag'][0]
     if mode==1:continue # Light passes through glass; focus on exact source sightlines, not local reflection.
     texture,mean=tex(int(tile));cc=vv['c'][0]/255.;c=np.array([1,1,1])if 14<=tile<=19 else cc if tile==0 else cc/mean
     pp=(vv['p']-np.array(pos))@rmat(rot);nn=vv['n'].astype('f4')@rmat(rot)/127;out.append((names[int(i)],pp,nn,vv['uv'],np.arange(len(vv),dtype='i4').reshape(-1,3),white if tile==0 else texture,c))
 return out
def imported(k,path=None):
 g=MGLB(path if path else PACK/'architecture'/('aki-'+k+'.glb'));xs=[];cache={}
 for q in g.meshes():
  mat=g.j['materials'][q['m']];pm=mat.get('pbrMetallicRoughness',{});a=mat.get('alphaMode','OPAQUE')
  if a=='BLEND':continue
  tid=pm.get('baseColorTexture',{}).get('index')
  if tid is not None and tid not in cache:
   ii=g.j['textures'][tid]['source'];im=Image.open(io.BytesIO(g.view(g.j['images'][ii]['bufferView'])));im.thumbnail((384,384));cache[tid]=np.array(im.convert('RGBA'));im.close()
  rgb=np.array(pm.get('baseColorFactor',[1,1,1,1])[:3])**(1/2.2)
  xs.append((mat['name'],q['P'],q['N'],q['uv'],q['I'],white if tid is None else cache[tid],rgb))
 return xs
def projection(xs,center,width,ang):
 buf=np.empty((H,W,3),'u1');buf[:]=[109,123,127];depth=np.full((H,W),-1e8,'f4');c=np.array(center);M=rmat(-ang)
 # camera-looking-inward at 6 degrees elevation, same geometry scale in both columns. Orthographic purely diagnostic.
 for _,p,n,uv,idx,t,col in xs:
  p=(p-c)@M.T;sc=(W-12)/width;p[:,0]=W*.5+p[:,0]*sc;p[:,1]=H*.53-(p[:,1]*.974-p[:,2]*.15)*sc
  p=co(p,'f4');N=co(n,'f4');uv=co(uv,'f4');idx=co(idx,'i4');tex=co(t,'u1');col=co(col,'f4');fn(W,H,ptr(depth),ptr(buf),ptr(p),ptr(N),ptr(uv),ptr(idx),len(idx),ptr(tex),tex.shape[1],tex.shape[0],ptr(col))
 return Image.fromarray(buf)
out=Image.new('RGB',(W*2,H*4+32),'#252b2c');d=ImageDraw.Draw(out);d.text((5,7),'Original native houses (same geometry camera)',fill='white');d.text((W+5,7),'Source-refitted, native interiors/signs retained',fill='white')
for i,(k,shop,rot,pos,ctr,scale,ang)in enumerate(spec):
 native=nativeparts(shop,pos,rot);model=imported(k)
 if k=='komatsu':
  cache={}
  for inst in props['instances']:
   if not inst.get('label','').startswith('Komatsu'):continue
   mk=inst['model']
   if mk not in cache:cache[mk]=imported(k,MOUNT/'assets'/models[mk])
   for nm,p,n,uv,ix,t,col in cache[mk]:
    R=rmat(np.degrees(inst['yaw']));mt=((p*np.array(inst.get('scale',1)))@R.T+np.array(inst['position'])-pos)@rmat(rot);native.append(('mounted/'+mk,mt,n@R.T@rmat(rot),uv,ix,t,col))
 for c,ls in enumerate([native,[q for q in native if q[0]not in rm]+model]): 
  im=projection(ls,ctr,scale,ang);out.paste(im,(W*c,32+H*i));im.save(OUT/(k+('-before.png'if c==0 else'-after.png')))
 del native,model
out.save(OUT/'source-mesh-comparison.jpg',quality=91,subsampling=0);print(OUT)
