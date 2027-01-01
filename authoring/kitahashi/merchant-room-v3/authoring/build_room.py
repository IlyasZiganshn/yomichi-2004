"""Rebuild only the customer-facing merchant room in the existing open Chuo house.
Physical furniture and room components come from licensed original source meshes.
All coordinates local to the same building at (57.16,.075,20.95).
"""
from pathlib import Path
import os,sys,copy,collections,math,hashlib,json,subprocess
P=Path(__file__).resolve().parent;SRC=Path(os.environ.get('MERCHANT_RAW',P/'source'));BASE=Path(os.environ['YOMI_ARCH_SOURCE']).resolve();sys.path.insert(0,str(BASE))
from openhouse import Writer,GLB,clip,rmat,np,Image,bounds
O=Path(os.environ.get('MERCHANT_OUT',P/'ready'));O.mkdir(exist_ok=True,parents=True);(O/'architecture').mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
wr=lambda p,x:p.write_text(json.dumps(x,indent=2,ensure_ascii=False))
w=Writer();groups=collections.defaultdict(list);record=[];mi={};texcache={};mats={};roles=collections.Counter()
def tr(q,M=np.eye(3),p=(0,0,0)):
 m={**q,'P':q['P']@M.T+np.asarray(p),'N':q['N']@np.linalg.pinv(M),'col':q.get('col')};m['N']/=np.maximum(np.linalg.norm(m['N'],axis=1,keepdims=True),1e-9)
 if np.linalg.det(M)<0:m['I']=q['I'][:,[0,2,1]]
 return m
def put(q,i): 
 if len(q['I']):groups[i].append(q)
def surface(name,rgb,a=1,r=.82,metal=0):
 key=(name,tuple(rgb),a,r,metal)
 if key in mi:return mi[key]
 mat={'name':name,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[*rgb,a],'metallicFactor':metal,'roughnessFactor':r}}
 if a<1:mat['alphaMode']='BLEND'
 i=mi[key]=len(w.j['materials']);w.j['materials'].append(mat);return i
def remat(g,key,idx,forcename=None):
 k=key,idx
 if k in mi:return mi[k]
 mat=copy.deepcopy(g.j['materials'][idx]);mat.pop('extensions',None);pm=mat.setdefault('pbrMetallicRoughness',{});mat['doubleSided']=True;pm.setdefault('metallicFactor',0);pm.setdefault('roughnessFactor',.86)
 if key=='ceramic':mat['name']='Peabody two-panel Satsuma stoneware; glazed';pm['metallicFactor']=0;pm['roughnessFactor']=.31
 if key=='washitsu':mat['name']='Authentic Washitsu modular '+str(idx)+' '+mat.get('name','')
 if key=='washitsu'and idx==2:pm['baseColorFactor']=[.75,.77,.71,.77];mat['alphaMode']='BLEND';pm['roughnessFactor']=.57;pm['metallicFactor']=0
 for dic,ch in [(pm,'baseColorTexture'),(pm,'metallicRoughnessTexture'),(mat,'normalTexture'),(mat,'occlusionTexture'),(mat,'emissiveTexture')]:
  if ch not in dic:continue
  m=dic[ch];tx=g.j['textures'][m['index']];imgidx=tx['source'];ik=key,imgidx
  if ik not in texcache:
   if key in ['shell','washitsu']:
    # Keep original encoded color/normal/roughness textures exactly; native texture cook deduplicates by payload, no generational recompression of the original house.
    im=g.j['images'][imgidx];buf=g.view(im['bufferView']);view=w.view(buf);ii=len(w.j['images']);w.j['images'].append({'bufferView':view,'mimeType':im['mimeType']});ti=len(w.j['textures']);w.j['textures'].append({'source':ii,'sampler':0});w.tcache[str(ik)]=ti
   else:ti=w.tex(g.image(imgidx),str(ik),False,1024)
   texcache[ik]=ti
  m['index']=texcache[ik];m.pop('texCoord',None);m.pop('extensions',None)
 i=mi[k]=len(w.j['materials']);w.j['materials'].append(mat);return i
def assigned(name):return next(i for i,m in enumerate(w.j['materials'])if m.get('name')==name)
def fit(ms,start,end,yaw,decs=(0,0,0)):
 """Reorient/fit an existing donor subassembly between two target boxes, including real hinges, bound edges and transverse rails."""
 lo,hi=bounds(ms);dim=hi-lo;start=np.asarray(start);end=np.asarray(end);s=np.divide(end-start,dim,out=np.ones(3),where=dim>1e-5);M=rmat(yaw);origin=M@(start-lo*s)+decs
 return [tr(q,M@np.diag(s),origin)for q in ms]
