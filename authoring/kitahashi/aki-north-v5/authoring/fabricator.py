"""Fit licensed complete 3D merchant frontage subassemblies to measured existing shop openings.
The GLB is in each shop's local +Z-outward frame, not a facade photo. Written only to an empty isolated output.
"""
import os,sys,re,collections,copy,json,struct,hashlib,io,mmap,gc
from pathlib import Path
from model_parts import MGLB as G,np,B,bounds
sys.path.insert(0,str(B))
from openhouse import Writer,clip
from PIL import Image
P=Path(__file__).resolve().parent.parent;SRC=Path(os.environ['AKI_RAW']);O=Path(os.environ['AKI_OUT']);(O/'architecture').mkdir(parents=True,exist_ok=True)
def sh(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(524288),b''):h.update(b)
 return h.hexdigest()
def wr(p,j):p.write_text(json.dumps(j,ensure_ascii=False,indent=2))
def piece(v,x,y):
 x=np.array(x);y=np.array(y);i=np.searchsorted(x,v,side='right')-1;i=i.clip(0,len(x)-2);return y[i]+(v-x[i])*(y[i+1]-y[i])/(x[i+1]-x[i])
def lin(v,a,b,c,d):return c+(v-a)*(d-c)/(b-a)
def tx(q,F):
 x=q['P'].astype('f8');p=F(x);eps=.00035;nn=[]
 # Exact local Jacobian for nonlinear strip transitions, including preserved geometric normal and texture coordinates; never recalculate smooth roof silhouette from an arbitrary radial normal.
 cols=[(F(x+np.eye(3)[i]*eps)-F(x-np.eye(3)[i]*eps))/(2*eps) for i in range(3)]
 J=np.stack(cols,axis=2);inv=np.linalg.pinv(J);n=np.einsum('ni,nij->nj',q['N'],inv);n/=np.maximum(1e-8,np.linalg.norm(n,axis=1,keepdims=True))
 ix=q['I'];orientation=np.linalg.det(J);tags=orientation[ix[:,0]]<0
 if tags.any():
  ix=ix.copy();ix[tags]=ix[tags][:,[0,2,1]]
 return {**q,'P':p.astype('f4'),'N':n.astype('f4'),'I':ix,'col':None}
def fit(q,a,b,c,d):
 a=np.array(a);b=np.array(b);c=np.array(c);d=np.array(d);s=(d-c)/np.maximum(b-a,.00001);return tx(q,lambda p:(p-a)*s+c)
