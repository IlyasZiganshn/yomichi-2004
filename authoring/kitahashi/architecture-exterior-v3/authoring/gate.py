"""Restore physical joinery in two CC BY Kyoto surveys, on the original parcels.
Build against output of arch-work/rebuild.py; do not patch frozen public assets.
World length unit is the metre. No exterior photographic facade image is kept.
"""
from pathlib import Path
import os,sys,json,copy,hashlib,collections,subprocess
ROOT=Path(os.environ['YOMI_ARCH_SOURCE']).resolve()
sys.path.insert(0,str(ROOT))
from openhouse import Writer,GLB,clip,rmat,Image,np,bounds
from PIL import ImageEnhance
HERE=Path(__file__).resolve().parent.parent
DEST=Path(os.environ.get('YOMI_EXTERIOR_OUT',HERE/'ready'))
SCAN=Path(os.environ['YOMICHI_SOURCE'])/'sources/scans'
A=DEST/'architecture';A.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
layout=[
 (79,110,180,16.65,15.65,0,6.57,9.08,6.45,'Tobacco-lane neighbour'),
 (71,57,0,18.14,31.83,180,6.18,9.15,6.57,'Timber arcade residence')]
anchor=np.array([17.395,0,23.74]);D={
# exterior yaw, true survey wall offset (+z in facade frame), edge x0..x1, y0..y1, modelled source assembly, pocket type, setback
'N':[(0,3.918,-2.24,-.88,.065,2.03,'2_side_door','door',.24),(0,3.918,-.56,1.93,.56,2.09,'1_main_doors','room',.18),(0,3.918,-2.11,1.67,2.70,4.19,'2_main_window','shoji',.13),
(-90,2.928,-1.46,.20,.89,2.07,'1_side_window','shoji',.12),(-90,2.928,.89,2.72,2.80,4.11,'1_side_window','shoji',.12),
(90,2.52,-.70,1.13,.65,1.80,'1_side_window','shoji',.10),(180,4.537,-1.86,.73,1.00,2.11,'2_side_window','shoji',.15)],
'S':[(0,4.004,-2.76,-.43,.36,2.00,'1_side_window','room',.28),(0,3.659,.79,1.89,.065,1.93,'2_side_door','door',.36),(0,3.659,-2.72,-.68,2.26,3.60,'1_side_window','shoji',.12),(0,3.659,.27,2.22,2.27,3.57,'1_side_window','shoji',.13),
(90,3.089,-3.15,-1.49,.83,1.96,'2_side_window','shoji',.13),(90,3.089,.81,2.28,2.49,3.63,'2_side_window','shoji',.13),
(-90,3.09,-1.55,.68,.80,1.94,'1_side_window','shoji',.13),(180,4.57,-.66,.72,.98,1.92,'1_side_window','shoji',.16)]}
T={'plaster-n':('plastered_wall',[.88,.89,.86],.55,1.84),'plaster-s':('beige_wall_001',[.89,.86,.80],.57,1.50),'boards':('rough_wood',[.72,.66,.62],.68,1.38),'cedar':('japanese_cedar_planks',[.60,.55,.47],.57,1.20),'aged':('rough_wood',[.42,.35,.29],.58,1.02),'tile':('grey_roof_tiles',[.65,.69,.75],.69,1.46),'stone':('concrete_floor_02',[.78,.81,.86],.53,1.75)}
g=GLB(ROOT/'source/timber.glb');parts=collections.defaultdict(list);stats=collections.Counter()
for q in g.meshes():parts[q['name'].split('/')[1]].append(q)
w=Writer();groups=collections.defaultdict(list);mids={};logs=[];matlock={}
def norm(v):return v/np.maximum(np.linalg.norm(v,axis=1),1.e-9)[:,None]
def mid(k):
 if k in mids:return mids[k]
 if k in T:
  t,col,relief,period=T[k];mat={'name':'Measured '+k,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':col+[1.0],'roughnessFactor':1,'metallicFactor':0}}
  # Cedar scan contains a high-saturation oiled specimen. Retain its pore/luminance structure but restore weathered unsaturated colour. No baked directional light.
  for ch in ('diff','nor_gl','arm'):
   f=SCAN/(t+'_'+ch+'.jpg');im=Image.open(f);matlock[f.name]=sha(f)
   if ch=='diff' and t=='japanese_cedar_planks':im=ImageEnhance.Color(im.convert('RGB')).enhance(.18)
   ti=w.tex(im,t+ch,False,1024)
   if ch=='diff':mat['pbrMetallicRoughness']['baseColorTexture']={'index':ti}
   elif ch=='nor_gl':mat['normalTexture']={'index':ti,'scale':relief}
   else:mat['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':ti};mat['occlusionTexture']={'index':ti,'strength':.35}
 else:
  col,r,metal={'glass':([.77,.88,.84,.25],.16,0),'paper':([.68,.65,.57,1],.97,0),'bronze':([.23,.25,.25,1],.53,.68),'zinc':([.39,.42,.44,1],.58,.73),'paint':([.56,.57,.49,1],.73,.1),'shade':([.22,.22,.192,1],.87,0)}[k];mat={'name':'Recess '+k,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':col,'roughnessFactor':r,'metallicFactor':metal}}
  if k=='glass':mat['alphaMode']='BLEND'
 i=mids[k]=len(w.j['materials']);w.j['materials'].append(mat);return i
def tri(fn,pts):
 p=np.asarray(pts,'f4');n=np.cross(p[1]-p[0],p[2]-p[0]);n/=max(1.e-8,np.linalg.norm(n))
 if np.dot(fn,n)<0:p=p[[0,3,2,1]];n*=-1
 return dict(P=p,N=np.tile(n,(4,1)),uv=np.zeros((4,2),'f4'),I=np.array([[0,1,2],[0,2,3]],'i4'),col=None)
def uvmap(q,k):
 # Planar seams selected per geometric face; in-plane grain follows each rail/stile instead of streaking across end grain.
 P,N,I=q['P'],q['N'],q['I'];p=P[I];nr=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);ok=(nr*nr).sum(1)>1e-15;I=I[ok];nr=nr[ok]
 if not len(I):return
 ax=np.abs(nr).argmax(1);per=T.get(k,[0,0,0,1])[-1];ng=[]
 for a in range(3):
  ids=I[ax==a]
  if not len(ids):continue
  v,iv=np.unique(ids,return_inverse=True);s=P[v].copy();uv=s[:,[(2,1),(0,2),(0,1)][a]].copy()/per;uv[:,1]*=-1
  # Photographed rough timber has grain running along its horizontal U axis.
  if k in ('aged','cedar','boards') and np.ptp(uv[:,0])<.70*np.ptp(uv[:,1]):uv=uv[:,::-1].copy()
  ng.append(dict(P=s,N=N[v],uv=uv,I=iv.reshape(-1,3),col=None))
 return ng
def tx(q,yaw=0,move=(0,0,0)):
 R=rmat(yaw);return {**q,'P':q['P']@R.T+np.array(move),'N':q['N']@R.T}
def place(q,k,side=0,uv=True):
 qq=uvmap(q,k)if uv else[q]
 for p in qq or []: groups[mid(k)if isinstance(k,str)else k].append(tx(tx(p,side),rot,world-anchor))
def boundsface(q,side):return tx(q,-side)
def unframe(q,side):return tx(q,side)
def cutone(q,ap):
 side,z,x0,x1,y0,y1,_,_,_=ap;inframe=boundsface(q,side)
 if len(inframe['I'])==0:return q
 # Continuations of exterior survey awnings/balcony decoration touching the aperture are removed, leaving adjoining surveyed stonework untouched.
 q2=clip(inframe,[[x0,y0,z-1.0],[x1,y1,z+.90]],True)
 return unframe(q2,side)
def part(name,x0,x1,y0,y1,z0,z1,side,kmap=lambda m:'aged',slide=False):
 ms=parts[name];origdir={'1_main_doors':90,'2_main_window':90,'1_roof_main':90,'1_roof_support':90,'1_flags.002':90,'2_side_fan':180,'2_side_window':180}.get(name,0);ms=[tx(q,-origdir)for q in ms];lo,hi=bounds(ms);sc=np.array([x1-x0,y1-y0,z1-z0])/np.maximum(hi-lo,1e-7);out=[]
 # In the opaque donor a second coplanar wood polygon lies behind every original
 # 'Windows' patch. Transparently shading the patch alone would still show a
 # wooden sheet. Cut those backing triangles inside the surveyed pane boundary
 # while preserving the independent outer rabbet and the projecting muntins.
 panes={}
 for gg in ms:
  if g.j['materials'][gg['m']]['name']!='Windows':continue
  for t in gg['P'][gg['I']]:
   g0=t.min(0).copy();g1=t.max(0).copy()
   if min(g1[0]-g0[0],g1[1]-g0[1])<.04:continue
   key=tuple(np.round([*g0[:2],*g1[:2]],3));panes[key]=([g0[0]+.009,g0[1]+.009,-20],[g1[0]-.009,g1[1]-.009,20.])
 for q in ms:
  key=kmap(g.j['materials'][q['m']]['name'])
  if key!='glass':
   for rect in panes.values():
    if not len(q['I']):break
    q=clip(q,rect,True)
  if slide and len(q['I']):
   # Retract the lower sliding leaf sideways, preserving the independent head rail and one shut glazed leaf. The service aperture is now genuinely open.
   ww,hh=hi[0]-lo[0],hi[1]-lo[1]
   q=clip(q,[[lo[0]+ww*.30,lo[1]-.03,lo[2]-.2],[hi[0]+.2,hi[1]-hh*.085,hi[2]+.2]],True)
  if not len(q['I']):continue
  p={**q,'P':(q['P']-lo)*sc+[x0,y0,z0],'N':norm(q['N']/sc)}
  if key is not None:place(p,key,side);stats['donated '+name]+=len(q['I'])
def joineryMat(m):
 if m=='Windows':return 'glass'
 if m in ['Wood_2','Dark_Wood','Wood_4']:return 'aged'
 return 'cedar'
def box(k,x0,x1,y0,y1,z0,z1,side=0):
 P=np.array([[x,y,z]for z in[z0,z1]for y in[y0,y1]for x in[x0,x1]])
 for f,ids in [((0,0,1),[4,5,7,6]),((0,0,-1),[0,2,3,1]),((0,1,0),[2,6,7,3]),((0,-1,0),[0,1,5,4]),((-1,0,0),[0,4,6,2]),((1,0,0),[1,3,7,5])]:
  place(tri(f,P[ids]),k,side)
def lined(ap,n):
 side,z,x0,x1,y0,y1,name,mode,setback=ap;d=z-setback;w0=x1-x0;h=y1-y0;s=.044;inside=.86 if mode=='shoji'else .92
 # Matching physical reveals span wall opening to glazing; side jambs have visible depth when viewed obliquely.
 for k,X0,X1,Y0,Y1 in [('cedar',x0-s,x0+s,y0-s,y1+s),('cedar',x1-s,x1+s,y0-s,y1+s),('aged',x0+s,x1-s,y1-s,y1+s),('stone'if y0<.1 else 'cedar',x0+s,x1-s,y0-s,y0+s)]:
  box(k,X0,X1,Y0,Y1,d-.04,z+.026,side)
 part(name,x0+s*.4,x1-s*.4,y0+s*.25,y1-s*.3,d-.10,d,side,joineryMat,slide=(mode=='room' and n=='N'))
 if mode=='door':
  # Donation is a solid leaf, not a portal/walk permission. Real threshold/landing remains within existing collider.
  box('stone',x0-.09,x1+.09,max(.014,y0-.07),y0+.009,z+.015,z+.24,side)
 if mode=='shoji':
  # Independent interior panel 0.55m behind actual translucent glass. Physical ribbon-frame, not a printed row of windows.
  back=z-inside
  box('paper',x0-.22,x1+.22,y0-.18,y1+.18,back-.04,back,side)
  for tx1 in np.linspace(x0,x1,4)[1:-1]:box('cedar',tx1-.011,tx1+.011,y0,y1,back,back+.02,side)
  for ty in [y0+h*.30,y0+h*.68]:box('cedar',x0,x1,ty-.008,ty+.008,back,back+.018,side)
 if mode in ('shoji','room'):
  # Returns darken/brighten from real radiance; no flat black rectangle behind a window.
  back=z-inside if mode=='shoji' else z-1.23
  box('plaster-n'if n=='N'else'plaster-s',x0-.18,x0-.03,y0-.25,y1+.22,back-.05,d,side)
  box('plaster-n'if n=='N'else'plaster-s',x1+.03,x1+.18,y0-.25,y1+.22,back-.05,d,side)
  box('boards',x0-.19,x1+.19,y0-.22,y0-.16,back,d,side);box('plaster-n',x0-.19,x1+.19,y1+.13,y1+.18,back,d,side)
 logs.append(dict(house=n,side_yaw=side,wall_depth=z,rectangle=[x0,y0,x1,y1],source_joinery=name,opening=mode,setback_m=setback))
def room(which):
 if which=='N':
  from showa import install
  stats['cropped actual Showa service hatch']=install(ROOT,w,place)
  return
 k,offset,sc= ('alcove',np.array([.69,.20,5.04]),.90) if which=='N' else ('genkan',np.array([-1.44,.03,5.27]),.91)
 gg=GLB(ROOT/'ready'/(k+'.glb'));mat=copy.deepcopy(gg.j['materials'][0]);P=mat['pbrMetallicRoughness'];P['metallicFactor']=0;P['roughnessFactor']=.93
 for dic,typ in [(P,'baseColorTexture'),(P,'metallicRoughnessTexture'),(mat,'normalTexture'),(mat,'occlusionTexture')]:
  if typ in dic:
   id=gg.j['textures'][dic[typ]['index']]['source'];dic[typ]['index']=w.tex(gg.image(id),k+str(id),False,1024)
 mi=len(w.j['materials']);w.j['materials'].append(mat);mat['name']='Measured interior: '+k
 for q in gg.meshes():
  q=clip(q,[[-2.0,-.1,-6.0],[2.0,2.60,-2.25]],False);q['P']=q['P']*sc+offset;place(q,mi,0,False);stats['geometry of real indoor scan '+k]+=len(q['I'])
def facebands(ms,n):
 # True shell is partitioned at plinth/wainscot/cornice elevations, not replaced by an idealized six-sided prism.
 for q in ms:
  if not len(q['I']):continue
  p=q['P'][q['I']];fn=norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]));yc=p[:,:,1].mean(1);roof=(np.abs(fn[:,1])>.58)&(yc>(4.27 if n=='N'else 3.91));base=(np.abs(fn[:,1])>.58)&(yc<.37)
  for key,ii in [('tile',roof),('stone',base),(None,~(roof|base))]:
   if not ii.any():continue
   q1={**q,'I':q['I'][ii]};vi,iv=np.unique(q1['I'],return_inverse=True);q1={**q1,'P':q1['P'][vi],'N':q1['N'][vi],'uv':q1['uv'][vi],'I':iv.reshape(-1,3),'col':None}
   if key:place(q1,key);continue
   for y0,y1,tex in [(-1,.245,'stone'),(.245,1.08 if n=='N'else 1.48,'boards' if n=='N'else 'cedar'),(1.08 if n=='N'else 1.48,2.41 if n=='N'else 2.08,'plaster-n'if n=='N'else'plaster-s'),(2.41 if n=='N'else 2.08,2.57 if n=='N'else 2.21,'aged'),(2.57 if n=='N'else 2.21,10,'plaster-n' if n=='N'else'boards')]:
    qq=clip(q1,[[-20,y0,-20],[20,y1,20]],False)
    if len(qq['I']):place(qq,tex)
