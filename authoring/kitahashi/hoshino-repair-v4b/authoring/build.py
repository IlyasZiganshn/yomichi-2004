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
  self.k=k;self.name=name;self.src=src;self.meta=json.loads((P/'metadata'/(src+'.json')).read_text());path=SRC/(src+'.glb');assert sh(path)==self.meta['source_sha256'];self.g=G(path);self.ms=self.g.meshes();self.parts=collections.defaultdict(list)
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
  self.raws[self.mat(q['m'])].append(z)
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
  for i,qs in self.raws.items():self.w.prim(i,qs)
  f=O/'architecture'/('aki-'+self.k+'.glb');self.w.save(f);d={'id':'aki-'+self.k,'title':self.name,'source':self.meta,'adapted_sha256':sh(f),'bytes':f.stat().st_size,'triangles':sum(self.record.values()),'draws':len(self.raws),'sources_by_node':[dict(role=r,node=n,triangles=t)for(r,n),t in self.record.items()],'image_source_sizes':self.texSizes,'independently_measured_materials':list(self.scanlock.values()),'position':self.world,'yaw':self.rot,'metric_adaptation':self.report};wr(O/('aki-'+self.k+'-provenance.json'),d);print(self.k,d['triangles'],d['draws'],d['bytes'],flush=True);return d
def srcid(s):return s+':'
def laundry():
 # Local x runs along +world Z, local z runs out towards -world X. The source physical sill is at .30 m; our public hall's floor is at .144m.
 h=House('hinata','tokyo-coin-laundry-shopfront','Hinata: tiled coin laundry, brushed-aluminium double entrance',[3.59,0,-7.055],-np.pi/2)
 def F(p):
  x,y,z=p.T
  return np.stack([piece(x,[0,.15,.965,2.635,3.45,3.60],[-3.075,-2.865,-.415,1.045,2.845,3.075]),piece(y,[.0,.30,.50,2.28,2.50,2.70],[.07,.145,.595,2.36,2.48,2.64]),z*1.02],axis=1)
 h.select(r'AP_(Beads|Canopy|CanopyLightLenses|CanopyLightRings|CanopySoffit|Gear|GearEnds|GlassStrips|HeadLining|Panes|Portal|Posts|Rails|SensorIn|SensorLensIn|SensorLensOut|SensorOut|SillTrim|SillWall|Track|TrackGroove|TransomPanel)',F,'Original shopfront portal and fixed glass')
 # Replace the old box fascia behind Hinata's original nameplate with the author’s actual recessed tile header, not a coplanar overlay. The original/name wayfinding remains exactly where the residents expect it.
 crop=lambda q:clip(q,[[-1,2.50,-1],[5,2.9,1]],False)
 srcs=[crop(q)for q in h.parts['AP_Portal']];aa,bb=bounds(srcs);cc=np.array([-3.075,2.49,.19]);dd=np.array([3.075,3.15,.573])
 h.select(r'AP_Portal',lambda p:(p-aa)*(dd-cc)/np.maximum(bb-aa,1e-6)+cc,'Deep tiled fascia behind original laundry trade sign',crop)
 for side,delta in [('L',-.76),('R',.76)]:h.select('AP_Leaf'+side+'.*',lambda p,dx=delta:F(p)+[dx,0,-.012], 'Real rolling door leaf, parked '+side)
 h.report={'minEntryLocalX':-.415,'maxEntryLocalX':1.045,'public_floor_y':.145,'source_floor_y':.30,'parked_leaves_m':[-.76,.76],'kept_native':'All active interior washers/dryers, local room, coin parts and original service fascia/signs.'}
 return h
