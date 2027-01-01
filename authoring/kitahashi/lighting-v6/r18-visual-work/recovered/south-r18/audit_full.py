import numpy as np, json, gzip, struct, math, pathlib, hashlib, io,base64
from PIL import Image,ImageDraw
from scipy.ndimage import binary_dilation, label
p=pathlib.Path('.');W=json.loads((p/'world.json').read_text());P=json.loads((p/'imports/placements.json').read_text());L=json.loads((p/'edge-layout.json').read_text())
# X/Z metres; actual eye fixed 1.605. Conservative planning raster, not replacement collision by itself.
lo=np.array([-115.,-100.]);hi=np.array([115.,105.]);pitch=.15
shape=(int(round((hi[1]-lo[1])/pitch)),int(round((hi[0]-lo[0])/pitch)))
ground=np.zeros(shape,bool);native=np.zeros(shape,bool);edge=np.zeros(shape,bool);imp=np.zeros(shape,bool);source=[];grounds={k:np.zeros(shape,bool) for k in ['native','edge','import']}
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
def raster(tris,name,kind):
    global ground,native,edge,imp
    k=(tris[:,:,0].max(1)>=lo[0])&(tris[:,:,0].min(1)<=hi[0])&(tris[:,:,2].max(1)>=lo[1])&(tris[:,:,2].min(1)<=hi[1])
    a=tris[k];gim=im();bim=im();gd=ImageDraw.Draw(gim);bd=ImageDraw.Draw(bim)
    norm=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nr=np.linalg.norm(norm,axis=1);valid=nr>1e-10
    yy=a[:,:,1];g=valid&(yy.min(1)>=-.3)&(yy.max(1)<=.28)&(abs(norm[:,1])>=.8*nr)
    for t in a[g]:gd.polygon([coord(q[[0,2]]) for q in t],fill=1)
    bs=valid&(yy.max(1)>.24)&(yy.min(1)<1.605)
    n=0
    for t in a[bs]:
        poly=clip(clip(list(t),1,.24,True),1,1.605,False)
        if len(poly)<2:continue
        xy=[coord(q[[0,2]]) for q in poly];bd.polygon(xy,fill=1) if len(xy)>=3 else bd.line(xy,fill=1,width=1);n+=1
    ground|=np.asarray(gim,dtype=bool);grounds[kind]|=np.asarray(gim,dtype=bool)
    if kind=='native':native|=np.asarray(bim,dtype=bool)
    elif kind=='edge':edge|=np.asarray(bim,dtype=bool)
    else:imp|=np.asarray(bim,dtype=bool)
    source.append({'name':name,'inputTriangles':len(tris),'intersectingXZ':len(a),'groundTriangles':int(g.sum()),'heightClippedObstaclePolygons':n})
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
    if m.startswith('nature-'):continue # retained old root colliders; outside-core imported vegetation still needs individual root review
    if not(-160<=pt[0]<=160 and -150<=pt[2]<=150) and not any(k in m for k in ['district-road','legacy-kosen','arch-kyoto-south','terrain']):continue
    try:
        if m not in cache:
            u=models[m]['url'].split('?')[0];cache[m]=glb(p/'imports'/u)
        M=np.array(o['matrix']).reshape(4,4).T if 'matrix' in o else trs(pt,o.get('quaternion',[0,math.sin(o.get('yaw',0)/2),0,math.cos(o.get('yaw',0)/2)]),o.get('scale',1))
        raster(cache[m]@M[:3,:3].T+M[:3,3],str(i)+':'+m,'import')
    except Exception as e:skipped.append({'instance':i,'model':m,'error':str(e)})
# Existing actual physics rectangles; include posts in test, independent of mesh obstacles.
solid=im();dr=ImageDraw.Draw(solid)
for x,z,w,d,h,y,*_ in W['solids']:
    if y>=1.6 or h<=.24:continue
    dr.rectangle([coord([x-w/2,z-d/2]),coord([x+w/2,z+d/2])],fill=1)
