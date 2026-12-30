"""Transform actual MLIT street block with its original frontage/roads to non-walkable neighbourhood parcels."""
from select_blocks import *
import os
ARCH=Path(os.environ['YOMI_ARCH_SOURCE']);sys.path.insert(0,str(ARCH))
from plateau_pack import data,GLB,Writer,PS,PD,SUR,atlased,Image,ImageOps
from adapt import triplanar
from survey_district import trim
import gzip
T=np.frombuffer(gzip.decompress((H/'terrain.xyz-f32.gz').read_bytes()),'<f4').reshape(-1,3,3)
def terrain(x,z):
 A=T[:,0];U=T[:,1]-A;V=T[:,2]-A;den=U[:,0]*V[:,2]-U[:,2]*V[:,0];den=np.where(abs(den)<1e-9,np.nan,den)
 s=((x-A[:,0])*V[:,2]-(z-A[:,2])*V[:,0])/den;t=(U[:,0]*(z-A[:,2])-U[:,2]*(x-A[:,0]))/den;ok=(s>=-.0001)&(t>=-.0001)&(s+t<=1.0001);return float((A[ok,1]+s[ok]*U[ok,1]+t[ok]*V[ok,1]).max())if ok.any()else 0.

from scipy.spatial import Delaunay
import hashlib,struct,collections,gzip
from scipy.interpolate import RegularGridInterpolator
R=H/'ready';R.mkdir(exist_ok=True);O=R/'architecture';O.mkdir(exist_ok=True);SC=Path(os.environ['YOMICHI_SOURCE'])/'sources/scans'
# Low-frequency physical grade is the original static terrain. Use actual triangular interpolation, not a base at sea level.
terrainCache={}
def y(x,z):
 k=(round(x,2),round(z,2))
 if k not in terrainCache:terrainCache[k]=terrain(float(x),float(z))
 return terrainCache[k]
def polyclip(poly,a,s,b):
 inside=[]
 for i,P in enumerate(poly):
  Q=poly[(i+1)%len(poly)];l=(P[a]-b)*s;r=(Q[a]-b)*s
  if l>=0:inside.append(P)
  if l*r<0:inside.append(P+(Q-P)*(l/(l-r)))
 return inside
def cliprect(p,b):
 if len(p)>1 and np.linalg.norm(p[0]-p[-1])<.0001:p=p[:-1]
 for a,s,lim in [(0,1,b[0]),(0,-1,b[1]),(1,1,b[2]),(1,-1,b[3])]:
  if len(p)<3:return []
  p=polyclip(p,a,s,lim)
 return p
def tri(poly):
 # Ear clipping of a simple possibly concave source footprint. MAPBOX MVT geometry is supplied in quadratic metre coordinates.
 a=np.array(poly);keep=np.r_[True,np.linalg.norm(a[1:]-a[:-1],axis=1)>.02];a=a[keep]; 
 if len(a)>2 and np.linalg.norm(a[0]-a[-1])<.01:a=a[:-1]
 if len(a)<3:return []
 dif=lambda A,B,C: (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
 # earcut orientation. Source MultiPolygons are handled separately; interior rings excluded by centroid below.
 area=(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1)).sum()
 if area<0:a=a[::-1]
 ids=list(range(len(a)));out=[]
 while len(ids)>2:
  found=False
  for i in range(len(ids)):
   k,l,m=ids[i-1],ids[i],ids[(i+1)%len(ids)];A,B,C=a[k],a[l],a[m]
   if abs(dif(A,B,C))<1e-7:ids.pop(i);found=True;break
   if dif(A,B,C)<0:continue
   if any(dif(A,B,a[t])>1e-7 and dif(B,C,a[t])>1e-7 and dif(C,A,a[t])>1e-7 for t in ids if t not in [k,l,m]):continue
   out.append(np.stack((A,B,C)));ids.pop(i);found=True;break
  if not found: break
 return out
def pieces(f):return data(PS/(f+'.glb'))
def inside(q,r):
 x,z=q;v=False
 for i,a in enumerate(r):
  b=r[(i+1)%len(r)]
  if (a[1]>z)!=(b[1]>z)and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]:v=not v
 return v
