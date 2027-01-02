#!/usr/bin/env python3
"""Original source-supported residential frontage improvement, separate QA asset.
Six individual plot treatments, physically measured frontage depth, no road edits.
"""
import argparse,gzip,hashlib,json,math,struct,urllib.request
from pathlib import Path
import numpy as np
from cook_west_lane import Terrain,District,ROOT,LOTS,clear,MATS,H
GRAVEL=['4e6ff82988506676cfd8a79ac3e2964af239764c0064d4566040167704c4838d','a3544e4aa7612a0bf0ea4890093b60c9f360234855d389bb9d408d29b90a7131','4f0d5b3e41cbf7f527dae5cc061778d173263a03ac0ef0756e89ebdefe232854']
# Local material IDs use an exact subset, no new arbitrary texture pictures.
MAT=[MATS[1],MATS[2],MATS[7],MATS[12],('CC0 gravel floor',[.82,.79,.74],1,0,GRAVEL,'gravel_floor',1.5)]
class Yard(District):
 def tri(self,k,p,n=None,want=None):
  # District uses original MATS metric UV; remap the local role then restore.
  old=len(self.data[k]);super().tri(k,p,n,want)
  for i in range(old,len(self.data[k])):
   a=list(self.data[k][i]);v=np.array(a[3:6]);ax=int(np.argmax(abs(v)));axes=((2,1),(0,2),(0,1))[ax];a[6]=a[axes[0]]/MAT[k][-1]*(-1 if v[ax]<0 else 1);a[7]=a[axes[1]]/MAT[k][-1];self.data[k][i]=tuple(a)
