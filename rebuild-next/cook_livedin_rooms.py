#!/usr/bin/env python3
"""Two individually authored 2004 residential/studio visible interiors.
Original source shells, placement and collisions unchanged. Original furniture
geometry, no brands or copied designs. Source CC0 scans from project and
Poly Haven publicly released fabrics; exact bytes pinned. No old GI allowed."""
import argparse,gzip,hashlib,json,math,struct,urllib.request
from pathlib import Path
from collections import defaultdict
import numpy as np
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE={'W4':('arch-house2',522,'58ce7deef947d3323ba664fdcdc60b2fcb4e0267bad6d0893bbaf72f60b180f4'),
        'E5':('arch-house3',525,'2f4aa26670b81bf17ef7170dcc1e02777eebd53153e4386652f7d099e9931b7e')}
WOOD=['1791105a8944bbf7bd06f953ad87c23801eee5391a911cde6e885f688db1551c','a3e549da4d0e91cb51c0f2052b174f12cc7dfeaf87c8433ad44198d0937063bb','7a47ae7b3e057eb8ce217dc36f4a00c7efad34fb2ec14cc3f2b2a4d31dac9bb8']
FAB={'rough_linen':['04897d7611d7390ddf5b2c6f7273f448dfc48341fdbd1f4f207fa30b331d7f57','e2402166d1a489f7414814e69e1836ab672aa24e30bec2d41fea356f81687e53','e1ca6b51ed62834063253e08f8f2e23836aa00d72675b960ddd8e608d9f0c7e6'],'terlenka':['74c4333ed05e133928b0cf6d52e732135c8c0ce6dc8623efa590fb31b90f15c0','05d7152ff680a6699018f5c37456a14e16eb1e70014a79d4d500dfd2e099c8f9','219e2dfab9cd0b25b222b89f302d249edd4e91f7fd749d6a1d8bbb73cb50d772']}
# linear, physically bounded colors; materials 0/1/2 get photographed PBR maps.
MATS=[('Japanese cedar furniture',[.62,.49,.36],.85,0),('Rough linen blue',[.83,.81,.76],.94,0),('Beige woven cloth',[.92,.87,.78],.91,0),('Dark stained timber',[.19,.09,.042],.78,0),('Satin aged ABS silver',[.44,.45,.43],.38,0),('CRT dark face glass',[.037,.045,.05],.17,0),('Dark plastic and rubber',[.052,.055,.051],.67,0),('Warm washi screen',[.84,.79,.66],.94,0),('Cream paper ceramic',[.85,.81,.70],.69,0),('Muted red woven objects',[.29,.086,.055],.91,0),('Grey steel fittings',[.26,.28,.27],.45,.7),('Muted green book covers',[.14,.21,.12],.89,0)]
def maps(site,cache):
 out={'wood':[(site/'imports/facade-model-maps'/(h+'.jpg')).read_bytes()for h in WOOD]}
 assert [H(x)for x in out['wood']]==WOOD
 cache.mkdir(parents=True,exist_ok=True)
 for asset,hashes in FAB.items():
  out[asset]=[]
  for role,expect in zip(('diff','nor_gl','arm'),hashes):
   p=cache/f'{asset}-{role}.jpg'
   if not p.exists():
    with urllib.request.urlopen(f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_{role}_1k.jpg',timeout=60) as r:p.write_bytes(r.read())
   a=p.read_bytes();assert H(a)==expect,(asset,role);out[asset].append(a)
 return out
class Mesh:
 def __init__(self):self.data=defaultdict(list)
 def tri(self,k,p,n=None,want=None):
  p=np.asarray(p,float);v=np.cross(p[1]-p[0],p[2]-p[0]);ln=np.linalg.norm(v)
  if ln<1e-10:return
  if want is not None and v@want<0:p=p[[0,2,1]];v=-v;n=None if n is None else np.asarray(n)[[0,2,1]]
  if n is None:n=np.tile(v/ln,(3,1))
  scale=.26 if k in (1,2) else .55
  ax=int(np.argmax(abs(v)));axes=((2,1),(0,2),(0,1))[ax];uv=p[:,axes]/scale
  if v[ax]<0:uv[:,0]*=-1
  for a,b,c in zip(p,n,uv):self.data[k].append((*a,*b,*c))
 def quad(self,k,a,b,c,d,want):self.tri(k,[a,b,c],want=want);self.tri(k,[a,c,d],want=want)
 def box(self,k,x0,x1,y0,y1,z0,z1):
  p=np.array([(x,y,z)for x in (x0,x1)for y in (y0,y1)for z in (z0,z1)])
  for ids,n in [((0,1,3,2),(-1,0,0)),((4,6,7,5),(1,0,0)),((0,4,5,1),(0,-1,0)),((2,3,7,6),(0,1,0)),((0,2,6,4),(0,0,-1)),((1,5,7,3),(0,0,1))]:
   self.quad(k,*p[list(ids)],n)
 def rounded(self,k,lo,hi,r):
  lo,hi=np.array(lo,float),np.array(hi,float);c=(lo+hi)/2;half=(hi-lo)/2;r=min(r,float(min(half)*.95));inner=half-r
  grid=[-1,-.85,-.5,0,.5,.85,1]
  for ax in range(3):
   u,v=[i for i in range(3)if i!=ax]
   for side in (-1,1):
    want=np.zeros(3);want[ax]=side
    def q(a,b):
     raw=np.zeros(3);raw[ax]=side*half[ax];raw[u]=a*half[u];raw[v]=b*half[v]
     core=np.clip(raw,-inner,inner);n=raw-core;n/=np.linalg.norm(n);return c+core+n*r,n
    for a,b in zip(grid,grid[1:]):
     for f,g in zip(grid,grid[1:]):
      z=[q(a,f),q(b,f),q(b,g),q(a,g)]
      for ids in ((0,1,2),(0,2,3)):self.tri(k,[z[i][0]for i in ids],[z[i][1]for i in ids],want)
 def pipe(self,k,a,b,r,n=16):
  a,b=np.array(a,float),np.array(b,float);d=b-a;d/=np.linalg.norm(d);u=np.cross(d,[0,0,1]if abs(d[2])<.85 else [0,1,0]);u/=np.linalg.norm(u);v=np.cross(d,u)
  for i in range(n):
   t=2*math.pi*i/n;s=2*math.pi*(i+1)/n;q=r*(u*math.cos(t)+v*math.sin(t));p=r*(u*math.cos(s)+v*math.sin(s))
   self.quad(k,a+q,a+p,b+p,b+q,q+p);self.tri(k,[a,a+q,a+p],want=-d);self.tri(k,[b,b+q,b+p],want=d)
 def shelf(self,x0,x1,z0,z1,y0,h,rows=3):
  self.box(0,x0,x0+.028,y0,y0+h,z0,z1);self.box(0,x1-.028,x1,y0,y0+h,z0,z1);self.box(0,x0+.028,x1-.028,y0,y0+h,z0,z0+.025)
  for j in range(rows+1):
   y=y0+j*(h-.025)/rows;self.box(0,x0+.028,x1-.028,y,y+.025,z0+.025,z1)
  for j in range(rows):
   y=y0+.032+j*(h-.025)/rows
   for i in range(5):
    x=x0+.07+i*(x1-x0-.14)/5;w=(x1-x0-.14)/5*.71;t=.13+.035*((i+2*j)%4)
    self.box([8,11,9,6,8][i],x,x+w,y,y+t,z1-.14,z1-.025)
 def shoji(self,x0,x1,z,y0,y1,rows=5,cols=3):
  w=.028;dep=.032
  self.box(3,x0,x0+w,y0,y1,z-dep,z);self.box(3,x1-w,x1,y0,y1,z-dep,z)
  self.box(3,x0+w,x1-w,y0,y0+w,z-dep,z);self.box(3,x0+w,x1-w,y1-w,y1,z-dep,z)
  # Separate infill sheet, not a coplanar decorative grid.
  self.box(7,x0+w,x1-w,y0+w,y1-w,z-.025,z-.020)
  for i in range(1,cols):
   x=x0+(x1-x0)*i/cols;self.box(0,x-.009,x+.009,y0+w,y1-w,z-.016,z)
  for j in range(1,rows):
   y=y0+(y1-y0)*j/rows
   # Horizontal bars segmented between actual vertical bars.
   for i in range(cols):
    a=x0+(x1-x0)*i/cols+(w if i==0 else .009);b=x0+(x1-x0)*(i+1)/cols-(w if i==cols-1 else .009)
    self.box(0,a,b,y-.009,y+.009,z-.016,z)
 def crt(self,x,y,z,w,h,depth):
  # Generic early-2000s thick CRT housing, rounded face and real vents.
  lo=(x-w/2,y,z-depth);hi=(x+w/2,y+h,z)
  self.rounded(4,lo,hi,.045);self.rounded(6,(x-w*.44,y+h*.12,z-.012),(x+w*.44,y+h*.89,z+.014),.012)
  self.rounded(5,(x-w*.40,y+h*.17,z+.016),(x+w*.40,y+h*.84,z+.038),.010)
  for i in range(7):
   u=x-w*.28+i*w*.093;self.box(6,u,u+w*.045,y+h*.94,y+h*.947,z-depth*.62,z-depth*.18)
  for i in range(3):
   u=x+w*.20+i*w*.065;self.rounded(6,(u,y+h*.04,z+.001),(u+w*.035,y+h*.088,z+.014),.005)
 def curtain(self,x0,x1,y0,y1,z):
  # Pleated physical fabric, hem and rod, double surface via material.
  self.pipe(10,(x0-.06,y1+.025,z),(x1+.06,y1+.025,z),.012,12)
  for i in range(32):
   a=x0+(x1-x0)*i/32;b=x0+(x1-x0)*(i+1)/32
   zz=lambda x:z+.033*math.sin((x-x0)/(x1-x0)*math.pi*14)
   self.quad(2,(a,y0,zz(a)),(b,y0,zz(b)),(b,y1,zz(b)),(a,y1,zz(a)),[0,0,1])
 def home(self):
  # W4: front living room on right, consistent with exact partition x≈-.24
  # and front glazing x≈-.25..1.88; rear room screened but accessible.
  y=.196
  self.shoji(.62,1.45,-3.60,y,2.37);self.shoji(1.46,2.28,-3.60,y,2.37)
  # Low TV cabinet, drawers and pulls. Display points toward window.
  self.box(0,.12,.93,y,y+.32,-3.30,-2.92);self.rounded(3,(.075,y+.32,-3.34),(.98,y+.365,-2.88),.018)
  for i in range(2):
   x=.15+i*.39;self.box(3,x,x+.35,y+.07,y+.275,-2.919,-2.899);self.pipe(10,(x+.11,y+.185,-2.884),(x+.25,y+.185,-2.884),.010,12)
  self.crt(.535,y+.365,-2.91,.61,.46,.37)
  # Worn low lounge seat in front-side room, actual rounded upholstery and legs.
  for x,z in [(1.80,-1.53),(2.09,-1.53),(1.80,-2.48),(2.09,-2.48)]:self.box(3,x-.03,x+.03,y,y+.13,z-.03,z+.03)
  self.rounded(1,(1.68,y+.12,-2.59),(2.23,y+.40,-1.40),.065)
  self.rounded(1,(2.07,y+.34,-2.55),(2.29,y+.88,-1.43),.08)
  self.rounded(1,(1.67,y+.32,-2.63),(2.16,y+.64,-2.43),.05)
  self.rounded(2,(1.69,y+.38,-1.60),(2.05,y+.61,-1.42),.075)
  # Actual low rounded tea table, cup/plate, little paper stacks.
  for x,z in [(.28,-1.77),(.99,-1.77),(.28,-2.26),(.99,-2.26)]:self.pipe(3,(x,y,z),(x,y+.30,z),.027,16)
  self.rounded(0,(.18,y+.28,-2.36),(1.09,y+.345,-1.67),.025)
  self.pipe(8,(.78,y+.347,-1.91),(.78,y+.37,-1.91),.045,24);self.pipe(9,(.78,y+.37,-1.91),(.78,y+.445,-1.91),.029,24)
  self.box(8,.30,.55,y+.347,y+.362,-2.23,-2.04);self.box(11,.32,.53,y+.362,y+.374,-2.21,-2.06)
  self.rounded(2,(.18,y,-1.53),(.60,y+.07,-1.13),.045)
  self.rounded(1,(.76,y,-1.51),(1.18,y+.075,-1.11),.045)
  # Partial window curtain at right, no cover-over-window opaque panel.
  self.curtain(1.46,1.86,.72,2.10,-1.10)
  return self
 def studio(self):
  y=.215
  # E5: independent workspace visible through broad right window, existing
  # rear bookcases stay. A physical screen across rear right gives depth.
  self.shoji(1.24,2.21,-4.40,y,2.36);self.shoji(2.22,3.19,-4.40,y,2.36)
  # Work desk, authentic thick CRT monitor and keyboard, no branding.
  for x,z in [(.26,-1.90),(2.46,-1.90),(.26,-2.68),(2.46,-2.68)]:
   self.box(10,x-.035,x+.035,y,y+.71,z-.035,z+.035)
  self.rounded(0,(.16,y+.70,-2.78),(2.56,y+.75,-1.80),.018)
  self.crt(.83,y+.75,-2.43,.53,.42,.43)
  self.rounded(4,(.46,y+.753,-2.17),(1.18,y+.797,-1.94),.018)
  for row in range(5):
   for col in range(14):
    x=.48+col*.046;z=-2.15+row*.04
    self.box(6,x,x+.038,y+.797,y+.812,z,z+.032)
  self.rounded(6,(1.32,y+.753,-2.04),(1.40,y+.80,-1.92),.018)
  # Paper trays, camera-like dark equipment and lenses, original silhouette.
  for i in range(3):
   self.box(8,1.72,2.15,y+.752+i*.014,y+.764+i*.014,-2.42,-2.10)
  self.rounded(6,(2.16,y+.75,-2.72),(2.43,y+.94,-2.46),.022)
  self.pipe(6,(2.29,y+.84,-2.46),(2.29,y+.84,-2.34),.061,24)
  self.pipe(5,(2.29,y+.84,-2.34),(2.29,y+.84,-2.328),.049,24)
  # Wheeled task chair with rounded cushion and bent base supports.
  self.pipe(10,(1.18,y+.12,-1.35),(1.18,y+.46,-1.35),.029,20)
  for i in range(5):
   ang=i*2*math.pi/5;x=1.18+.28*math.cos(ang);z=-1.35+.28*math.sin(ang)
   self.pipe(10,(1.18,y+.12,-1.35),(x,y+.07,z),.019,12)
   self.rounded(6,(x-.04,y,z-.028),(x+.04,y+.07,z+.028),.012)
  self.rounded(1,(.90,y+.45,-1.58),(1.46,y+.55,-1.10),.05)
  self.pipe(10,(1.18,y+.49,-1.09),(1.18,y+.98,-1.09),.023,16)
  self.rounded(1,(.94,y+.68,-1.13),(1.43,y+1.12,-1.02),.07)
  self.shelf(2.75,3.72,-3.90,-3.47,y,1.64,4)
  # Separate left-front drafting/display bench and a stack of print samples.
  self.box(0,-3.45,-3.40,y,y+.77,-2.46,-1.57);self.box(0,-1.83,-1.78,y,y+.77,-2.46,-1.57)
  self.rounded(0,(-3.48,y+.76,-2.51),(-1.75,y+.81,-1.52),.017)
  for i in range(4):self.box([8,11,8,9][i],-3.18,-2.70,y+.812+i*.018,y+.828+i*.018,-2.27,-1.90)
  self.curtain(-3.48,-3.07,.61,2.23,-1.01)
  return self
def render(site,out,cache):
 maps0=maps(site,cache);placement=json.loads((site/'imports/placements.json').read_text())
 out.mkdir(parents=True,exist_ok=True)
 for name,(mid,ordinal,source)in SOURCE.items():
  model=next(x for x in placement['models']if x['id']==mid);assert model['sourceSha256']==source and placement['instances'][ordinal]['model']==mid
  source_bytes=gzip.decompress((site/'imports'/model['url'].split('?')[0]).read_bytes());assert H(source_bytes)==source
  m=Mesh().home()if name=='W4'else Mesh().studio();d={'asset':{'version':'2.0','generator':'Yomichi original 2004 lived-in rooms'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'materials':[],'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]};buf=bytearray()
  def view(data,target=None):
   buf.extend(b'\0'*(-len(buf)%4));q={'buffer':0,'byteOffset':len(buf),'byteLength':len(data)}
   if target:q['target']=target
   i=len(d['bufferViews']);d['bufferViews'].append(q);buf.extend(data);return i
  def acc(a,t):
   i=len(d['accessors']);a=np.asarray(a,dtype='<f4');d['accessors'].append({'bufferView':view(a.tobytes(),34962),'componentType':5126,'count':len(a),'type':t,'min':a.min(0).tolist(),'max':a.max(0).tolist()});return i
  for i,(label,col,rough,metal)in enumerate(MATS):
   mat={'name':label,'pbrMetallicRoughness':{'baseColorFactor':[*col,1],'metallicFactor':metal,'roughnessFactor':rough}}
   if i==2:mat['doubleSided']=True
   if i<3:
    asset=['wood','rough_linen','terlenka'][i]
    for j,data in enumerate(maps0[asset]):
     im=len(d['images']);d['images'].append({'name':asset+[' diffuse',' nor_gl',' ARM'][j],'mimeType':'image/jpeg','bufferView':view(data),'extras':{'yomichiRaster':{'id':H(data),'refs':{}}}});ti=len(d['textures']);d['textures'].append({'source':im,'sampler':0})
     if j==0:mat['pbrMetallicRoughness']['baseColorTexture']={'index':ti}
     if j==1:mat['normalTexture']={'index':ti,'scale':.45 if i==0 else .65}
     if j==2:mat['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':ti};mat['occlusionTexture']={'index':ti,'strength':.55}
   d['materials'].append(mat)
  count=0;bounds=[];by={}
  for k,vs in sorted(m.data.items()):
   a=np.asarray(vs,dtype='<f4');pos=a[:,:3];tri=pos.astype(float).reshape(-1,3,3);A=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
   assert np.min(A)>1e-10,(name,k,A.min())
   assert len({tuple(sorted(map(tuple,t)))for t in tri})==len(tri),(name,k,'duplicate triangle')
   assert np.all(np.isfinite(a));d['meshes'][0]['primitives'].append({'attributes':{'POSITION':acc(pos,'VEC3'),'NORMAL':acc(a[:,3:6],'VEC3'),'TEXCOORD_0':acc(a[:,6:],'VEC2')},'material':k,'mode':4});count+=len(tri);by[MATS[k][0]]=len(tri);bounds.extend(pos.tolist())
  b=np.asarray(bounds);lo,hi=b.min(0),b.max(0);limit=[[-2.31,.18,-7.06],[2.31,2.5,-.95]] if name=='W4' else [[-3.99,.2,-8.8],[3.99,2.5,-.97]]
  assert np.all(lo>=np.array(limit[0])-1e-5)and np.all(hi<=np.array(limit[1])+1e-5),(name,lo,hi)
  buf.extend(b'\0'*(-len(buf)%4));d['buffers']=[{'byteLength':len(buf)}];j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf;z=gzip.compress(raw,6,mtime=0)
  stem=name.lower()+'-interior';(out/f'{stem}.glb.gz').write_bytes(z);report={'schema':'yomichi/livedin-original-room/1','name':name,'sourceModel':mid,'ordinal':ordinal,'sourceGLBSHA256':source,'placement':placement['instances'][ordinal],'collisionSHA256':H((site/'world.json').read_bytes()),'glbSHA256':H(raw),'packedSHA256':H(z),'packedBytes':len(z),'triangles':count,'materialTriangles':by,'bounds':[lo.tolist(),hi.tolist()],'assetSources':{'wood':WOOD,'fabrics':FAB},'scope':'Visible private interior furnishing; source building and collision unchanged; no entry or GI approval.'};(out/f'{stem}.json').write_text(json.dumps(report,indent=2)+'\n');print(name,count,lo,hi,H(raw))
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('site',type=Path);q.add_argument('--out',type=Path,required=True);q.add_argument('--cache',type=Path,required=True);a=q.parse_args();render(a.site,a.out,a.cache)
