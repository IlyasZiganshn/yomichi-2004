import json,gzip,struct,math,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from scipy.ndimage import maximum_filter
root=Path('site')
w=json.loads((root/'world.json').read_text());raw=gzip.decompress((root/'scene.bin.gz').read_bytes());p=np.ndarray((w['tris']*3,3),dtype='<f4',buffer=raw,strides=(28,4)).reshape((-1,3,3)); a=np.ndarray((w['tris']*3,4),dtype='u1',buffer=raw,offset=24,strides=(28,1)).reshape((-1,3,4)); n=np.ndarray((w['tris']*3,4),dtype='i1',buffer=raw,offset=12,strides=(28,1)).reshape((-1,3,4));
def trs(o):
 p=o.get('translation',o.get('position',[0,0,0])); q=o.get('rotation',o.get('quaternion',[0,math.sin(o.get('yaw',0)/2),0,math.cos(o.get('yaw',0)/2)])); s=o.get('scale',[1,1,1]);s=[s]*3 if isinstance(s,(int,float)) else s
 if 'matrix' in o:return np.array(o['matrix']).reshape(4,4).T
 x,y,z,t=q; l=np.array([[1-2*(y*y+z*z),2*(x*y-z*t),2*(x*z+y*t)],[2*(x*y+z*t),1-2*(x*x+z*z),2*(y*z-x*t)],[2*(x*z-y*t),2*(y*z+x*t),1-2*(x*x+y*y)]])
 m=np.eye(4);m[:3,:3]=l*np.array(s);m[:3,3]=p;return m
def glb_bounds(glb):
 b=gzip.decompress(glb.read_bytes()) if str(glb).endswith('.gz') else glb.read_bytes(); size,jtag=struct.unpack_from('<2I',b,12); d=json.loads(b[20:20+size]); boxes=[]
 def walk(i,m):
  nd=d['nodes'][i];m=m@trs(nd)
  if 'mesh' in nd:
   for pr in d['meshes'][nd['mesh']]['primitives']:
    acc=d['accessors'][pr['attributes']['POSITION']]; lo,hi=acc.get('min'),acc.get('max')
    if lo is None or hi is None:continue
    points=np.array([[x,y,z,1] for x in [lo[0],hi[0]] for y in [lo[1],hi[1]] for z in [lo[2],hi[2]]]);pts=(points@m.T)[:,:3];boxes.append((pts.min(0),pts.max(0)))
  for c in nd.get('children',[]):walk(c,m)
 for i in d.get('scenes',[{'nodes':list(range(len(d['nodes'])))}])[d.get('scene',0)]['nodes']:walk(i,np.eye(4))
 if not boxes:return None
 return np.min([x[0] for x in boxes],0),np.max([x[1] for x in boxes],0)
doc=json.loads((root/'imports/placements.json').read_text()); bnds={m['id']:glb_bounds(root/'imports'/m['url']) for m in doc['models']}; inst=[]
for i,q in enumerate(doc['instances']):
 b=bnds[q['model']]; 
 if b is None:continue
 lo,hi=b;points=np.array([[x,y,z,1] for x in [lo[0],hi[0]] for y in [lo[1],hi[1]] for z in [lo[2],hi[2]]]); pts=(points@trs(q).T)[:,:3];inst.append({'i':i,'model':q['model'],'lo':pts.min(0).tolist(),'hi':pts.max(0).tolist(),'p':q.get('position'),'landmark':q.get('landmark')})