def ornament(n):
 if n=='N':
  # Reuse original tiled eave and its intact actual bracket assembly, fitted in a non-uniform run. No widening of the occupied parcel.
  part('1_roof_main',-2.72,2.36,2.22,2.58,3.89,4.47,0,lambda m:'tile');part('1_roof_support',-2.62,2.25,2.14,2.43,3.88,4.39,0,lambda m:'aged')
  # Shallow timber lattice guards a sunlit sash, with separate steel mounting block.
  part('2_side_balcony',-2.12,1.68,2.65,3.03,3.98,4.23,0,lambda m:'aged')
  part('1_side_box.001',2.01,2.39,.46,1.18,3.928,4.13,0,lambda m:'aged'if '4'in m else 'zinc')
 else:
  part('2_side_fan',1.85,2.69,2.02,2.72,3.688,3.98,0,lambda m:'bronze'if m in ('Grey','Wood_5','Wood_2')else'paint')
  part('1_side_roof',-.02,2.14,1.94,2.22,3.65,4.19,0,lambda m:'zinc' if m=='Wood_4'else'aged')
  part('1_side_minibox',-2.9,-2.68,1.48,1.78,3.985,4.14,0,lambda m:'paint')
def run():
 global rot,world
 for n,l in zip(['N','S'],layout):
  num,b,ang,cx,cz,rot,wx,wz,ht,label=l;world=np.array([cx,.075,cz]);p=ROOT/'survey/picks'/f'kyoh_data_data{num}__{b}.glb';GG=GLB(p);ms=[tx(q,-ang)for q in GG.meshes()];l0,h0=bounds(ms);sc=np.array([wx,ht,wz])/(h0-l0);o0=(l0+h0)/2;o0[1]=l0[1]
  for q in ms:q['P']=(q['P']-o0)*sc;q['N']=norm(q['N']/sc)
  for ap in D[n]:ms=[cutone(q,ap) for q in ms if len(q['I'])]
  facebands(ms,n)
  for ap in D[n]:lined(ap,n)
  ornament(n);room(n)
 for i,gs in groups.items():w.prim(i,gs)
 out=A/'kyoto-gate.glb';raw=DEST/'gate-unoptimized.glb';w.save(raw)
 cmd=[str(ROOT/'node_modules/.bin/gltfpack'),'-i',str(raw),'-o',str(out),'-noq','-mm','-si','0.18','-sp','-se','0.0045'];subprocess.run(cmd,check=True);raw.unlink();gg=GLB(out);ms=gg.meshes();bounds2=bounds(ms);prov={'file':out.name,'sha256':sha(out),'bytes':out.stat().st_size,'draws':len(ms),'triangles':sum(len(q['I'])for q in ms),'local_bounds':[r.tolist()for r in bounds2],'frozen_global_anchor':anchor.tolist(),'survey_geometry_inputs':[{a:row[a] for a in ('gml_id','year','id','tile_sha256','url')} for row in next(r for r in read(ROOT/'survey/ready/provenance.json')if r['adapted_file']==out.name)['buildings']],'licensed_geometry_sources':[read(ROOT/'source'/(k+'.json'))for k in ['timber','genkan','showa']],'metric_texture_hashes':matlock,'donor_geometry':stats,'apertures':logs,'development_note':'Survey walls cut to reveal independent sash/door geometry, timber returns, jambs, sill, glass and physically separate privacy paper/screens and measured 3D interiors. Original roof, parcel positions, survey heights, side envelope and colliders retained. Non-public interiors are scenery, not walkable. Exterior plaster/timber/roof are measured CC0 maps with metric UV, normal and packed AO/roughness. Original 2025 survey does not prove unchanged 2004 visual appearance.'}
 (DEST/'GATE-provenance.json').write_text(json.dumps(prov,indent=2,ensure_ascii=False));print(out,prov['bytes'],prov['triangles'],prov['draws'],len(logs),flush=True)
if __name__=='__main__':run()
