"""Offline deterministic Japanese architectural asset adaptation. Requires Python, Pillow, numpy/scipy and optional gltfpack for the lattice roof/scan. Geometry is only the licensed source model, never boxes or imagery as geometry."""
from modelio import *
import subprocess,collections
from PIL import ImageEnhance
SITE=Path(os.environ.get('YOMICHI_SOURCE',str(HOME)))
SCAN=SITE/'sources'/'scans'; matscan=SITE/'authoring'/'architecture'/'scan-manifest.json'; mat2=SITE/'authoring'/'architecture'/'next-materials'/'manifest.json';opt=HOME/'node_modules/.bin/gltfpack'
# orientation where outward shop front points toward positive Z, target metre scales.
CONFIG={'house1':(90,5.65,None),'house2':(90,5.60,None),'house3':(90,9.1,None),'store':(0,4.35,None),'flowers':(-30,6.2,None),'kyorest':(0,8.35,None),'kyodojo':(0,8.95,None),'kyomanga':(0,6.65,None),'village':(0,9.1,55000),'yatai':(0,2.9,None),'chuo':(0,8.05,67000),'genkan':(180,4.4,24000),'alcove':(180,4.40,31000),'heiwa':(0,5.6,30000),'apartments':(180,12.15,None),'machiya':(180,6.0,42000),'timber':(90,4.4,42000),'inn':(0,7.3,32000),'takeout':(0,5.8,50000)}
class Writer:
 def __init__(self):
  self.j={'asset':{'version':'2.0','generator':'Yomichi metric architecture adaptation v1'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'materials':[],'bufferViews':[],'buffers':[],'accessors':[],'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]};self.b=bytearray();self.tcache={}
 def view(self,data,target=None):
  self.b.extend(b'\0'*(-len(self.b)%4));start=len(self.b);self.b.extend(data);v={'buffer':0,'byteOffset':start,'byteLength':len(data)}
  if target:v['target']=target
  self.j['bufferViews'].append(v);return len(self.j['bufferViews'])-1
 def arr(self,X,component,typ,target,mm=False):
  d={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[component];X=np.ascontiguousarray(X,dtype=d);v=self.view(X.tobytes(),target);a={'bufferView':v,'componentType':component,'count':int(len(X)),'type':typ}
  if mm:a['min']=X.min(0).tolist();a['max']=X.max(0).tolist()
  self.j['accessors'].append(a);return len(self.j['accessors'])-1
 def tex(self,im,key,alpha=False,maxs=1024):
  k=(key,alpha,maxs)
  if k in self.tcache:return self.tcache[k]
  im=im.convert('RGBA' if alpha else 'RGB');im.thumbnail((maxs,maxs),Image.Resampling.LANCZOS);b=io.BytesIO()
  hasAlpha=alpha and im.getchannel('A').getextrema()[0]<253
  if hasAlpha:im.save(b,'PNG',optimize=True);mime='image/png'
  else:im.convert('RGB').save(b,'JPEG',quality=89,subsampling=0,optimize=True);mime='image/jpeg'
  v=self.view(b.getvalue());i=len(self.j['images']);self.j['images'].append({'bufferView':v,'mimeType':mime});t=len(self.j['textures']);self.j['textures'].append({'source':i,'sampler':0});self.tcache[k]=t;return t
 def prim(self,m,group):
  P=np.concatenate([x['P'] for x in group]);N=np.concatenate([x['N'] for x in group]);uv=np.concatenate([x['uv'] for x in group]);offs=np.cumsum([0]+[len(x['P']) for x in group[:-1]]);I=np.concatenate([x['I'].reshape(-1)+int(o) for x,o in zip(group,offs)]);attr={'POSITION':self.arr(P,5126,'VEC3',34962,True),'NORMAL':self.arr(N,5126,'VEC3',34962),'TEXCOORD_0':self.arr(uv,5126,'VEC2',34962)}
  if any(x.get('col') is not None for x in group):
   col=np.concatenate([x['col'] if x.get('col') is not None else np.ones((len(x['P']),3),'f4') for x in group]);attr['COLOR_0']=self.arr(col,5126,'VEC3',34962)
  ip=self.arr(I,5123 if len(P)<65535 else 5125,'SCALAR',34963)
  self.j['meshes'][0]['primitives'].append({'attributes':attr,'material':m,'indices':ip})
 def save(self,p):
  self.b.extend(b'\0'*(-len(self.b)%4));self.j['buffers']=[{'byteLength':len(self.b)}]
  for k in ['images','textures','samplers']:
   if not self.j[k] or k=='samplers' and not self.tcache:self.j.pop(k)
  sj=json.dumps(self.j,ensure_ascii=False,separators=(',',':')).encode('utf8');sj+=b' '*(-len(sj)%4)
  p.write_bytes(struct.pack('<4sII',b'glTF',2,len(sj)+len(self.b)+28)+struct.pack('<I4s',len(sj),b'JSON')+sj+struct.pack('<I4s',len(self.b),b'BIN\0')+self.b)
def remat(w,g,k,i,cache,texture_refs):
 mat=copy.deepcopy(g.j.get('materials',[{}])[i]);mat.pop('extensions',None);mat.pop('extras',None);pbr=mat.setdefault('pbrMetallicRoughness',{});pbr.setdefault('roughnessFactor',.82);pbr.setdefault('metallicFactor',0)
 if k in ['genkan','alcove','heiwa']:pbr['metallicFactor']=0;pbr['roughnessFactor']=.95
 if k in ['kyomanga','kyodojo','kyorest'] and 'metallicRoughnessTexture' not in pbr:pbr['roughnessFactor']=.78
 # Source translucency must be preserved; JPEG on opaque inputs only, normal/metal channels remain non-colour data.
 for dic,role in [(pbr,'baseColorTexture'),(pbr,'metallicRoughnessTexture'),(mat,'normalTexture'),(mat,'occlusionTexture'),(mat,'emissiveTexture')]:
  if role not in dic:continue
  tx=dic[role];t=g.j['textures'][tx['index']];ii=t['source'];im=g.image(ii);alpha=role=='baseColorTexture' and mat.get('alphaMode') in ['BLEND','MASK'];ms=1536 if role=='baseColorTexture' and k in ['genkan','alcove','heiwa','kyomanga','store','house1','house2','house3'] else 1024 if role=='baseColorTexture' else 512
  tx['index']=w.tex(im,'orig:'+str(ii),alpha,ms)
  tx['texCoord']=0
  if 'extensions' in tx:tx.pop('extensions')
 if k=='flowers' and g.j['materials'][i].get('extensions',{}).get('KHR_materials_transmission',{}).get('transmissionFactor',0)>.2:
  mat['alphaMode']='BLEND';pbr['baseColorFactor']=[.58,.68,.65,.21];pbr['metallicFactor']=0;pbr['roughnessFactor']=.22;mat['doubleSided']=True
 idx=len(w.j['materials']);w.j['materials'].append(mat);return idx
def scanned(w,key,texture_refs):
 # Measured source-layers from Poly Haven (CC0); original metric unwrapping on meshes missing authored UVs.
 table={'timber':('japanese_cedar_planks',[.68,.57,.47],.86),'lath':('japanese_wooden_wall',[.65,.6,.51],.84),'plaster':('plastered_wall',[.96,.93,.84],.88),'tile':('grey_roof_tiles',[.54,.53,.53],.67),'stone':('concrete_floor_02',[.83,.81,.77],.83),'metal':(None,[.17,.165,.145],.46),'glass':(None,[.16,.21,.215],.18),'paper':(None,[.77,.745,.64],.91),'mortar':('beige_wall_001',[.95,.92,.85],.87)}
 scan,col,r=table[key];mat={'name':'Y2004 '+key,'pbrMetallicRoughness':{'baseColorFactor':[*col,1],'roughnessFactor':r,'metallicFactor':.6 if key=='metal' else 0}}
 if scan:
  texture_refs.add(scan);mat['pbrMetallicRoughness']['baseColorTexture']={'index':w.tex(Image.open(SCAN/(scan+'_diff.jpg')),scan+'diff',maxs=768)}
  mat['normalTexture']={'index':w.tex(Image.open(SCAN/(scan+'_nor_gl.jpg')),scan+'nor',maxs=512),'scale':.42 if key=='tile' else .48}
  orm=Image.open(SCAN/(scan+'_arm.jpg'));tex=w.tex(orm,scan+'arm',maxs=384);mat['occlusionTexture']={'index':tex,'strength':.38};mat['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':tex};mat['pbrMetallicRoughness']['roughnessFactor']=1.
 elif key=='glass':mat['alphaMode']='BLEND';mat['doubleSided']=True;mat['pbrMetallicRoughness']['baseColorFactor'][3]=.4
 w.j['materials'].append(mat);return len(w.j['materials'])-1
def triplanar(m,key):
 # Split geometric chart seams without converting hard edges to smooth; charts stay metric in vertex space.
 P,N,I=m['P'],m['N'],m['I'];fn=np.abs(np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]));axis=fn.argmax(1); groups=[]; newlen=0; Ps=[];Ns=[];uvs=[];Is=[]
 period={'tile':1.4,'plaster':1.4,'lath':1.2,'stone':1.8,'timber':1.35}.get(key,1.2)
 for ax in range(3):
  ids=I[axis==ax]; 
  if not len(ids):continue
  vi,ii=np.unique(ids,return_inverse=True);Q=P[vi];uv=Q[:,[(2,1),(0,2),(0,1)][ax]].copy()/period;uv[:,1]*=-1
  if key=='timber' and np.ptp(Q[:,1])>max(np.ptp(Q[:,0]),np.ptp(Q[:,2]))*1.22:uv=uv[:,::-1]
  Ps.append(Q);Ns.append(N[vi]);uvs.append(uv);Is.append(ii.reshape(-1,3)+newlen);newlen+=len(vi)
 return dict(P=np.concatenate(Ps),N=np.concatenate(Ns),uv=np.concatenate(uvs),I=np.concatenate(Is),col=None)
def kind(k,idx,m):
 if k=='village':return ['timber','lath','plaster','metal','mortar','lath','tile'][m['m']]
 p=m['P'];a=p.min(0);b=p.max(0);dim=b-a;x,y,z=(a+b)/2;n=m['name'].lower();area=np.prod(sorted(dim)[-2:])
 if 'woodboard' in n:return 'lath' if area>2 else 'timber'
 if 'entrad' in n or 'sidewalk'in n:return 'stone'
 if y>7.7 and (dim[0]>.4 or dim[2]>.4):return 'tile' if idx not in [168,172,191,193] else 'plaster'
 if 'parede' in n or (area>7 and min(dim)<.4):return 'plaster'
 if 'cylinder' in n and (y>3 and y<3.7 or y>3.65 and y<4.6 and x<-1.3):return 'tile'
 if 'cylinder' in n and dim[1]>3:return 'metal'
 if 'plane' in n and min(dim)<.08 and area>.16 and y>.7:
  if .9<y<3.4 or 4.8<y<7.5:return 'glass'
 if min(dim)<.04 and area>1.5 and y>6.9:return 'paper'
 if y<.75 and area>.45:return 'stone'
 if 'cylinder' in n or 'circle'in n or 'grid' in n:return 'metal'
 return 'timber'
def adapt(k):
 cfg=CONFIG[k];g=GLB(SRC/(k+'.glb'));ms=g.meshes();m0=SRC/(k+'.json');orig=json.loads(m0.read_text());assert orig['license']['slug'] in ['by','cc0'];assert hashlib.sha256((SRC/(k+'.glb')).read_bytes()).hexdigest()==orig['source_sha256']
 refs=set();w=Writer();groups=collections.defaultdict(list);matc={};selected=[]
 for i,m in enumerate(ms):
  if (k=='chuo' and ('street' in m['name'].lower() or 'sidewalk' in m['name'].lower())) or (k=='flowers' and i==0) or (k=='heiwa' and i==0):continue
  if k=='chuo' and m['P'][:,1].max()<.018:continue
  if not len(m['I']):continue
  selected.append((i,m))
 if not selected:raise ValueError(k)
 A=rmat(-cfg[0]); 
 for i,m in selected:
  m['key']=kind(k,i,m) if k in ['chuo','village'] else m['m'];m['P']=m['P']@A.T;m['N']=m['N']@A.T
 lo,hi=bounds([m for _,m in selected]);scale=cfg[1]/(hi[0]-lo[0]);offset=np.array([(lo[0]+hi[0])/2,lo[1],hi[2]])
 for i,m in selected:
  m['P']=np.asarray((m['P']-offset)*scale,'f4');key=m['key'];
  if key not in matc:matc[key]=scanned(w,key,refs) if isinstance(key,str) else remat(w,g,k,key,matc,refs)
  groups[matc[key]].append(triplanar(m,key) if isinstance(key,str) else m)
 for idx,group in groups.items():w.prim(idx,group)
 out=OUT/(k+'.glb');out0=QA/(k+'-unpacked.glb');w.save(out0)
 nin=sum(len(m['I'])for _,m in selected);opts=['-noq','-mm']
 if cfg[2] and nin>cfg[2]:opts+=['-si',f'{cfg[2]/nin:.5f}','-sp','-se','0.004']
 run=subprocess.run([str(opt),'-i',str(out0),'-o',str(out),*opts],capture_output=True,text=True)
 if run.returncode:raise ValueError(run.stderr)
 out0.unlink();ng=GLB(out);y=ng.meshes();l,h=bounds(y);proof={**orig,'adapted_file':out.name,'adapted_bytes':out.stat().st_size,'adapted_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'triangles_before':nin,'triangles':sum(len(m['I'])for m in y),'draws':len(y),'bounds_min':l.tolist(),'bounds_max':h.tolist(),'source_front_angle_degrees':cfg[0],'source_uniform_metric_scale':float(scale),'source_pivot_rotated_xyz':offset.tolist(),'texture_sources':sorted(refs),'modifications':'Metric rescale and floor/front pivot, baked transforms, local PBR texture sampling, texture optimization and WebGL batches. '+('Original roof, wood, foundations and glazing remapped with metric, tileable photographic CC0 materials. 'if refs else '')+('Source display base or museum environment removed. 'if k in ['chuo','flowers','heiwa'] else '')+'No footage, no screenshots or extra music.'}
 (QA/(k+'-ready.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(k,proof['triangles'],proof['draws'],h-l,out.stat().st_size,flush=True)
if __name__=='__main__':
 for k in sys.argv[1:] or list(CONFIG):adapt(k)