def roadmesh(reg,atlasGroup):
 roads=jsonr(H/'roads.json');B=REG[reg][4];anyids=[];pts=[];seen=set()
 for r in roads:
  if not r['id']:continue
  for poly in r['p']:
   pg=target(np.asarray(poly[0]),reg);lo,hi=pg.min(0),pg.max(0)
   if hi[0]<B[0]or lo[0]>B[1]or hi[1]<B[2]or lo[1]>B[3]:continue
   holes=[target(h,reg)for h in poly[1:]];p=cliprect(pg,B)
   if not len(p):continue
   for t in tri(p):
    # split only long triangles, following measured process; interior road holes are not painted over.
    stack=[t]
    while stack:
     q=stack.pop();u=np.roll(q,-1,axis=0)-q;l2=(u*u).sum(1);i=int(l2.argmax())
     if l2[i]>36.:
      A,C,B0=q[i],q[(i+1)%3],q[(i+2)%3];mid=(A+C)/2;stack.extend([np.stack([A,mid,B0]),np.stack([mid,C,B0])]);continue
     if holes and any(inside(q.mean(0),h)for h in holes):continue
     key=tuple(tuple(v)for v in np.round(q,2));key=tuple(sorted(key));
     if key not in seen:pts.append(q);seen.add(key)
   anyids.append([r['id'],r['tile']])
 if not pts:return [],[]
 q=np.concatenate(pts);p=np.stack([q[:,0],[y(x,z)+.044 for x,z in q],q[:,1]],1);I=np.arange(len(q)).reshape(-1,3)[:,[0,2,1]];n=np.tile([0.,1.,0.],(len(q),1));return [dict(P=p,N=n,I=I,uv=q/3.45,col=None)],sorted(set(tuple(a)for a in anyids))