def localgeo(q,grp,mat):roles[grp]+=len(q['I']);put(q,mat)
def plate(k,lo,hi):
 p=np.array([[x,y,z]for z in[lo[2],hi[2]]for y in[lo[1],hi[1]]for x in[lo[0],hi[0]]]);o=[]
 for normal,ix in [((0,0,1),[4,5,7,6]),((0,0,-1),[0,2,3,1]),((0,1,0),[2,6,7,3]),((0,-1,0),[0,1,5,4]),((-1,0,0),[0,4,6,2]),((1,0,0),[1,3,7,5])]:
  z=p[ix];uv=np.array([(x[0],-x[1])if normal[2] else (x[2],-x[1])if normal[0]else(x[0],x[2])for x in z]);q=dict(P=z,N=np.tile(normal,(4,1)),uv=uv,I=np.array([[0,1,2],[0,2,3]]),col=None);localgeo(q,'Installation reveal/platform joinery',k)
def rawvase():
 # Dedicated offline reduction of this heavy COPIS scan before combining; no manufacturing or invented silhouette.
 f=O/'satsuma-draw.glb';opt=BASE/'node_modules/.bin/gltfpack';subprocess.run([str(opt),'-i',str(SRC/'satsuma.glb'),'-o',str(f),'-noq','-mm','-si','0.005','-sp','-se','0.007'],check=True)
 return GLB(f)
