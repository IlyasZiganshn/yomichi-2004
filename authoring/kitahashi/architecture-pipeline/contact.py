from modelio import *
import ctypes
from PIL import ImageDraw
dll=ctypes.CDLL(str(HOME/'raster.so'));rast=dll.tri
fp=ctypes.c_void_p;ip=ctypes.c_int;rast.argtypes=[ip,ip,fp,fp,fp,fp,fp,fp,ip,fp,ip,ip,fp]
def ptr(a):return ctypes.c_void_p(a.ctypes.data)
def project(path,w=220,h=180):
 g=GLB(path);ms=g.meshes();lo,hi=bounds(ms);o=Image.new('RGB',(w*4,h+32));draw=ImageDraw.Draw(o)
 ims={};js=g.j
 for ii,ang in enumerate([0,90,180,270]):
  M=rmat(-ang);P0=np.concatenate([m['P'] for m in ms]);P0=(P0-(lo+hi)/2)@M.T;P0[:,1]=P0[:,1]*.985-P0[:,2]*.16
  size=np.maximum(P0.max(axis=0)-P0.min(axis=0),.1);sc=min((w-8)/size[0],(h-10)/size[1]);buf=np.empty((h,w,3),'uint8');buf[:]=[112,128,135];z=np.full((h,w),-1e10,'f4')
  for m in ms:
   if m['m'] not in ims:
    mat=js.get('materials',[{}])[m['m']];p=mat.get('pbrMetallicRoughness',{});ti=p.get('baseColorTexture',{}).get('index',-1)
    im=g.image(js['textures'][ti]['source']).convert('RGBA') if ti>=0 else Image.new('RGBA',(1,1),(248,248,248,255));im.thumbnail((512,512));im=np.array(im);col=np.maximum(0,np.array(p.get('baseColorFactor',[1,1,1,1]))[:3])**(1/2.2);ims[m['m']]=(im,col.astype('f4'))
   im,col=ims[m['m']];P=(m['P']-(lo+hi)/2)@M.T;P[:,0]=w/2+P[:,0]*sc;P[:,1]=h/2-(P[:,1]*.985-P[:,2]*.16)*sc;P=np.ascontiguousarray(P,'f4');I=np.ascontiguousarray(m['I'],'i4');N=np.ascontiguousarray(m['N'],'f4');uv=np.ascontiguousarray(m['uv'],'f4');rast(w,h,ptr(z),ptr(buf),ptr(P),ptr(N),ptr(uv),ptr(I),len(I),ptr(im),im.shape[1],im.shape[0],ptr(col))
  o.paste(Image.fromarray(buf),(ii*w,0));draw.text((ii*w+4,h+2),f'{path.stem} {ang:+d}  {size[0]:.2f} x {size[1]:.2f}',fill='white')
 return o
if __name__=='__main__':
 imgs=[];names=sys.argv[1:];out=Image.new('RGB',(880,(180+32)*len(names)))
 for i,s in enumerate(names):
  p=SRC/(s+'.glb');
  if not p.exists():continue
  try: im=project(p);out.paste(im,(0,i*212))
  except Exception as e:print(s,e)
 out.save(QA/(names[0]+'-orientation.jpg'))