def photo():
 # Claim the original actual wide still-photo display as the shop part of a narrower historic copper kanban shophouse. Original native accessible entrance is in the lower adjoining extension, outside this upper storey.
 h=House('hoshino','tokyo-kanban-kenchiku-shophouse-kit','Hoshino Camera: copper kanban-kenchiku family studio and low public workroom',[3.67,0,7.30],-np.pi/2)
 def F(p):
  x,y,z=p.T
  return np.stack([lin(x,0,4.55,-4.12,.63),piece(y,[0,.10,.675,2.14,2.70,3.6,6.4,8.75],[.07,.145,.48,2.26,2.61,3.47,5.65,7.34]),piece(z,[-9.57,-.25,0,.33],[-5.64,-.24,0,.30])],axis=1)
 h.select(r'FCUG_(?!ShowCase|ShowPanels|ShowShelf|DoorLPull|DoorRPull|StoneStep).*',F,'Copper street facade, ground floor')
 h.select(r'FCU[UC]_(?!Blinds$|BlindBars$).*',F,'Crowned copper second storey with real windows')
 def blinds(p):
  x,y,z=p.T;scale=np.where(x<1.63,.23,np.where(x<2.89,.68,.91));wp=p.copy();wp[:,1]=5.89+(y-5.89)*scale;return F(wp)
 h.select(r'FCUU_(Blinds|BlindBars)',blinds,'Partial-height real bamboo blinds in each upper window, open to the modeled room')
 h.select(r'SU_(SideWalls|TopDeck|Rear.*|FrontDeck.*|LeftTin.*|RightTin.*|MatBorders|Floor|FrontLamp.*|PictureRails|Ceiling.*|Partition.*|Fusuma.*)',F,'Actual upper shell and indoor depth behind upper sash')
 h.select(r'RF_.*',F,'Original hipped tile and tinned gable roof construction')
 # The original two glazed leaves in the apartment stock are adapted as a permanent display window, without fake entry hardware. Entry remains the clearly recessed native door.
 # On the low photo bay, fit the tile kit's front hood around the existing door. Above the low original blade sign this is a differently sized volume, not a second clone of the copper tower.
 selects=[(r'FTLG_(Hood|HoodBrackets|HoodSeams)',[-.69,2.42,-.04],[4.12,2.68,.71]),(r'FTLG_(HeadCurve|HeadPanel|Keystone)',[.63,2.53,-.05],[4.12,3.50,.035])]
 for rule,c,d in selects:
  ms=[q for q in h.ms if re.fullmatch(rule,q['name'].split('/')[-1])];a,b=bounds(ms)
  if rule.startswith('FTLG_(Hood'):c[0]=.60
  h.select(rule,lambda p,A=a,B=b,C=np.array(c),D=np.array(d):(p-A)*(D-C)/np.maximum(B-A,1e-6)+C,'Front hood on original accessible photographic extension')
 # 17cm original structural end pier meets the separate entrance jamb without leaving a slit into the protected room. It uses the actual pressed-copper pier and panel fixation, not a new generic cube.
 rule=r'FCUG_(Pier0|PierFrame0|PierPlates0.*)';ms=[q for q in h.ms if re.fullmatch(rule,q['name'].split('/')[-1])];aa,bb=bounds(ms);cc=np.array([.626,.145,-.241]);dd=np.array([.80,2.61,.012]);h.select(rule,lambda p:(p-aa)*(dd-cc)/np.maximum(bb-aa,1e-6)+cc,'Narrow real copper entrance pier and edge clips')
 h.report={'sourceWidth':4.55,'newCopperWidth':4.75,'occupiedOriginalDisplayWorldZ':[3.18,7.93],'realUpperShellDepth':5.64,'originalOpenDoorWorldZ':[8.10,9.43],'kept_native':'All photo/camera cases, prints, document pickup trigger, internal walls, exterior double blade sign and parked working entrance.'}
 return h
