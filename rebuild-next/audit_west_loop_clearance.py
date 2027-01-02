import numpy as np,json,gzip,math,argparse,os,sys,hashlib
from PIL import Image,ImageDraw
from pathlib import Path
from scipy.ndimage import distance_transform_edt
p=argparse.ArgumentParser();p.add_argument('site',type=Path);p.add_argument('--road',type=Path,required=True);p.add_argument('--loop',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
site=args.site.resolve();road=args.road.resolve();loop=args.loop.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parent));from compile_world import compile_catalog
os.chdir(site);manifest=json.load(open('manifest.sha256.json'));assert hashlib.sha256(open('manifest.sha256.json','rb').read()).hexdigest()=='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
w=json.load(open('world.json'));place=json.load(open('imports/placements.json'));q=compile_catalog(site,manifest,place);r=json.load(open(road));l=json.load(open(loop));assert r['glbSHA256']==l['sourceRoadSHA256']
x0,z0=-105,-30;step=.25;W,H=460,280
occ=np.zeros((H,W),np.uint8)
def rect(a,b,k):
 x1,y1=a;x2,y2=b
 x1=max(0,int(np.floor((x1-x0)/step)));x2=min(W-1,int(np.ceil((x2-x0)/step)));y1=max(0,int(np.floor((y1-z0)/step)));y2=min(H-1,int(np.ceil((y2-z0)/step)))
 if x1<=x2 and y1<=y2:occ[y1:y2+1,x1:x2+1]=k
for a in w['solids']+[p['solid']for p in r['plots']]:
 if a[5]<2.0 and a[4]>.24:rect((a[0]-a[2]/2,a[1]-a[3]/2),(a[0]+a[2]/2,a[1]+a[3]/2),1)
for i in q['instances']:
 a,b=i['bounds'];mid=i['model']
 if b[1]<=.28 or a[1]>2.2 or mid in ('r23-dem-transport-near','r24-native-soil-replacement'):continue
 if mid.startswith('horizon-'):
  # Exact source triangle boxes, not whole horizon model AABB.
  import struct,sys;sys.path.insert(0,'rebuild-next')
  from compile_world import matrix
  model=next(m for m in place['models']if m['id']==mid);raw=gzip.decompress(open('imports/'+model['url'].split('?')[0],'rb').read());n=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+n]);buf=raw[28+n:]
  mat=np.array(matrix(place['instances'][i['legacyInstanceIndex']],True)).reshape(4,4).T
  def acc(k):
   ac=doc['accessors'][k];v=doc['bufferViews'][ac['bufferView']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[ac['componentType']];d=1 if ac['type']=='SCALAR'else int(ac['type'][3:]);return np.frombuffer(buf,dtype=dt,count=ac['count']*d,offset=v.get('byteOffset',0)+ac.get('byteOffset',0)).reshape(-1,d)
  for mesh in doc['meshes']:
   for p in mesh['primitives']:
    if doc['materials'][p['material']]['name']=='Measured road':continue
    pos=acc(p['attributes']['POSITION']).astype(float);pos=pos@mat[:3,:3].T+mat[:3,3];ix=acc(p['indices']).reshape(-1,3);tri=pos[ix];aa=tri.min(1);bb=tri.max(1)
    for u,v in zip(aa[(bb[:,1]>.28)&(aa[:,1]<2.05)],bb[(bb[:,1]>.28)&(aa[:,1]<2.05)]):
     rect((u[0],u[2]),(v[0],v[2]),2)
 elif mid.startswith('nature-') and b[1]>3:
  x,_,z=i['position'];rect((x-.65,z-.65),(x+.65,z+.65),2)
 else:rect((a[0],a[2]),(b[0],b[2]),2)
# Conservative projected native triangle boxes; only obstacle-height rows.
T=np.frombuffer(gzip.decompress(open('scene.bin.gz','rb').read()),dtype='<f4').reshape(-1,3,7)[:,:,:3];lo=T.min(1);hi=T.max(1);active=np.ones(len(T),bool);active[json.load(open('kosen-static-mask.json'))['ids']]=False
ix=np.flatnonzero(active&(hi[:,1]>.28)&(lo[:,1]<2.05)&(hi[:,0]>x0)&(lo[:,0]<10)&(hi[:,2]>z0)&(lo[:,2]<40))
for i in ix:
 a,b=lo[i],hi[i]
 # tiny native grass/plant details avoided, not wholesale tree canopy
 if b[1]-a[1]<.025 and b[1]<.45: continue
 rect((a[0],a[2]),(b[0],b[2]),3)
dist=distance_transform_edt(occ==0)*step
np.savez(out/'west-occ.npz',occ=occ,dist=dist,x0=x0,z0=z0,step=step)
scale=2;colors=np.array([[235,244,231],[217,112,80],[111,159,98],[78,83,103]],np.uint8);im=Image.fromarray(colors[occ]).resize((W*scale,H*scale),Image.Resampling.NEAREST);d=ImageDraw.Draw(im)
def pt(x,z):return((x-x0)/step*scale,(z-z0)/step*scale)
for x in range(-100,10,10):d.line([pt(x,z0),pt(x,40)],fill='#999999');d.text(pt(x,z0+1),str(x),fill='black')
for z in range(-30,40,10):d.line([pt(x0,z),pt(10,z)],fill='#999999');d.text(pt(x0+1,z),str(z),fill='black')
d.line([pt(p[0],p[2])for p in r['centerRoute']],fill='blue',width=5);d.line([pt(-12,-30),pt(-12,30)],fill='purple',width=2)
d.line([pt(*p)for p in l['centerRoute']],fill='#b51d78',width=4);im.save(out/'west-occ.png')
points=np.array(l['centerRoute']);cl=np.array([dist[int(round((z-z0)/step)),int(round((x-x0)/step))]for x,z in points]);minimum=float(cl.min())
assert minimum>=3.0,'Loop centerline conservative clearance failed'
rec={'schema':'yomichi/west-loop-clearance/1','sourceManifestSHA256':hashlib.sha256(Path('manifest.sha256.json').read_bytes()).hexdigest(),'sourceRoadSHA256':r['glbSHA256'],'loopGLBSHA256':l['glbSHA256'],'rasterStepM':step,'sampleCount':len(points),'minimumCenterlineClearanceM':minimum,'clearanceMarginToOuterRoadM':minimum-2.13,'nativeObstacleAABBCount':int(len(ix)),'scope':'Conservative 25cm raster for legacy source solids and exact source imported horizon triangle bounds, native obstacle triangle AABBs. Trees use base/trunk approximation; no actual gameplay claim.'}
(out/'clearance.json').write_text(json.dumps(rec,indent=2)+'\n');print(rec)