def run():
 shell=GLB(BASE/'ready2/chuo-open.glb')
 for q in shell.meshes():
  tag=shell.j['materials'][q['m']].get('name','')
  if tag=='material_0':continue # Replace coarse museum wall triangulation with the actual Japanese room kit; no superimposed invisible polygons.
  # Source plaster/wood partitions formerly protruded into the walkable tokonoma. Clip only the interior envelope, never the exterior of the front/sides or upper storey.
  q=clip(q,[[-2.065,-.005,-4.302],[2.069,2.31,-.952]],True)
  # A real high-sill rear daylight opening behind the translucent shoji, not
  # locally raised exposure or an emissive paper rectangle. Preserve lintel,
  # exterior plinth and all existing movement boundaries.
  if len(q['I']):q=clip(q,[[.205,.513,-4.84],[1.995,1.928,-3.856]],True)
  if len(q['I']):localgeo(q,'Original merchant shell preserved',remat(shell,'shell',q['m']))
 wood=assigned('Y2004 timber');board=assigned('Y2004 lath');plaster=assigned('Y2004 plaster')
 kit=GLB(SRC/'roomkit.glb');ms=kit.meshes()
 parts={}
 parts['shoji']=[q for q in ms if q['m']==0 and q['P'][:,2].max()<-9.6]
 parts['sash']=[q for q in ms if q['m'] in [1,2]and q['P'][:,2].max()<-9.6];parts['wall']=[q for q in ms if q['m']==3 and q['P'][:,2].max()<-9.6];parts['transom']=[q for q in ms if q['m']==4 and q['P'][:,2].max()<-9.6]
 parts['mat']=[q for q in ms if q['m']==5 and q['P'][:,2].max()<-7.45];parts['ceiling']=[q for q in ms if q['m']==6 and q['P'][:,2].max()<-6.70]
 assert all(parts.values())
 # The original module is geometrically a proper bound mat but its game atlas
 # allocates relatively few pixels to the rush fibres. Use a real 1.8 m CC0
 # photograph/normal/AO+roughness set from Poly Haven, two actual mats per chart.
 tatami_meta=json.loads((SRC/'tatami.json').read_text());layers={}
 for a in tatami_meta['channels']:
  f=SRC/a['file'];assert sha(f)==a['sha256'];view=w.view(f.read_bytes());ii=len(w.j['images']);w.j['images'].append({'bufferView':view,'mimeType':'image/jpeg'});ti=len(w.j['textures']);w.j['textures'].append({'source':ii,'sampler':0});w.tcache['tatami'+a['key']]=ti;layers[a['key']]=ti
 tk=len(w.j['materials']);w.j['materials'].append({'name':'Igusa and woven edge — real 1.8 m photographed mat','doubleSided':True,'normalTexture':{'index':layers['nor_gl'],'scale':.61},'occlusionTexture':{'index':layers['arm'],'strength':.36},'pbrMetallicRoughness':{'baseColorTexture':{'index':layers['diff']},'metallicRoughnessTexture':{'index':layers['arm']},'metallicFactor':0,'roughnessFactor':1}})
 mat_counter=0
 def module(name,lo,hi,rot=0,off=(0,0,0)):
  nonlocal mat_counter
  srcs=parts[name]
  if name=='mat':
   aa,bb=bounds(srcs);half=(mat_counter%2)*.5;sg=1 if (mat_counter%3)!=1 else -1
   ns=[]
   for q in srcs:
    uv=(q['P'][:,[0,2]]-aa[[0,2]])/(bb-aa)[[0,2]];uv[:,0]=(.5+(uv[:,0]-.5)*sg);uv[:,1]=.5*uv[:,1]+half;ns.append({**q,'uv':uv})
   srcs=ns;mat_counter+=1
  vv=fit(srcs,lo,hi,rot,off)
  for q in vv:
   k=tk if name=='mat'else remat(kit,'washitsu',q['m'])
   if name=='shoji' and '/polySurface6/' in q['name']:
    if 'washi'not in mats:
     pap=copy.deepcopy(w.j['materials'][k]);pap['name']='Washi paper against a real opening';pap['alphaMode']='BLEND';pm=pap['pbrMetallicRoughness'];pm['baseColorFactor']=[.99,.985,.954,.62];pm['roughnessFactor']=.92;pm['metallicFactor']=0;mats['washi']=len(w.j['materials']);w.j['materials'].append(pap)
    k=mats['washi']
   localgeo(q,'CC BY 3D Washitsu '+name,k)
 # Six real woven tatami with separate edge binding. Japanese non-four-corner stagger, unlike a tile grid.
 # Keep central walking/camera level unchanged. An engawa strip runs along each wall.
 h=.057;u=.911;left=-2*u;z0=-3.748
 for x,z,vertical in [(0,0,False),(2,0,True),(3,0,True),(0,1,True),(1,1,True),(2,2,False)]:
  xx=left+x*u;zz=z0+z*u
  if not vertical:module('mat',[xx,h,zz],[xx+2*u,h,zz+u])
  else:module('mat',[0,h,0],[2*u,h,u],90,(xx,0,zz+2*u))
 # Crop diagnostic loose master wood panel and lay at proper ceiling level; middle-pitched eaves and upper room remain part of the original Chuo donor.
 for i in range(3):
  for j in range(3):
   xmin=-2.05+i*4.10/3;zmin=-4.27+j*3.33/3;module('ceiling',[xmin,2.276,zmin],[xmin+4.1/3,2.276,zmin+3.33/3])
 # The right wall is near the tea table; Shoji to the inner courtyard is partially transmitting. The left wall is solid lower down, with an original fitted timber transom.
 for x,rot in [(-2.051,90),(2.051,-90)]:
  for j in range(3):
   z=-4.26+j*1.105;name=('shoji' if j!=0 else'wall')if x>0 else ('wall'if j!=1 else'shoji')
   # local x after rotation maps along +/- world z. The outer local +Z face is toward the room.
   if rot==90:offset=(x,0,z+1.105)
   else:offset=(x,0,z)
   module(name,[0,.052,-.017],[1.105,1.954,.017],rot,offset);module('transom',[0,1.958,-.017],[1.105,2.273,.017],rot,offset)
 # Raised alcove on the back left, flanked by an actual sliding closet on the back right. Rear wall of niche is set back 0.43m instead of a poster mounted on a flat front wall.
 module('wall',[-2.035,.19,-4.286],[.06,2.276,-4.242]);module('shoji',[.175,.165,-3.904],[1.085,1.971,-3.870]);module('shoji',[1.086,.165,-3.926],[2.024,1.971,-3.892]);module('transom',[.175,1.971,-3.92],[2.024,2.275,-3.876])
 plate(wood,[-2.045,.029,-4.275],[.126,.187,-3.708]);plate(board,[.124,.029,-4.267],[2.047,.165,-3.71])
 # Deep timber reveals between the fitted sash and the original surveyed rear
 # weather skin; the existing collider continues to close this private garden.
 plate(wood,[.173,.493,-4.62],[.205,1.949,-3.876]);plate(wood,[1.995,.493,-4.62],[2.03,1.949,-3.876]);plate(wood,[.172,.482,-4.62],[2.032,.513,-3.876]);plate(wood,[.172,1.928,-4.62],[2.032,1.959,-3.876])
 plate(wood,[.057,.17,-4.252],[.175,2.275,-3.713]);plate(wood,[-2.045,2.068,-3.84],[.165,2.279,-3.73]);plate(wood,[-2.05,.025,z0],[left,.057,-.952]);plate(wood,[-left,.025,z0],[2.05,.057,-.952]);plate(wood,[-2.05,.024,-1.017],[2.05,.060,-.959])
 # Front reveal and clear original 1.26m passage; no new scripted or forced player movement.
 for x0,x1 in [(-2.05,-.63),(.63,2.05)]:module('wall',[x0,.059,-1.007],[x1,2.276,-.979])
 module('transom',[-.63,2.09,-.998],[.63,2.276,-.973])
 # Actual hanging scroll body/rollers from YANGGA, with a rights-verified museum Open Access reproduction. Replace only the original image, not the object's mounting meshes.
 gg=GLB(SRC/'roomyangga.glb');gm=gg.meshes()
 signed=Image.open(SRC/'summer-stream.jpg').convert('RGB');W,H=signed.size;panel=signed.crop((round(W*.103),round(H*.019),round(W*.892),round(H*.975)))
 rw=.712;rh=rw*panel.height/panel.width
 SM=np.diag([rw/(.60+.21),rh/(3.21-1.28),.64]);ref=np.array([.195,1.28,-3.619]);spot=np.array([-.83,.568,-4.191]);pic=surface('Nakabayashi Chikuto — Mountain Stream on a Summer Day (Met CC0 reproduction)',[1,1,1],1,.94);w.j['materials'][pic]['pbrMetallicRoughness']['baseColorTexture']={'index':w.tex(panel,'public-domain summer scroll',False,1024)}
 for i,q in enumerate(gm):
  if i not in (1,5,6):continue
  q=tr(q,SM,spot-SM@ref)
  if i==5:
   # Source surface winds the image as a wall facing +Z; use exact vertical UV against its source component rather than cropping along a warped atlas coordinate.
   a,b=bounds([q]);q['uv']=np.column_stack(((q['P'][:,0]-a[0])/(b[0]-a[0]),1-(q['P'][:,1]-a[1])/(b[1]-a[1])));k=pic
  elif i==1:k=surface('Indigo-sage brocade mounting',[.16,.226,.199],1,.83)
  else:k=wood
  localgeo(q,'Historic scroll mounting, rods / Met art',k)
 # Low tea table and real original teaware. Clear the centreline to make the scan/art legible on foot.
 # Modelled original furniture and skin, placed against the east wall. New collision envelope supplied alongside.
 TS=np.diag([.45,.84,.43]);uv0=np.array([0,.29,.23]);ts=np.array([1.54,.058,-2.36])
 for i in (15,9,10,16):
  q=tr(gm[i],TS,ts-TS@uv0);k=wood if i==15 else surface('Indigo porcelain teacups',[.40,.48,.52],1,.29)if i==9 else surface('Smoked porcelain teacups',[.46,.34,.25],1,.36)if i==10 else surface('Iron kettle',[.116,.128,.118],1,.47,.43);localgeo(q,'CC BY teatable and tea service',k)
 # Museum catalog describes this Satsuma vessel as 4 3/4 inches (120.65 mm), maximum diameter 2.5 inches. Retain the original scale ratio rather than enlarging a pot for the camera.
 vg=rawvase();vv=vg.meshes();l,b=bounds(vv);sz=(b-l);S=.12065/sz[1];ctr=(l+b)/2;ctr[1]=l[1];site=np.array([-1.50,.276,-3.946]);plate(wood,[-1.64,.187,-4.065],[-1.365,.276,-3.829])
 for q in vv:localgeo(tr(q,np.diag([S]*3),site-S*ctr),'Actual COPIS sample Satsuma vase',remat(vg,'ceramic',q['m']))
 for k,gs in groups.items():w.prim(k,gs)
 out=O/'architecture/chuo-open.glb';w.save(out);V=GLB(out);ms2=V.meshes();proof={'adapted_file':out.name,'sha256':sha(out),'bytes':out.stat().st_size,'triangles':sum(len(q['I'])for q in ms2),'materials':len(ms2),'bounds':[v.tolist()for v in bounds(ms2)],'shell_input':{'sha256':sha(BASE/'ready2/chuo-open.glb'),'derived_from':'CC BY Chuo Store / baseline architecture package, unchanged exterior geometry beyond the interior extraction envelope'},'sources':[json.loads((SRC/(k+'.json')).read_text()) for k in ['roomkit','roomyangga','satsuma','summer-stream','tatami']],'vase_height_m':.12065,'geometry_sources_by_triangles':roles,'fixture':{'name':'Reconstructed merchant receiving room, Yomichi 2004','existing_origin':[57.16,.075,20.95],'clear_doorway_m':1.26,'back_raised_floor_m':.187,'navigation_change':'Single low tea table against east wall; entrance and route to tokonoma unchanged.'}}
 wr(O/'MERCHANT-provenance.json',proof)
 patch={'addSolids':[[58.70,18.59,.726,1.047,.373,.126,'Merchant room low tea table']],'replaceActionText':{'label':'Рассмотреть токонома','text':'Над нишей висит репродукция «Горного ручья летним днём». На невысокой подставке стоит маленькая расписная ваза Сацума.'},'extraWalk':[]};wr(O/'merchant-patch.json',patch);print('Room:',proof['bytes'],proof['triangles'],proof['materials'],flush=True)
if __name__=='__main__':run()