solid=np.asarray(solid,dtype=bool)
Y,X=np.ogrid[-3:4,-3:4];foot=(X*X+Y*Y)<=2.2**2
occupied=native|edge|imp|solid
clearance=binary_dilation(occupied,structure=foot)
centersX=lo[0]+(np.arange(shape[1])+.5)*pitch;centersZ=lo[1]+(np.arange(shape[0])+.5)*pitch
xx,zz=np.meshgrid(centersX,centersZ)
oldmask=(xx>=-16)&(xx<=16)&(zz<=25.75)&(zz>=-44)
for a,b in zip(W['walkLoop'],W['walkLoop'][1:]):
    dx=b[0]-a[0];dz=b[1]-a[1];t=np.clip(((xx-a[0])*dx+(zz-a[1])*dz)/(dx*dx+dz*dz),0,1);oldmask|=(xx-a[0]-t*dx)**2+(zz-a[1]-t*dz)**2<3.65**2
for x,z,r in W['extraWalk']:oldmask|=(xx-x)**2+(zz-z)**2<r*r
# Road center traces are the level artist's actual published route geometry, not arbitrary larger rectangular limits.
road=np.zeros(shape,bool)
for r in L['roads']:
    for a,b in zip(r['points'],r['points'][1:]):
        ax,az=a;bx,bz=b;dx=bx-ax;dz=bz-az;t=np.clip(((xx-ax)*dx+(zz-az)*dz)/(dx*dx+dz*dz),0,1)
        road|=(xx-ax-dx*t)**2+(zz-az-dz*t)**2<=(r['width']/2)**2
safe=ground&~clearance
obs=Image.new('RGB',(shape[1],shape[0]),'#191a20');arr=np.asarray(obs).copy()
arr[ground]=[140,125,95];arr[road&ground]=[111,153,185];arr[oldmask&ground]=[154,180,130];arr[safe&road&~oldmask]=[33,190,150];arr[native]=[110,65,60];arr[edge]=[130,67,110];arr[imp]=[200,120,60];arr[solid]=[115,23,23]
out=Image.fromarray(arr).resize((shape[1]*2,shape[0]*2),Image.Resampling.NEAREST);d=ImageDraw.Draw(out)
for x,z in [(10.55399,25.75517),(.74951,25.74818)]:
    a,b=coord([x,z]);d.ellipse((a*2-5,b*2-5,a*2+5,b*2+5),fill='#ffff00',outline='black')
out.resize((1533,1367),Image.Resampling.NEAREST).save('../south-r18/full-map.png')
def cell(x,z):
    a,b=(np.array([x,z])-lo)/pitch;i,j=int(b),int(a)
    if not(0<=i<shape[0] and 0<=j<shape[1]):return {}
    return {'x':x,'z':z,'ground':bool(ground[i,j]),'clearance':not bool(clearance[i,j]),'road':bool(road[i,j]),'oldMask':bool(oldmask[i,j]),'native':bool(native[i,j]),'edge':bool(edge[i,j]),'import':bool(imp[i,j]),'solid':bool(solid[i,j])}
lines=[[cell(x,float(z)) for z in np.arange(24,34,.25)] for x in [.75,0.,10.55]]
result={'candidate':'d5d425666b0a030978facd21beae9e5c5435e55e','pitch':pitch,'originXZ':lo.tolist(),'source':source,'skipped':skipped,'oldMaskRoadCells':int((road&oldmask&safe).sum()),'additionalSafeRoadCells':int((road&~oldmask&safe).sum()),'lines':lines,'caveats':['Conservative 10cm height-clipped triangle raster, not a final continuous collision/navmesh. Native legacy ID mask not applied; inspect any false obstacles. Imported foliage excluded only where existing physical colliders used. Exact material alpha and low steps not classified. Missing ground, slope or HEAD-level visual source prevent release.']}
np.savez_compressed('../south-r18/full-raster.npz',ground=ground,native=native,edge=edge,imp=imp,solid=solid,road=road,safe=safe,oldmask=oldmask,lo=lo,pitch=pitch,**{'ground_'+k:v for k,v in grounds.items()})
pathlib.Path('../south-r18/full-audit.json').write_text(json.dumps(result,indent=2));print('raster complete',len(source),'sources',skipped,flush=True)

