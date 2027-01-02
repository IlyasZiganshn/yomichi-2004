#!/usr/bin/env python3
"""Original, unbranded period appliance geometry; exact legacy face replacement.

Authoring candidate only: no change to collision or pre-existing physical bake.
Inputs: immutable native scene and original authoring source, never reference photos.
"""
import argparse, gzip, hashlib, json, math, struct
from pathlib import Path
from collections import defaultdict
import numpy as np

SOURCE='ee645dba5891f301edf5784333a710a27c46da75970ce8b68b36881441294277'
NATIVE='82896e06a00b4c04fbf699acbfcdc110d3df520a1e7d1689a1327e684639e343'
PREFIX=('E3 Hinata laundry | coin washing machines','E3 Hinata laundry | stacked commercial dryers')
Z=(-9.205,-8.415,-7.625,-6.835,-6.065,-5.295,-4.575)
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(v,m):
    if not v: raise ValueError(m)
def key(points):
    return tuple(sorted(struct.pack('<3f',*p) for p in points))
def source_faces(street, native):
    require(sha(street)==SOURCE,'wrong authoring source')
    require(sha(native)==NATIVE,'wrong native geometry')
    target={}
    for v,n,c,name,*_ in json.loads(gzip.decompress(street))['geo']:
        if not name.startswith(PREFIX): continue
        for idx in ((0,1,2),(0,2,3)):
            t=np.array([v[j] for j in idx])
            if len(set(map(tuple,t)))<3 or np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))<1e-14: continue
            k=key(t);require(k not in target,'ambiguous authored face');target[k]=name
    ids=[]
    for i in range(len(native)//84):
        k=key([struct.unpack_from('<3f',native,i*84+28*j) for j in range(3)])
        if k in target:
            ids.append(i);target.pop(k)
    require(not target and ids==list(range(29496,33276)),'exact face map changed')
    return ids
# Linear reflectance, not sRGB pigment values; metal baseColor is conductor reflectance.
SPECS=[
 ('enamel warm ivory',[.72,.69,.61,1],.32,0),('enamel cool ivory',[.67,.69,.68,1],.36,0),
 ('dryer enamel',[.58,.60,.57,1],.38,0),('brushed stainless',[.64,.66,.67,1],.31,.95),
 ('polished steel lip',[.81,.83,.84,1],.19,1),('rubber gasket',[.024,.025,.023,1],.77,0),
 ('powder coat toe',[.16,.17,.16,1],.45,0),('recess',[.021,.023,.025,1],.61,0),
 ('period fascia dark',[.12,.18,.20,1],.42,0),('lamp inactive',[.18,.055,.028,1],.39,0),
 ('embossed label',[.73,.71,.58,1],.55,0),('curved glass',[.80,.86,.89,.14],.10,0),
 ('drum shadow backing',[.24,.25,.26,1],.43,.75),
 ('small faded blue badge',[.09,.22,.28,1],.39,0)]
def material(i,s):
    name,col,rough,metal=s
    m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':col,'metallicFactor':metal,'roughnessFactor':rough}}
    if i==11: m.update(alphaMode='BLEND',doubleSided=True)
    return m
class Mesh:
    def __init__(self,z,y):
        self.z=z;self.y=y;self.data=defaultdict(list)
    def p(self,x,y,z):return (5.8+x,self.y+y,self.z+z)
    def tri(self,m,a,b,c,n=None):
        a,b,c=map(np.array,(a,b,c));v=np.cross(b-a,c-a);length=np.linalg.norm(v)
        require(length>1e-11,'degenerate face')
        if n is not None and np.dot(v,n)<0: b,c=c,b;v=-v
        v=v/length
        for p in (a,b,c):self.data[m].append((*self.p(*p),*v))
    def quad(self,m,a,b,c,d,n=None):
        self.tri(m,a,b,c,n);self.tri(m,a,c,d,n)
    def box(self,m,x0,x1,y0,y1,z0,z1):
        p=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
        for ids,n in [((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))]:
            self.quad(m,*(p[i] for i in ids),n)
    def ring(self,m,profile,cy=.398,cz=0,segments=96,radial=None):
        def point(x,r,a):return (x,cy+r*math.cos(a),cz+r*math.sin(a))
        for (x,r),(xx,rr) in zip(profile,profile[1:]):
            for i in range(segments):
                a,b=2*math.pi*i/segments,2*math.pi*(i+1)/segments
                normal=radial(a,b) if radial else None
                self.quad(m,point(x,r,a),point(x,r,b),point(xx,rr,b),point(xx,rr,a),normal)
    def disk(self,m,x,r,cy,cz,side=-1,segments=48):
        for i in range(segments):
            a,b=2*math.pi*i/segments,2*math.pi*(i+1)/segments
            self.tri(m,(x,cy,cz),(x,cy+r*math.cos(a),cz+r*math.sin(a)),(x,cy+r*math.cos(b),cz+r*math.sin(b)),(side,0,0))
    def front(self,m):
        # Aperture extends through the front. Angular sample includes every rectangle corner.
        cy=.398;lo=.035;hi=.865;half=.343;r=.246
        angles=sorted(set([i*2*math.pi/96 for i in range(96)]+[math.atan2(z,y-cy)%(2*math.pi) for y in (lo,hi) for z in (-half,half)]))
        def point(a):
            dy,dz=math.cos(a),math.sin(a)
            t=min((hi-cy)/dy if dy>1e-10 else (lo-cy)/dy if dy<-1e-10 else 999,half/abs(dz) if abs(dz)>1e-10 else 999)
            return (0,cy+r*dy,r*dz),(0,cy+t*dy,t*dz)
        for i,a in enumerate(angles):
            b=angles[(i+1)%len(angles)]
            p,q=point(a);u,v=point(b);self.quad(m,p,u,v,q,(-1,0,0))
    def drum(self):
        # Perforated cylindrical sheet with actual open holes, not painted black circles.
        # Hole grid in unrolled wall coordinates, mapped onto the exact cylinder.
        r=.211;cy=.398;ax0=.073;ax1=.49;na=64;nx=9
        def p(x,a):return (x,cy+r*math.cos(a),r*math.sin(a))
        for j in range(nx):
            x0=ax0+(ax1-ax0)*j/nx;x1=ax0+(ax1-ax0)*(j+1)/nx
            for i in range(na):
                a0=2*math.pi*i/na;a1=2*math.pi*(i+1)/na
                xc=(x0+x1)/2;ac=(a0+a1)/2;rx=.0044;ra=.0044/r
                corners=[(x0,a0),(x1,a0),(x1,a1),(x0,a1)]
                # 8 vertices around the perforation, connected to rectangular cell.
                outer=[]
                for k in range(4):
                    u,v=corners[k],corners[(k+1)%4];outer.extend([u,((u[0]+v[0])/2,(u[1]+v[1])/2)])
                hole=[]
                for x,a in outer:
                    ang=math.atan2((a-ac)/(a1-a0),(x-xc)/(x1-x0))
                    hole.append((xc+rx*math.cos(ang),ac+ra*math.sin(ang)))
                for k in range(8):
                    l=(k+1)%8;n=(0,-math.cos(ac),-math.sin(ac))
                    self.quad(3,p(*outer[k]),p(*outer[l]),p(*hole[l]),p(*hole[k]),n)
        self.disk(3,.49,.211,cy,0)
        # Three folded lifters, triangular cross sections mounted inward.
        for i in range(3):
            a=2*math.pi*i/3+.22
            def q(x,r,d):return (x,cy+r*math.cos(a+d),r*math.sin(a+d))
            A=[q(.10,.211,-.12),q(.10,.173,0),q(.10,.211,.12)]
            B=[q(.46,.211,-.12),q(.46,.173,0),q(.46,.211,.12)]
            self.tri(3,*A,(-1,0,0));self.tri(3,*B,(1,0,0))
            for j in range(2):self.quad(3,A[j],B[j],B[j+1],A[j+1],(0,-math.cos(a),-math.sin(a)))
        # Separate recessed outer tub visible through perforations.
        self.ring(12,[(.067,.227),(.501,.227)],radial=lambda a,b:(0,-math.cos((a+b)/2),-math.sin((a+b)/2)))
        self.disk(12,.505,.227,cy,0)
    def build(self,finish,i,dryer):
        # Cabinet shell, open front. Body retains original 0.66 x 0.90 x 0.72 m envelope.
        self.box(finish,.008,.66,.035,.865,-.36,-.343);self.box(finish,.008,.66,.035,.865,.343,.36)
        self.box(finish,.008,.66,.865,.9,-.36,.36);self.box(6,.008,.66,0,.035,-.36,.36)
        self.box(finish,.637,.66,.035,.865,-.343,.343)
        self.front(finish)
        # Pressed edge sections closing the 8mm setback without an opaque front.
        self.box(finish,0,.008,.035,.865,-.36,-.343);self.box(finish,0,.008,.035,.865,.343,.36)
        self.box(finish,0,.008,.865,.9,-.36,.36);self.box(6,0,.008,0,.035,-.36,.36)
        self.ring(3,[(.002,.246),(.002,.257),(-.016,.260),(-.034,.255),(-.047,.242)])
        self.ring(4,[(-.047,.242),(-.053,.233),(-.050,.225),(-.038,.219)])
        self.ring(5,[(-.038,.219),(-.022,.214),(.015,.216),(.038,.211),(.073,.211)])
        self.drum()
        # One curved thin glass surface; visibly transparent, not fake opaque disk.
        self.ring(11,[(-.034,.219),(-.022,.188),(.002,.135),(.018,.07)],radial=lambda a,b:(-1,0,0))
        self.disk(11,.018,.07,.398,0,segments=96)
        # Mechanical door latch, screws, coin acceptor, simple pre-2004 timer.
        self.box(7,-.055,-.032,.34,.46,.218,.257)
        self.box(3,-.082,-.056,.345,.455,.23,.251)
        self.box(8,-.016,.0,.735,.846,-.319,.319)
        self.box(13,-.019,-.016,.779,.831,-.303,-.205)
        self.box(10,-.020,-.019,.793,.809,-.289,-.220)
        self.box(7,-.025,-.016,.765,.827,-.143,.015)
        # Inactive timer red numerals: seven-segment 0 and 8, each physical segment.
        segs=[(.0,.020,.018,.022),(.018,.022,.002,.018),(.018,.022,-.016,0),(.0,.020,-.020,-.016),(-.004,.0,-.016,0),(-.004,.0,.002,.018),(.0,.020,-.002,.002)]
        for k in range(2):
            zz=-.113+.064*k
            for ar,(a,b,c,d) in enumerate(segs):
                if k==0 and ar==6:continue
                self.box(9,-.026,-.025,.795+c,.795+d,zz+a,zz+b)
        self.box(3,-.026,-.016,.753,.836,.077,.179)
        self.box(7,-.028,-.026,.782,.82,.119,.124)
        self.box(6,-.031,-.016,.752,.775,.105,.151)
        self.box(13,-.019,-.016,.765,.819,.225,.3)
        self.box(10,-.021,-.019,.784,.795,.24,.285)
        for y in (.074,.704):
            for z in (-.31,.31):
                self.disk(3,-.001,.005,y,z,segments=12)
        # Dryers have vertical intake slots; washer fronts have separate low service flap.
        if dryer:
            self.box(6,-.002,0,.039,.099,-.235,.235)
            for j in range(18):self.box(7,-.003,-.002,.046,.092,-.224+j*.025,-.213+j*.025)
        else:
            self.box(6,-.003,0,.045,.102,-.24,.24)
            self.box(finish,-.004,-.003,.051,.096,-.23,.23)
        return self
def glb(meshes):
    d={'asset':{'version':'2.0','generator':'Yomichi original Hinata appliance cook 1'},'scene':0,'scenes':[{'nodes':list(range(len(meshes)))}],
       'nodes':[],'meshes':[],'materials':[material(i,s) for i,s in enumerate(SPECS)],'buffers':[],'bufferViews':[],'accessors':[]}
    buf=bytearray();counts=defaultdict(int);bounds=[]
    def add(a):
        idx=len(d['bufferViews']);raw=a.astype('<f4').tobytes();d['bufferViews'].append({'buffer':0,'byteOffset':len(buf),'byteLength':len(raw),'target':34962});buf.extend(raw)
        j=len(d['accessors']);d['accessors'].append({'bufferView':idx,'componentType':5126,'count':len(a),'type':'VEC3','min':a.min(axis=0).tolist(),'max':a.max(axis=0).tolist()});return j
    for i,m in enumerate(meshes):
        prim=[]
        for k,vs in sorted(m.data.items()):
            a=np.array(vs,dtype=np.float32);require(np.isfinite(a).all(),'nonfinite')
            p=a[:,:3];n=a[:,3:];t=p.reshape(-1,3,3);cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);require((np.linalg.norm(cross,axis=1)>1e-11).all(),'float32 degeneracy')
            require((np.einsum('ij,ij->i',cross,n[::3])>0).all(),'winding')
            prim.append({'attributes':{'POSITION':add(p),'NORMAL':add(n)},'material':k,'mode':4});counts[SPECS[k][0]]+=len(a)//3;bounds+=p.tolist()
        d['meshes'].append({'name':f'appliance {i+1}','primitives':prim});d['nodes'].append({'mesh':i,'name':f'Hinata original unit {i+1}'})
    d['buffers']=[{'byteLength':len(buf)}]
    j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=bytes(buf);b+=b'\0'*(-len(b)%4)
    payload=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b
    bounds=np.array(bounds)
    return payload,dict(counts),[bounds.min(axis=0).tolist(),bounds.max(axis=0).tolist()]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--street',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    native=gzip.decompress((a.root/'scene.bin.gz').read_bytes());ids=source_faces(a.street.read_bytes(),native)
    require(not set(ids).intersection(json.loads((a.root/'kosen-static-mask.json').read_text())['ids']),'replacement overlaps old mask')
    meshes=[Mesh(z,.16).build(i%2,i,False) for i,z in enumerate(Z)]+[Mesh(z,1.075).build(2,i,True) for i,z in enumerate((-9.175,-8.355))]
    raw,counts,bounds=glb(meshes);packed=gzip.compress(raw,mtime=0);a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'hinata-machines.glb.gz').write_bytes(packed)
    meta={'schema':'yomichi/hinata-art-candidate/1','authoringSourceSHA256':SOURCE,'nativeRawSHA256':NATIVE,'sourceFaceIDs':ids,
          'sourceFaces':len(ids),'sourceCollisionSHA256':sha((a.root/'world.json').read_bytes()),'glbSHA256':sha(raw),'packedSHA256':sha(packed),'packedBytes':len(packed),'units':9,'triangles':sum(counts.values()),'materialTriangles':counts,'bounds':bounds,
          'periodReference':['https://aqua-has.com/biz/coinlaundry/product/old/','https://aqua-has.com/lp/technology/'],'scope':'Original unbranded 2004-inspired candidate; no external textures, unchanged collision; direct-light comparison only; requires fresh optical bake after acceptance'}
    (a.out/'hinata-replacement.json').write_text(json.dumps(meta,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in meta.items() if k!='sourceFaceIDs'},indent=2))
if __name__=='__main__':main()