def cook(site,out,cache,road):
 raw=(site/'manifest.sha256.json').read_bytes();assert H(raw)==ROOT
 manifest=json.loads(raw);place=json.loads((site/'imports/placements.json').read_bytes());world=json.loads((site/'world.json').read_bytes());terrain=Terrain(site,manifest,place)
 r=json.loads(road.read_text());assert r['glbSHA256']=='de986f371d4e73d6586ec7d75a0096d4264fa2216cefb303ed876ea33f00c06f'
 route=np.array(r['centerRoute'])[:,[0,2]];delta=np.diff(route,axis=0);den=np.sum(delta*delta,axis=1)
 def distance(x,z):
  v=np.array([x,z])-route[:-1];t=np.clip(np.sum(v*delta,axis=1)/den,0,1)
  return float(np.linalg.norm(v-t[:,None]*delta,axis=1).min())
 mesh=Yard();rec=[];plants=[]
 # True source ground draped gravel and paths. Adjacent non-overlapping
 # rectangles; every vertex checked against pavement width + 12cm.
 def surface(k,x0,x1,z0,z1,raiseY):
  if x1-x0<.025 or z1-z0<.025:return
  xs=np.linspace(x0,x1,math.ceil((x1-x0)/.22)+1);zs=np.linspace(z0,z1,math.ceil((z1-z0)/.22)+1)
  grid=[[(float(x),terrain.h(x,z)+raiseY,float(z))for z in zs]for x in xs]
  assert all(distance(x,z)>2.23 and clear(world['solids'],x,z,.015)for row in grid for x,y,z in row)
  for i in range(len(xs)-1):
   for j in range(len(zs)-1):mesh.quad(k,grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1],[0,1,0])
 def block(k,a,b,z,y,h,width):
  assert min(distance(x,z1)for x in (a,b)for z1 in(z-width/2,z+width/2))>2.23
  mesh.box(k,a,b,y,y+h,z-width/2,z+width/2)
 for ix,l in enumerate(LOTS):
  x0,x1,z0,z1=l['box'];s=l['side'];f=z1 if s==1 else z0
  a,b=x0+.18,x1-.18;W=x1-x0
  d=.08
  while d<5.1 and min(distance(x,f+s*(d+.10))for x in np.linspace(a,b,33))>2.35 and all(clear(world['solids'],x,f+s*(d+.10),.04)for x in np.linspace(a,b,33)):d+=.10
  assert d>.15,(l['id'],d)
  # Entrance from each exact door, with front orientation mirrored.
  door=next(q for q in l['front']if q[-1]=='door');cx=(x0+x1)/2+s*((door[0]+door[1])*.5-.5)*W
  pa,pb=max(a,cx-.52),min(b,cx+.52);zA,zB=sorted([f+s*.035,f+s*d])
  surface(4,a,pa,zA,zB,.023);surface(0,pa,pb,zA,zB,.032);surface(4,pb,b,zA,zB,.023)
  # Low plot boundaries vary by building. W6 shallow setback uses no
  # wall; compact W8 uses short metal rail only. Entrance clearance fixed.
  wall=0
  if d>.85:
   z=f+s*(d-.17)
   for u,v in ((a,pa-.10),(pb+.10,b)):
    if v-u<.28:continue
    if ix in (1,4,5): # Individual low concrete block courses.
     for j in range(3 if ix==1 else 2):
      n=math.ceil((v-u)/.39);edges=np.linspace(u,v,n+1)
      for q,w in zip(edges,edges[1:]):
       y=min(terrain.h(q,z),terrain.h(w,z))+.01+j*.195
       block(0,q+.006,w-.006,z,y,.183,.15);wall+=1
     y=max(terrain.h(u,z),terrain.h(v,z))+.01+(3 if ix==1 else 2)*.195
     block(0,u,v,z,y,.055,.20)
    elif ix==3: # Porch and aged cedar lattice, short gaps preserve sight.
     for x in np.linspace(u,v,math.ceil((v-u)/.13)+1):
      y=terrain.h(x,z);block(1,x-.045,x+.045,z,y,.84,.09);wall+=1
     for h in (.25,.65):block(1,u,v,z,min(terrain.h(u,z),terrain.h(v,z))+h,.075,.12)
    else: # Low galvanized rail with two horizontal members.
     for x in np.linspace(u,v,math.ceil((v-u)/.8)+1):
      y=terrain.h(x,z);block(2,x-.025,x+.025,z,y,.69,.05);wall+=1
     for h in (.25,.65):block(2,u,v,z,min(terrain.h(u,z),terrain.h(v,z))+h,.035,.04)
  # Exact reusable source planter/terracotta models positioned only on own
  # front gravel. Radius .25 below valid footprint; no new road occupancy.
  if d>.72:
   for x in (a+.38,b-.38):
    zz=f+s*min(.47,d*.47)
    if abs(x-cx)<.73 or distance(x,zz)<2.62 or not clear(world['solids'],x,zz,.27):continue
    mid='nature-v6-terracotta-pothos' if ix%2==0 else 'nature-potted-broadleaf-ground-contact'
    model=next(q for q in place['models']if q['id']==mid)
    plants.append({'model':mid,'sourceSHA256':model['sourceSha256'],'position':[float(x),terrain.h(x,zz)+.023,float(zz)],'scale':[.76,.81,.76],'yaw':.49*(ix+1)+(0 if x<(a+b)/2 else 1.5)})
  rec.append({'id':l['id'],'depthM':d,'frontageM':b-a,'entryCenterX':cx,'boundaryPieces':wall,'surfaceAreaM2':(b-a)*(d-.035)})
 d={'asset':{'version':'2.0','generator':'Yomichi western residential frontage'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'materials':[],'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]};buf=bytearray();cache.mkdir(parents=True,exist_ok=True)
 def view(data,target=None):
  buf.extend(b'\0'*(-len(buf)%4));q={'buffer':0,'byteOffset':len(buf),'byteLength':len(data)}
  if target:q['target']=target
  i=len(d['bufferViews']);d['bufferViews'].append(q);buf.extend(data);return i
 def acc(a,t):
  a=np.asarray(a,'<f4');i=len(d['accessors']);d['accessors'].append({'bufferView':view(a.tobytes(),34962),'componentType':5126,'count':len(a),'type':t,'min':a.min(0).tolist(),'max':a.max(0).tolist()});return i
 for label,col,rough,metal,hashes,asset,scale in MAT:
  m={'name':label,'pbrMetallicRoughness':{'baseColorFactor':[*col,1],'roughnessFactor':rough,'metallicFactor':metal}}
  for role,sha in zip(('diff','nor_gl','arm'),hashes or []):
   if asset:
    p=cache/f'{asset}-{role}.jpg'
    if not p.exists():
     with urllib.request.urlopen(f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_{role}_1k.jpg',timeout=60)as v:p.write_bytes(v.read())
   else:p=site/'imports/facade-model-maps'/(sha+'.jpg')
   data=p.read_bytes();assert H(data)==sha
   i=len(d['images']);d['images'].append({'mimeType':'image/jpeg','bufferView':view(data),'extras':{'yomichiRaster':{'id':sha,'refs':{}}}})
   tx=len(d['textures']);d['textures'].append({'source':i,'sampler':0})
   if role=='diff':m['pbrMetallicRoughness']['baseColorTexture']={'index':tx}
   elif role=='nor_gl':m['normalTexture']={'index':tx,'scale':.75}
   else:m['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':tx};m['occlusionTexture']={'index':tx,'strength':.55}
  d['materials'].append(m)
 counts={}
 for k,v in sorted(mesh.data.items()):
  a=np.asarray(v,'<f4');t=a[:,:3].astype(float).reshape(-1,3,3);assert np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).min()>1e-10
  d['meshes'][0]['primitives'].append({'attributes':{'POSITION':acc(a[:,:3],'VEC3'),'NORMAL':acc(a[:,3:6],'VEC3'),'TEXCOORD_0':acc(a[:,6:],'VEC2')},'material':k,'mode':4});counts[MAT[k][0]]=len(a)//3
 buf.extend(b'\0'*(-len(buf)%4));d['buffers']=[{'byteLength':len(buf)}];j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
 z=gzip.compress(raw,6,mtime=0);out.mkdir(parents=True,exist_ok=True);(out/'west-yards.glb.gz').write_bytes(z)
 report={'schema':'yomichi/west-yard-frontage/1','sourceManifestSHA256':ROOT,'westRoadSHA256':r['glbSHA256'],'glbSHA256':H(raw),'packedSHA256':H(z),'packedBytes':len(z),'triangles':sum(counts.values()),'byMaterial':counts,'yards':rec,'plants':plants,'gravelSource':'https://polyhaven.com/a/gravel_floor','license':'CC0','scope':'Six measured original residential frontages, road support unchanged, source plant reuse. Visual diagnostic only; not physical field approval.'}
 (out/'west-yards.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('site',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--road',type=Path,required=True);a=p.parse_args();cook(a.site,a.out,a.cache,a.road)
