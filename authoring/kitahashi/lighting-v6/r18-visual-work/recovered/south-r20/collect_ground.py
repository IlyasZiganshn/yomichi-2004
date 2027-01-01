import numpy as np, json, gzip, struct, math, pathlib, hashlib, io,base64
from PIL import Image,ImageDraw
from scipy.ndimage import binary_dilation, label
p=pathlib.Path('.');W=json.loads((p/'world.json').read_text());P=json.loads((p/'imports/placements.json').read_text());L=json.loads((p/'edge-layout.json').read_text())
# X/Z metres; actual eye fixed 1.605. Conservative planning raster, not replacement collision by itself.
lo=np.array([-55.,14.]);hi=np.array([33.,64.]);pitch=.10
shape=(int(round((hi[1]-lo[1])/pitch)),int(round((hi[0]-lo[0])/pitch)))
ground=np.zeros(shape,bool);native=np.zeros(shape,bool);edge=np.zeros(shape,bool);imp=np.zeros(shape,bool);source=[]
def coord(q):return tuple((np.asarray(q)-lo)/pitch)
def im():return Image.new('1',(shape[1],shape[0]))
def clip(poly,axis,val,lower):
    out=[]
    if not len(poly):return out
    a=poly[-1];inside=(a[axis]>=val if lower else a[axis]<=val)
    for b in poly:
        inn=(b[axis]>=val if lower else b[axis]<=val)
        if inn!=inside:
            t=(val-a[axis])/(b[axis]-a[axis]);out.append(a+(b-a)*t)
        if inn:out.append(b)
        a=b;inside=inn
    return out
ground_tris=[];ground_src=[]
def raster(tris,name,kind):
    k=(tris[:,:,0].max(1)>=lo[0])&(tris[:,:,0].min(1)<=hi[0])&(tris[:,:,2].max(1)>=lo[1])&(tris[:,:,2].min(1)<=hi[1])
    a=tris[k];norm=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nr=np.linalg.norm(norm,axis=1);yy=a[:,:,1];g=(nr>1e-10)&(yy.min(1)>=-.3)&(yy.max(1)<=.28)&(abs(norm[:,1])>=.8*nr)
    if g.any():ground_tris.append(a[g]);ground_src.extend([name]*int(g.sum()))
raw=gzip.decompress((p/'scene.bin.gz').read_bytes())
assert len(raw)==W['vertexBytes']
n=np.ndarray((len(raw)//28,3),dtype='<f4',buffer=raw,strides=(28,4)).copy().reshape(-1,3,3)
flag=np.ndarray((len(raw)//84,),dtype='i1',buffer=raw,offset=15,strides=(84,))
mask=np.ones(len(n),dtype=bool);mask[json.loads((p/'kosen-static-mask.json').read_text())['ids']]=False
raster(n[(flag!=-1)&mask],'native visible retained scene (legacy masks not yet applied to planning raster)','native')
raw=gzip.decompress((p/'edge-scene.bin.gz').read_bytes())
magic,count,opaque,_=struct.unpack_from('<4I',raw)
assert magic==0x32444559 and len(raw)==16+count*64
n=np.ndarray((count,3),dtype='<f4',buffer=raw,offset=16,strides=(64,4)).copy().reshape(-1,3,3)
raster(n,'original exact YED2 edge source (same indexed expanded positions)','edge')
def trs(t=None,q=None,s=None):
    t=np.zeros(3) if t is None else np.array(t);q=np.array([0,0,0,1] if q is None else q);q=q/np.linalg.norm(q);x,y,z,w=q
    R=np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
    M=np.eye(4);M[:3,:3]=R@np.diag(np.ones(3) if s is None else np.broadcast_to(s,(3,)));M[:3,3]=t;return M
def glb(path):
    b=gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes();assert b[:4]==b'glTF';ln,typ=struct.unpack_from('<II',b,12);d=json.loads(b[20:20+ln]);off=20+ln;size,typ=struct.unpack_from('<II',b,off);bb=b[off+8:off+8+size]
    def accessor(i):
        a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dtype=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'}[a['componentType']]);k={'SCALAR':1,'VEC3':3}[a['type']];stride=v.get('byteStride',dtype.itemsize*k);offset=v.get('byteOffset',0)+a.get('byteOffset',0)
        arr=np.ndarray((a['count'],k),dtype=dtype,buffer=bb,offset=offset,strides=(stride,dtype.itemsize)).copy()
        if a.get('normalized'): arr=np.maximum(-1,arr.astype(float)/np.iinfo(dtype).max)
        return arr
    out=[]
    def walk(i,parent):
        nd=d['nodes'][i];m=parent@(np.array(nd['matrix']).reshape(4,4).T if 'matrix'in nd else trs(nd.get('translation'),nd.get('rotation'),nd.get('scale')))
        if 'mesh'in nd:
            for prim in d['meshes'][nd['mesh']]['primitives']:
                assert prim.get('mode',4)==4
                pp=accessor(prim['attributes']['POSITION'])@m[:3,:3].T+m[:3,3];ii=accessor(prim['indices']).ravel() if 'indices'in prim else np.arange(len(pp));out.append(pp[ii].reshape(-1,3,3))
        for k in nd.get('children',[]):walk(k,m)
    for i in d['scenes'][d.get('scene',0)]['nodes']:walk(i,np.eye(4))
    return np.concatenate(out)
models={m['id']:m for m in P['models']};cache={};skipped=[]
for i,o in enumerate(P['instances']):
    m=o['model'];pt=o.get('position',[0,0,0])
    # Large grounded models authored around their local origins must be included even if position is 0,0.
    if m.startswith('nature-'):continue # keep actual existing tree/root colliders, do not turn leaf cards into walls
    if not(-70<=pt[0]<=115 and 0<=pt[2]<=85) and not any(k in m for k in ['district-road','legacy-kosen','arch-kyoto-south','terrain']):continue
    try:
        if m not in cache:
            u=models[m]['url'].split('?')[0];cache[m]=glb(p/'imports'/u)
        M=np.array(o['matrix']).reshape(4,4).T if 'matrix' in o else trs(pt,o.get('quaternion',[0,math.sin(o.get('yaw',0)/2),0,math.cos(o.get('yaw',0)/2)]),o.get('scale',1))
        raster(cache[m]@M[:3,:3].T+M[:3,3],str(i)+':'+m,'import')
    except Exception as e:skipped.append({'instance':i,'model':m,'error':str(e)})

np.savez_compressed('../south-r20/ground-source.npz',tri=np.concatenate(ground_tris),owner=np.array(ground_src))
print('physical ground triangles',sum(len(x)for x in ground_tris),'source skips',skipped)
assert not skipped