Path('import-bounds.json').write_text(json.dumps(inst,indent=2))
# one pixel per meter, domain [-180,180],[-160,180]
X0,Z0=-180,-160;W,H=360,340
terrain=np.full((H,W),-999.,dtype=np.float32)
# terrain candidates are upward, nondegenerate, tile6, large surfaces with all heights > -5
wide=np.ptp(p,axis=1)[:,[0,2]].max(1)
ti=(a[:,0,3]==6)&(p[:,:,1].min(1)>-5)&(n[:,0,1]>50)&(wide>2.0)
print('terrain candidates',ti.sum(),flush=True)
for t in p[ti]:
 x,z=t[:,0],t[:,2]; yi=t[:,1]
 L=max(0,math.floor(x.min()-X0)); R=min(W-1,math.ceil(x.max()-X0));B=max(0,math.floor(z.min()-Z0));T=min(H-1,math.ceil(z.max()-Z0))
 if L>R or B>T:continue
 u,v=np.meshgrid(np.arange(L,R+1)+X0+.5,np.arange(B,T+1)+Z0+.5)
 det=(z[1]-z[2])*(x[0]-x[2])+(x[2]-x[1])*(z[0]-z[2])
 if abs(det)<1e-5:continue
 a0=((z[1]-z[2])*(u-x[2])+(x[2]-x[1])*(v-z[2]))/det;a1=((z[2]-z[0])*(u-x[2])+(x[0]-x[2])*(v-z[2]))/det;a2=1-a0-a1; ok=(a0>=-.0001)&(a1>=-.0001)&(a2>=-.0001)
 if ok.any():
  sub=terrain[B:T+1,L:R+1]; y=yi[0]*a0+yi[1]*a1+yi[2]*a2; sub[ok]=np.maximum(sub[ok],y[ok])
# fallback nearest terrain for holes restricted: not fill holes for existing structures
im=Image.new('RGB',(W,H)); pix=np.asarray(im).copy(); hue=np.clip((terrain+.5)/12,0,1);pix[:,:,0]=(80+80*hue).astype(np.uint8);pix[:,:,1]=(100+85*hue).astype(np.uint8);pix[:,:,2]=(72+50*hue).astype(np.uint8);pix[terrain<-900]=(220,160,120);im=Image.fromarray(pix);d=ImageDraw.Draw(im)
# raster all elevated native triangles above .8 from expected terrain and excluding terrain candidates
high=(p[:,:,1].max(1)>.8)&(~ti)&(p[:,:,1].min(1)>-4)
for t in p[high]:
 x,z=t[:,0],t[:,2];c=t.mean(0);i,j=math.floor(c[0]-X0),math.floor(c[2]-Z0)
 if not (0<=i<W and 0<=j<H):continue
 if c[1]<max(terrain[j,i]+.7,.8):continue
 xy=[(round(x0-X0),round(z0-Z0)) for x0,z0 in zip(x,z)]; d.polygon(xy,fill=(100,100,100))
for b in inst:
 lo,hi=b['lo'],b['hi']; color=(40,98,45) if b['model'].startswith('nature-') else (142,122,99)
 d.rectangle((lo[0]-X0,lo[2]-Z0,hi[0]-X0,hi[2]-Z0),outline=color,fill=color)
# core footprint and axes
d.rectangle((-21-X0,-73-Z0,64-X0,36-Z0),outline=(255,255,0),width=1)
for i in range(-160,180,20):d.line((i-X0,0,i-X0,H),fill=(180,180,180));d.text((i-X0+1,1),str(i),fill=(255,255,255))
for j in range(-140,180,20):d.line((0,j-Z0,W,j-Z0),fill=(180,180,180));d.text((1,j-Z0+1),str(j),fill=(255,255,255))
im.resize((W*3,H*3)).save('map.png');np.savez_compressed('terrain.npz',terrain=terrain,X0=X0,Z0=Z0)
print('terrain coverage',np.sum(terrain>-900),'size',terrain.size)
for x,z in [(0,35),(20,38),(50,36),(65,12),(70,10),(65,35),(70,40),(70,45),(0,45),(0,50),(0,80),(-25,25),(-35,28),(-20,-78),(-10,-80),(15,-78),(35,-80),(80,-10),(90,15)]:
 print(x,z,terrain[int(z-Z0),int(x-X0)])