class House:
 def __init__(self,k,src,name,world,rot):
  self.k=k;self.name=name;self.src=src;self.meta=json.loads((P/'metadata'/(src+'.json')).read_text());path=SRC/(src+'.glb');assert sh(path)==self.meta['source_sha256'];self.g=G(path)
  if src=='yashiki':
   for n in self.g.j['nodes']:
    if 'mesh' in n and self.g.j['meshes'][n['mesh']]['primitives'][0]['material']not in (6,7):n.pop('mesh')
  self.ms=self.g.meshes();self.parts=collections.defaultdict(list)
  sel=os.environ.get('AKI_INDEX');self.lodmeta=None
  if sel and src.startswith('room-'):
   folder=Path(sel);rows=json.loads((folder/(src+'.json')).read_text());mmapix=np.fromfile(folder/(src+'.u32'),dtype='<u4');self.lodmeta=json.loads((folder/'summary.json').read_text())[src]
   for q in self.ms:
    name=q['name'].split('/')[-1];r=rows.get(name)
    if not r:continue
    assert r['before']==len(q['I']);off=r['off']//4;ii=mmapix[off:off+r['count']].reshape(-1,3);ids,x=np.unique(ii,return_inverse=True);q.update(P=q['P'][ids],N=q['N'][ids],uv=q['uv'][ids],I=x.reshape(-1,3).astype('i4'),col=None)
  for m in self.ms:self.parts[m['name'].split('/')[-1]].append(m)
  self.w=Writer();self.raws=collections.defaultdict(list);self.mats={};self.cache={};self.mh={};self.world=world;self.rot=rot;self.record=collections.Counter();self.texSizes={};self.report={};self.scanm={};self.scanlock={};self.mapmeta=json.loads((P/'metadata/pbr-source-lock.json').read_text())
 def measured(self,key):
  if key in self.scanm:return self.scanm[key]
  # The original donors use repurposed painted-metal scalar maps on ceramic kawara. Keep every physical tile, replacing that surrogate with a sampled nonmetal roofing finish. The small crop is selected from the inside of a photographed tile; overlapping edges do not get painted a second time over actual modeled joints.
  source,coeff,base,normal,roi={'kawara':('grey_roof_01',.24,[.78,.80,.84],.24,(2280,842,2360,920)),'stucco':('plastered_wall',1.75,[.94,.92,.84],.52,None),'plaster':('plastered_wall',1.75,[.92,.90,.86],.52,None),'timber':('rough_wood',1.52,[.86,.74,.62],.40,(.23,.10,.29,.91)),'noren':('rough_linen',.271,[.47,.56,.72],.65,None)}[key]
  w=self.w;layers={}
  for j in self.mapmeta:
   if j['id']!=source:continue
   path=SRC/j['file'];assert sh(path)==j['sha256'];self.scanlock[j['file']]=j;im=Image.open(path);orig=im.size
   if roi is not None:
    rect=roi if source=='grey_roof_01'else tuple(round(v*orig[i%2]) for i,v in enumerate(roi));a=im.crop(rect);im.close();im=a
   c=j['channel'];layers[c]=w.tex(im,'measured:'+source+c,False,1024);self.texSizes[str(layers[c])]=[c,*orig];im.close()
  m={'name':'Scanned '+('grey roofing ceramic surface' if key=='kawara' else key),'doubleSided':True,'normalTexture':{'index':layers['nor_gl'],'scale':normal},'occlusionTexture':{'index':layers['arm'],'strength':.19},'pbrMetallicRoughness':{'baseColorFactor':base+[1.0],'baseColorTexture':{'index':layers['diff']},'metallicRoughnessTexture':{'index':layers['arm']},'metallicFactor':0,'roughnessFactor':.88 if key=='kawara'else 1}}
  idx=len(w.j['materials']);w.j['materials'].append(m);self.scanm[key]=idx;return idx
 def mat(self,i):
  if i in self.mats:return self.mats[i]
  g=self.g;w=self.w;mat=copy.deepcopy(g.j['materials'][i]);finish=mat.get('extras',{}).get('finish');
  if self.k=='kikuya' and mat.get('name') in ['MAT_DN_NorenArtwork','MAT_DN_Noren']:finish='noren'
  if finish in ['kawara','stucco','plaster','timber','noren']:
   self.mats[i]=self.measured(finish);return self.mats[i]
  name=mat.get('name');mat.pop('extras',None);mat.pop('extensions',None);mat.pop('emissiveTexture',None);mat.pop('emissiveFactor',None)
  # The runtime is a single-UV physically based pipeline + actual native daylight bake. Do not sample the author's separate object AO atlas with repeating trim UVs.
  if mat.get('occlusionTexture',{}).get('texCoord',0)!=0:mat.pop('occlusionTexture',None)
  p=mat.setdefault('pbrMetallicRoughness',{});mat['doubleSided']=True
  for parent,ch,role in [(p,'baseColorTexture','albedo'),(p,'metallicRoughnessTexture','physical'),(mat,'normalTexture','normal'),(mat,'occlusionTexture','occlusion')]:
   if ch not in parent:continue
   t=parent[ch];assert t.get('texCoord',0)==0;ii=g.j['textures'][t['index']]['source'];key=(ii,role)
   if key not in self.cache:
    im=Image.open(io.BytesIO(g.view(g.j['images'][ii]['bufferView'])));size=im.size
    cap=1536 if role=='albedo' else 1024
    im.thumbnail((cap,cap),Image.Resampling.LANCZOS)
    if role=='albedo' and finish in ('cu_green','cu_dark','cu_brown'):
     # Neutralize the digital colour-blocking between plates while preserving each actual donor map's local variation and the visible folds/fastenings. Result has coherent, slowly varying weathered patina; did not paint over real mesh seams.
     group={'cu_dark':((69,88,78),(80,93,86)), 'cu_green':((102,127,111),(89,104,94)), 'cu_brown':((95,84,68),(86,96,84))}
     old,new=group[finish];channels=im.convert('RGB').split();im=Image.merge('RGB',[a.point([min(255,max(0,v+new[i]-old[i])) for v in range(256)])for i,a in enumerate(channels)])
    if role=='physical':
     _,gg,bb=im.convert('RGB').split();im=Image.merge('RGB',(Image.new('L',im.size,255),gg,bb))
    # Separate AO chart never leaks into repeated G/B maps. Preserve coloured base and physical source textures, optimize only during packaging for real-time.
    ti=w.tex(im,srcid(self.src)+str(ii)+role,mat.get('alphaMode')=='MASK' and role=='albedo',cap);self.cache[key]=ti;self.texSizes[str(ti)]=[role,*size];im.close();g.mm.madvise(mmap.MADV_DONTNEED)
   t['index']=self.cache[key];t.pop('texCoord',None)
  if mat.get('alphaMode')=='BLEND':p['baseColorFactor']=[.88,.936,.942,.115];p['roughnessFactor']=.115;p['metallicFactor']=0
  # Combine identical material descriptions from donor subassemblies; unique component names remain traceable in the report.
  sig=json.dumps({k:v for k,v in mat.items()if k!='name'},sort_keys=True);idx=self.mh.get(sig)
  if idx is None:idx=len(w.j['materials']);self.mh[sig]=idx;w.j['materials'].append(mat)
  self.mats[i]=idx;return idx
 def add(self,q,role,F=lambda x:x):
  if not len(q['I']):return
  name=q['name'].split('/')[-1];self.record[(role,name)]+=len(q['I']);z=tx(q,F);info=self.g.j['materials'][q['m']].get('extras',{});finish=info.get('finish')
  if finish=='kawara':z['uv']=z['uv']*(float(info.get('tile_scale_m',1.0))/.154)
  elif finish in ['stucco','plaster']:z['uv']=z['uv']*(float(info.get('tile_scale_m',1.5))/1.75)
  elif self.k=='kikuya' and name=='DN_Noren':
   z['uv']=np.stack([z['P'][:,0]/.271,-z['P'][:,1]/.271],axis=1)
  elif finish=='timber':z['uv']=z['uv']*np.array([.30/.154,.30/1.52],'f4')
  z['_source']=[self.src,role,name];self.raws[self.mat(q['m'])].append(z)
 def select(self,rule,F,role,pre=None):
  n=0
  for name,ms in self.parts.items():
   if not re.fullmatch(rule,name):continue
   for q in ms:
    if pre:q=pre(q)
    if not len(q['I']):continue
    self.add(q,role,F);n+=1
  assert n,(self.k,rule)
 def save(self):
  spans=[]
  for i,qs in self.raws.items():
   self.w.prim(i,qs);at=0
   for q in qs:
    n=len(q['I']);record=q.get('_source');
    if record:
     if spans and spans[-1][0]==i and spans[-1][2]==at and spans[-1][3:]==record:spans[-1][2]+=n
     else:spans.append([i,at,at+n,*record])
    at+=n
  f=O/'architecture'/('aki-'+self.k+'.glb');self.w.save(f);d={'id':'aki-'+self.k,'title':self.name,'source':self.meta,'adapted_sha256':sh(f),'bytes':f.stat().st_size,'triangles':sum(self.record.values()),'draws':len(self.raws),'sources_by_node':[dict(role=r,node=n,triangles=t)for(r,n),t in self.record.items()],'component_spans_by_material':spans,'image_source_sizes':self.texSizes,'independently_measured_materials':list(self.scanlock.values()),'position':self.world,'yaw':self.rot,'metric_adaptation':self.report};wr(O/('aki-'+self.k+'-provenance.json'),d);print(self.k,d['triangles'],d['draws'],d['bytes'],flush=True);return d
def srcid(s):return s+':'
