exec(open('map_audit.py').read().split("Path('import-bounds.json')")[0])
X0,Z0=-160,-150;RES=2;W,H=640,600
occ=Image.new('1',(W,H));d=ImageDraw.Draw(occ); native=np.load('terrain.npz');terrain=native['terrain'];TX,TZ=native['X0'],native['Z0']
def screen(t):return [(round((x-X0)*RES),round((z-Z0)*RES)) for x,y,z in t]
def drawTri(t):
 # Include elevated walls even if vertical projected (line).
 c=t.mean(0);i,j=int(c[0]-TX),int(c[2]-TZ)
 if 0<=i<terrain.shape[1] and 0<=j<terrain.shape[0] and t[:,1].max()<max(terrain[j,i]+.8,.8):return
 if t[:,1].min() < -4:return
 d.polygon(screen(t),fill=1)
wide=np.ptp(p,axis=1)[:,[0,2]].max(1);ti=(a[:,0,3]==6)&(n[:,0,1]>50)&(wide>2.)
for t in p[(p[:,:,1].max(1)>.8)&~ti]:drawTri(t)
def glb_tris(glb):
 b=gzip.decompress(glb.read_bytes()) if str(glb).endswith('.gz') else glb.read_bytes(); size=struct.unpack_from('<I',b,12)[0]; doc=json.loads(b[20:20+size]); binary=memoryview(b)[20+size+8:]
 def acc(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];ty={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1',5122:'<i2'}[a['componentType']]; cnt=a['count'];nc={'VEC3':3,'SCALAR':1,'VEC2':2,'VEC4':4}[a['type']]; bs=np.dtype(ty).itemsize; offset=v.get('byteOffset',0)+a.get('byteOffset',0);return np.ndarray((cnt,nc),dtype=ty,buffer=binary,offset=offset,strides=(v.get('byteStride',bs*nc),bs))
 out=[]
 def walk(i,m):
  nd=doc['nodes'][i];m=m@trs(nd)
  if 'mesh' in nd:
   for pr in doc['meshes'][nd['mesh']]['primitives']:
    if pr.get('mode',4)!=4:continue
    v=acc(pr['attributes']['POSITION']); v=np.c_[v,np.ones(len(v))];v=(v@m.T)[:,:3];idx=acc(pr['indices']).flatten() if 'indices' in pr else np.arange(len(v));out.append(v[idx.reshape(-1,3)])
  for c in nd.get('children',[]):walk(c,m)
 for i in doc.get('scenes',[{'nodes':list(range(len(doc['nodes'])))}])[doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
 return np.concatenate(out) if out else np.empty((0,3,3))
models={m['id']:m for m in doc['models']};cache={}; bmap={i['i']:i for i in inst}
for i,q in enumerate(doc['instances']):
 b=bmap.get(i)
 if b is None:continue
 lo,hi=b['lo'],b['hi']
 if hi[1]<.65:continue
 if q['model'].startswith('nature-') or not(q['model'].startswith(('horizon','arch-kyoto'))):
  d.rectangle(((lo[0]-X0)*RES,(lo[2]-Z0)*RES,(hi[0]-X0)*RES,(hi[2]-Z0)*RES),fill=1);continue
 if q['model'] not in cache:cache[q['model']]=glb_tris(root/'imports'/models[q['model']]['url'])
 tri=cache[q['model']]; mat=trs(q);tri=tri@mat[:3,:3].T+mat[:3,3]
 for t in tri[tri[:,:,1].max(1)>.7]:drawTri(t)
np.savez_compressed('occupancy.npz',occupied=np.asarray(occ),X0=X0,Z0=Z0,res=RES)
a=np.array(occ); pix=np.zeros((H,W,3),dtype=np.uint8);pix[a]=(78,65,54);pix[~a]=(180,190,148);img=Image.fromarray(pix);d=ImageDraw.Draw(img)
for i in range(-140,160,10):d.line(((i-X0)*RES,0,(i-X0)*RES,H),fill=(136,146,110));d.text(((i-X0)*RES+1,1),str(i),fill=(20,20,20))
for j in range(-140,150,10):d.line((0,(j-Z0)*RES,W,(j-Z0)*RES),fill=(136,146,110));d.text((1,(j-Z0)*RES+1),str(j),fill=(20,20,20))
d.rectangle(((-16-X0)*RES,(-44-Z0)*RES,(16-X0)*RES,(25.75-Z0)*RES),outline=(255,120,20))
d.rectangle(((-21-X0)*RES,(-73-Z0)*RES,(64-X0)*RES,(36-Z0)*RES),outline=(255,255,0));img.resize((W*2,H*2)).save('parcels.png')