def sectors():
 bs=jsonr(H/'selection.json');nw={};out=[];inst=[];proofs=[];yearSet={};ext=[]
 for reg,rows in bs.items():
  models={};guide={};groups=collections.defaultdict(list);mat={};radius=max(np.linalg.norm(REG[reg][1])/2,40);cx,cz=REG[reg][2];origin=np.array([cx,0.,cz]);W=Writer()
  # Each sector has a single texture atlas using only texels of included houses. Keep several real buildings in each draw instead of submitting hundreds of tiny materials.
  # Local urban lots do not depend on other game packs, all images are embedded and locally licensed.
  def mkey(k):
   if k in mat:return mat[k]
   if k=='facade':m={'name':'Photographic facade atlas','doubleSided':True,'pbrMetallicRoughness':{'roughnessFactor':.87,'metallicFactor':0}}
   else:
    tex={'roof':'grey_roof_tiles','party':'plastered_wall','road':'clean_asphalt','sugi':'japanese_wooden_wall'}[k];iv=Image.open(SC/(tex+'_diff.jpg'));tx=W.tex(iv,k,False,512 if k in ['roof','road']else 384);factor={'roof':[.51,.54,.57,1],'road':[.64,.65,.65,1],'party':[.84,.78,.69,1],'sugi':[.52,.46,.40,1]}[k];m={'name':'Measured '+k,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':factor,'baseColorTexture':{'index':tx},'metallicFactor':0,'roughnessFactor':.88}}
   W.j['materials'].append(m);mat[k]=len(W.j['materials'])-1;return mat[k]
  at=Image.new('RGB',(1536,768),(114,111,99));maxb=len(rows);cols=math.ceil(math.sqrt(maxb*2));nr=math.ceil(maxb/cols);cw=at.width//cols;ch=at.height//nr;proof=[];tiles=collections.defaultdict(list)
  for rr in rows:tiles[rr['tile']].append(rr)
  i=0
  for tile,bs0 in tiles.items():
   g,D,Y,bt,td=pieces(tile);tileSha=hashlib.sha256((PS/(tile+'.b3dm')).read_bytes()).hexdigest()
   for rr in bs0:
    b=int(rr['key'].split('__')[-1]);assert bt['gml_id'][b]==rr['id'] and int(Y[b])==rr['year'];ms=D[b];L,Hi=np.min(np.concatenate([q['P']for q in ms]),axis=0),np.max(np.concatenate([q['P']for q in ms]),axis=0);center=(L+Hi)*.5;center[1]=L[1];world=target(rr['c'],reg);wz=world[1];wx=world[0];elev=y(wx,wz)-.10;phi=REG[reg][3];tp=math.radians(phi);M=np.array([[math.cos(tp),0,math.sin(tp)],[0,1,0],[-math.sin(tp),0,math.cos(tp)]])
    # shape in source tile and plot centre share one rotation, so roofs, gaps and setbacks remain individually surveyed.
    colors={};hastex=[m for m in ms if 'baseColorTexture' in g.j['materials'][m['m']]['pbrMetallicRoughness']];textured=sorted(set(m['m']for m in hastex));p0=[(i%cols)*cw,(i//cols)*ch];rs={}
    for j,mi in enumerate(textured):
     pr=g.j['materials'][mi]['pbrMetallicRoughness'];tx=g.j['textures'][pr['baseColorTexture']['index']];img=g.image(tx.get('source',tx.get('extensions',{}).get('EXT_texture_webp',{}).get('source')));chunk=[m for m in ms if m['m']==mi];im,mm=atlased(img,chunk);idx=0
     for k,m in enumerate(ms):
      if m['m']==mi:ms[k]=mm[idx];idx+=1
     sw=int(cw/len(textured));srect=(p0[0]+sw*j+2,p0[1]+2,sw-4,ch-4);im2=im.convert('RGB').resize((srect[2],srect[3]),Image.Resampling.LANCZOS);at.paste(im2,srect[:2]);rs[mi]=srect;colors[mi]=np.asarray(im2.resize((128,128)),dtype='f4')
    for m in ms:
     V=m['P']=(m['P']-center);q=V[m['I']];fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);fn/=np.maximum(.0001,np.linalg.norm(fn,axis=1))[:,None];gn=q[:,:,1].mean(1);roof=(abs(fn[:,1])>.55)&(gn>(Hi[1]-L[1])*.53);u=m['uv'][m['I']];mt=m['m']
     if mt in rs:
      c=u.mean(1);sp=np.stack([c,(u[:,0]+c)*.5,(u[:,1]+c)*.5,(u[:,2]+c)*.5],1);ij=(np.clip(sp,0,.999)*128).astype(int);sample=colors[mt][ij[:,:,1],ij[:,:,0]];plain=(sample.max(1)-sample.min(1)).max(1)<3
     else:plain=np.ones(len(q),bool)
     side=(np.abs(fn[:,1])<.45)&plain&(~roof);rest=~(side|roof)
     for key,sel in [('roof',roof),('party'if rr['year']>1958 or b%5!=0 else 'sugi',side),('facade'if mt in rs else 'party',rest)]:
      if not np.any(sel):continue
      vv=trim(m,sel)
      if key=='facade':
       x0,y0,ww,hh=rs[mt];vv['uv']=(np.clip(vv['uv'],0,1)*[ww,hh]+[x0,y0])/[at.width,at.height];vv['col']=None
      else:vv=triplanar(vv,{'roof':'tile','party':'plaster','sugi':'lath'}[key])
      vv['P']=vv['P']@M.T+[wx,elev,wz]-origin;vv['N']=vv['N']@M.T;groups[mkey(key)].append(vv)
    proof.append({'source_gml_id':rr['id'],'construction_year':rr['year'],'source_mesh_key':rr['key'],'source_tile':td['url'],'tile_sha256':tileSha,'lot_center_m':[round(wx,3),round(elev,3),round(wz,3)],'footprint':np.round(target(rr['foot'],reg),2).tolist()});i+=1
  if 'facade'in mat:W.j['materials'][mat['facade']]['pbrMetallicRoughness']['baseColorTexture']={'index':W.tex(at,'atlas',False,1536)}
  roads,rrids=roadmesh(reg,groups)
  for m in roads:m['P']-=origin;groups[mkey('road')].append(m)
  for mi,gs in groups.items():W.prim(mi,gs)
  file='higashi-'+reg+'.glb';f=O/file;W.save(f);x=GLB(f);ct=sum(len(m['I'])for m in x.meshes());name='horizon-'+reg
  out.append({'id':name,'url':'architecture/'+file});inst.append({'model':name,'position':origin.tolist(),'scale':[1,1,1],'yaw':0,'label':'Surveyed '+reg+' block: '+str(len(bs[reg]))+' constructions'});proofs.append({'file':file,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size,'triangles':ct,'draws':len(x.meshes()),'year_note':'City of Kyoto survey collected FY2025. Construction date fields establish only the building age, not a claim of unchanged appearance. Model placed in fictional Yomichi.','buildings':proof,'transport_surfaces':rrids,'area_bounds':REG[reg][4]});print(reg,len(proof),len(rrids),ct,f.stat().st_size,flush=True)
 (R/'horizon-placements.json').write_text(json.dumps({'models':out,'instances':inst,'solids':[],'extraWalk':[]},indent=2));(R/'HORIZON-provenance.json').write_text(json.dumps({'author':'City of Kyoto and Project PLATEAU, Ministry of Land Infrastructure Transport and Tourism (Japan)','license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','license_confirmation':'https://www.mlit.go.jp/plateau/faq/','roads_metadata':jsonr(WD/'road-lock.json') if (WD:=H/'source')else {},'models':proofs},ensure_ascii=False,indent=2));print('done')
if __name__=='__main__':sectors()