def ramen():
 h=House('kikuya','town-shitamachi-diner-shopfront','Kikuya: real Shitamachi diner and working street service window',[-3.70,0,-2.42],np.pi/2)
 def Y(y):return piece(y,[0,.78,1.95,2.40,2.67,3.28,4,5.36,6.20,6.92],[.144,.80,2.24,2.53,2.76,3.10,3.33,4.52,4.92,5.66])
 def F(p):
  x,y,z=p.T;alpha=((y-2.41)/.55).clip(0,1);low=piece(x,[-1.8,-1.57,-.73,-.665,.84,.91,1.57,1.8],[-3.17,-3.06,-2.83,-2.76,-1.27,-.96,2.98,3.17]);upper=piece(x,[-2.35,-1.8,1.8,2.35],[-3.46,-3.17,3.17,3.46]);return np.stack([low*(1-alpha)+upper*alpha,Y(y),z*.80-.34*alpha],axis=1)
 h.select(r'DN_(FrontWall|Canopy.*|Shopfront.*|PierTiles|DownRings|DownLenses|Downpipe.*|GableVentFront.*|GableVentRear.*|Rafters|Bargeboards|RoofDeck|EaveBoards|Gutter.*|Ridge.*|Tiles[LR]|VergeTiles|Upper(?!RearCurtain|Curtain[01]$).*|StoreyFlashing|DiningVent.*|Duct.*)',F,'Actual shop structure, roof and upper window hardware')
 # Different partially drawn *physical* upstairs curtains replace the two identical white blind rectangles in the source kit. Retain original fabric density, rods and real daylight openings.
 for k,xedge,ret in [(0,-1.49,.28),(1,1.49,.40)]:
  h.select('DN_UpperCurtain'+str(k),lambda p,E=xedge,R=ret:F(np.stack([E+(p[:,0]-E)*R,p[:,1],p[:,2]-.20],axis=1)),'Actual pleated upstairs curtain drawn to the jamb')
 # The real galvanized back door weather hood is a suitable period rain hood. Rotate its outward slope onto the street and fit one above each independent window, with its own genuine folded ridge and steel stays; separate timber window casings retained.
 hood=[q for q in h.ms if re.fullmatch(r'DN_ServiceCanopy(Stays)?',q['name'].split('/')[-1])];aa,bb=bounds(hood)
 case=h.parts['DN_ShopfrontCasing'];a0,b0=bounds(case)
 for a1,b1 in [(-1.52,-.05),(.05,1.52)]:
  for q in hood:
   def FF(p,L=a1,R=b1):
    x,y,z=p.T;return F(np.stack([lin(x,aa[0],bb[0],L,R),lin(y,aa[1],bb[1],5.285,5.55),lin(z,aa[2],bb[2],.34,.03)],axis=1))
   h.add(q,'Folded sheet weather canopy and brackets over upstairs sash',FF)
  for q in case:
   def FG(p,L=a1,R=b1):
    x,y,z=p.T;return F(np.stack([lin(x,a0[0],b0[0],L+.035,R-.035),lin(y,a0[1],b0[1],3.93,5.416),lin(z,a0[2],b0[2],-.052,.033)],axis=1))
   h.add(q,'Ground-floor joinery reused as actual upstairs timber surround',FG)
 # Clerestory grid is not stretched around the service-window layout: refit the original complete frame & fanlight as a continuous, regularly spaced upper light. Keep entrance physically clear below 1.9m.
 h.select(r'DN_Fanlight.*',lambda p:np.stack([lin(p[:,0],-1.57,1.57,-3.02,3.00),Y(p[:,1]),p[:,2]*.80],axis=1),'Even original transom bays across the continuous shop beam')
 h.select(r'DN_Noren.*',lambda p:F(p)+[0,.22,0],'Real split noren, lifted for the native public threshold')
 # Real source door track, opening aligned within original noren threshold. Both closed leaves repark behind the counter instead of facing the player with glass across a false doorway.
 h.select(r'DN_DoorTrack',F,'Original threshold track')
 for side in ['Inner','Outer']:h.select('DN_Door'+side+'.*',lambda p,sh=(1.53 if side=='Inner'else .80):F(p)+[sh,0,-.19],'Working original sliding leaf parked on track')
 h.select(r'DN_(LeftWall|RightWall|RearWall|LiningFront|LiningLeft|LiningRight|LiningRear|RearWindow.*|RearLamp.*)',F,'Three-dimensional upper exterior and rear returns',lambda q:clip(q,[[-25,2.67,-25],[25,12,25]],False))
 # Three normal-width real glazed sash assemblies in lieu of stretching the original 0.66 m display across a 3.94 m service counter.
 m=[q for q in h.ms if re.fullmatch('DN_UpperWindow0(Frame|GlassInner|GlassOuter|Latch|SashInner|SashOuter|Sill)',q['name'].split('/')[-1])];a,b=bounds(m)
 for i,(u0,u1)in enumerate([(-.97,.35),(.35,1.67),(1.67,2.995)]):
  c=np.array([u0,.814,-.089]);d=np.array([u1,2.246,.042])
  for q in m:
   n=q['name'].split('/')[-1]
   # Middle sash partially slid back to expose the actual served food without removing the original upper rail or faking an invisible panel.
   shift=.44 if i==1 and (n.endswith('SashInner')or n.endswith('GlassInner'))else 0.
   h.add(q,'Real service glazing '+str(i+1),lambda p,S=shift:(p-a)*(d-c)/np.maximum(b-a,1e-6)+c+[S,0,0])
 # Upstairs back-service area of the family diner: the donor's real suspended timber shelf, brackets, stacked glazed bowls and cedar cabinet are placed just over 1 m behind the right-hand window, on the existing private floor. The public menu/counter and player's footprint below are unchanged.
 h.select(r'DN_Counter(Boards|Body|BowlStacks|Kick|Ledge|LedgeRiser|RedStacks|Shelf|ShelfPlates|ShelfRods|Top|Trays)',lambda p:np.stack([1.51+(p[:,0]+.432)*.75,2.913+p[:,1]*.73,-1.77+(p[:,2]+3.93)*.83],axis=1),'Actual timber service cupboard and suspended dish rack within the upstairs room')
 # Ground-floor dining window knee wall remains a native physical lap board below the service counter; origin determined from its measured top.
 h.report={'upper_width_m':6.34,'front_new_ground_to_upper_recess':.34,'full_height_m':5.66,'real_door_clear_world_z':[-1.08,.28],'sourceCounterOpenings':3,'closed_leaf_retracted_m':.44,'kept_native':'Original private/public room, working menu E, bento counter top, food/kitchen/utensils, stools, existing floor/ground approach.'}
 return h
rem={
 'hoshino':[253,254,256,*range(257,268),*range(293,297),601,602,603,604,607,608,609],
 'kikuya':[342,343,*range(346,407),*range(1179,1192)],
 'hinata':[518,519,520,*range(521,530),*range(531,540)]}
def build():
 shops={'hoshino':'E1 Hoshino Shashinkan','kikuya':'W2 Kikuya ramen','hinata':'E3 Hinata laundry'};models=[];inst=[];remove=[];rows=json.loads((P/'metadata/native-openings.json').read_text());docs=[]
 for name,f in [('hinata',laundry),('hoshino',photo),('kikuya',ramen)]:
  h=f();d=h.save();docs.append({k:v for k,v in d.items()if k not in ['sources_by_node','image_source_sizes']});models.append({'id':d['id'],'url':'architecture/'+d['id']+'.glb'});inst.append({'model':d['id'],'position':d['position'],'yaw':d['yaw'],'scale':[1,1,1],'label':h.name})
  remove+= [o['name'] for o in rows[shops[name]]['objects'] if o['id']in rem[name]];del h
 wr(O/'aki-front-placements.json',{'models':models,'instances':inst});wr(O/'aki-front-removals.json',{'objectNames':remove,'solids':[],'extraWalk':[],'actions':[]});wr(O/'AKI-FRONT-provenance.json',docs)
if __name__=='__main__':build()
