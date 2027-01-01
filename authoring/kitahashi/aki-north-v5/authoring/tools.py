"""Source-measured 1938 and 1949 shells and original Japanese family-house assets, in three old Aki parcels.
All meshes are extracted from the recorded third-party originals; no template building generator.
"""
from fabricator import *
from PIL import ImageFile
ImageFile.MAXBLOCK=max(ImageFile.MAXBLOCK,8388608)
from model_parts import rmat
D=P;SUR=P/'survey-meshes';ROW='house-shitamachi-rowhouse-kit';BOX='house-tokyo-box-b-kit';SUB='house-suburban-a-kit';KOBA='tokyo-machi-koba-workshop-kit';NAR='house-tokyo-narrow-c-kit'
def cut(q,box):return clip(q,box,False)
def absent(q,box):return clip(q,box,True)
def take(q,ix):
 ids,i=np.unique(ix,return_inverse=True);return {**q,'P':q['P'][ids],'N':q['N'][ids],'uv':q['uv'][ids],'I':i.reshape(-1,3).astype('i4'),'col':None}
def affine(a,b,c,d):
 a,b,c,d=map(np.array,(a,b,c,d));return lambda p:(p-a)*(d-c)/np.maximum(1e-6,b-a)+c
def mult(s,rule,c,d,role,pre=None):
 qs=[pre(q) if pre else q for n,ms in s.parts.items()if re.fullmatch(rule,n)for q in ms];qs=[q for q in qs if len(q['I'])];assert qs,rule
 a,b=bounds(qs);F=affine(a,b,c,d)
 for q in qs:s.add(q,role,F)
 return F
def onfloor(s,rule,xyz,role,yaw=0):
 qs=[q for n,ms in s.parts.items()if re.fullmatch(rule,n)for q in ms];assert qs,rule
 a,b=bounds(qs);c=(a+b)*.5;c[1]=a[1];R=rmat(yaw);s.select(rule,lambda p:(p-c)@R.T+xyz,role)
def use(primary,source):
 if primary.src==source:return primary
 a=House(primary.k,source,primary.name,primary.world,primary.rot)
 for v in ['w','raws','record','scanm','scanlock','texSizes','mh','report']:setattr(a,v,getattr(primary,v))
 primary.report['donors'].append(a.meta)
 if a.lodmeta:primary.report.setdefault('offline_decorative_mesh_budget',{})[source]=a.lodmeta
 return a
def release(a):a.g.mm.madvise(mmap.MADV_DONTNEED)
def survey(s,k,F,profile,protect):
 meta=json.loads((SUR/(k+'.json')).read_text());f=SUR/(k+'.glb');assert sh(f)==meta['normalized_sha256'];s.report['survey']=meta
 rl=[];roof=s.measured('kawara');walls=s.measured('stucco')
 for i,m in enumerate(G(f).meshes()):
  t=m['P'][m['I']];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);y=t.mean(1)[:,1]
  for role,sel,mat in [('Roof/eaves',(n[:,1]>.33)&(y>1.7),roof),('Surveyed upper and side fabric',(n[:,1]<=.33)&(y>.7),walls)]:
   if not sel.any():continue
   q=take(m,m['I'][sel]);q=tx(q,F)
   for a in (protect[0]if mat==roof else protect[1]):
    if len(q['I']):q=absent(q,a)
   if not len(q['I']):continue
   p=q['P'];n=q['N'];q['uv']=(np.stack([np.where(np.abs(n[:,0])>np.abs(n[:,2]),p[:,2],p[:,0]),-p[:,1]],axis=1)/1.75).astype('f4')if mat==walls else np.stack([p[:,0]/.154,p[:,2]/.154],axis=1).astype('f4')
   q['_source']=[k,role,'Official measured surface '+str(i)];s.raws[mat].append(q);s.record[(role,k+':'+str(i))]+=len(q['I'])
   if mat==roof:
    t=q['P'][q['I']];n2=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(n2,axis=1);n2/=np.maximum(area[:,None],1e-8)
    for face,nm,a in zip(t,n2,area):
     if a>.22 and .64<nm[1]<.994 and face.mean(0)[1]>profile:rl.append(face)
 return rl
def edgecut(q,a,b,sign):
 p=q['P'];I=q['I']
 if not len(I):return q
 e=b-a;d=sign*(e[0]*(p[:,2]-a[1])-e[1]*(p[:,0]-a[0]));di=d[I];good=(di>=-1e-6).all(1);bad=(di< -1e-6).all(1)
 if good.all():return q
 if bad.all():return take(q,I[:0])
 vv=np.concatenate([p,q['N'],q['uv']],axis=1);new=[];added=0
 base=vv[I[good]].reshape(-1,8)
 for ix in I[~(good|bad)]:
  out=[]
  for j in range(3):
   l=ix[j];r=ix[(j+1)%3];dl=d[l];dr=d[r]
   if dl>=-1e-6:out.append(vv[l])
   if (dl< -1e-6 and dr>1e-6)or(dl>1e-6 and dr< -1e-6):out.append(vv[l]+(vv[r]-vv[l])*(dl/(dl-dr)))
  for j in range(1,len(out)-1):new.extend([out[0],out[j],out[j+1]])
 if new:base=np.concatenate([base,np.asarray(new,'f4')])
 return {**q,'P':base[:,:3].copy(),'N':base[:,3:6].copy(),'uv':base[:,6:8].copy(),'I':np.arange(len(base),dtype='i4').reshape(-1,3),'col':None}
def tiles(s,faces):
 """Refit actual RCK kawara moulding to each irregular surveyed gable, preserving donor 260-mm gauge.
 U/steep pitch coordinates globally aligned; never scale pitch waves to fit roofs. Real UV+normals maintained."""
 q=s.parts['RCK_TilesFront'][0];m=s.measured('kawara');coverage=0;tr=0
 for tri in faces:
  a,b,c=tri;n=np.cross(b-a,c-a);n/=np.linalg.norm(n);rise=-n[[0,2]]/n[1];rr=np.linalg.norm(rise);ev=rise/rr
  # Ridge usually runs along our local X or Z. Snap only texture/grain axes within 2 degrees, not the actual measured plane.
  if min(abs(ev))<.036:ev=(np.array([np.sign(ev[0]),0]) if abs(ev[0])>.5 else np.array([0,np.sign(ev[1])]))
  eu=np.array([ev[1],-ev[0]]);sl=np.sqrt(1+rr*rr);t=tri[:,[0,2]];uu=t@eu;vv=(t@ev)*sl;wu=3.640;wv=4.095*np.sqrt(1+.499326**2);sign=np.sign((t[1,0]-t[0,0])*(t[2,1]-t[0,1])-(t[1,1]-t[0,1])*(t[2,0]-t[0,0]))
  for i in range(int(np.floor(uu.min()/wu)),int(np.floor(uu.max()/wu))+1):
   for j in range(int(np.floor(vv.min()/wv)),int(np.floor(vv.max()/wv))+1):
    def trf(p):
     x,y,z=p.T;u=x+i*wu;v=((.525-z)*np.sqrt(1+.499326**2)+j*wv)/sl;pad=np.stack([u,u],axis=1)*eu+np.stack([v,v],axis=1)*ev;height=a[1]+(pad-a[[0,2]])@rise+(y+.499326*z-5.608952)*.87+.042
     return np.stack([pad[:,0],height,pad[:,1]],axis=1)
    # only original tri positions relevant to this roof triangle before numerical normal/UV transform.
    orig=q['P'];coords=(orig[:,[0,2]]);cmin,cmax=uu.min()-i*wu,uu.max()-i*wu;vcoord=(.525-orig[:,2])*np.sqrt(1+.499326**2)+j*wv;ix=q['I'];ok=(orig[ix,0].max(1)>=cmin-.001)&(orig[ix,0].min(1)<=cmax+.001)&(vcoord[ix].max(1)>=vv.min()-.001)&(vcoord[ix].min(1)<=vv.max()+.001)
    if not ok.any():continue
    z=tx(take(q,ix[ok]),trf)
    for k in range(3):z=edgecut(z,t[k],t[(k+1)%3],sign)
    if not len(z['I']):continue
    z['uv']=z['uv']*5.5;z['_source']=[s.src,'Real kawara on surveyed plane','RCK_TilesFront'];s.raws[m].append(z);tr+=len(z['I'])
  coverage+=.5*np.linalg.norm(np.cross(b-a,c-a))
 s.record[('Actual ceramic wave tiles; clipped to measured roof planes','RCK_TilesFront')]+=tr;s.report['tiled_survey']={'measured_surface_triangles':len(faces),'fitted_surface_area_m2':round(float(coverage),3),'separate_imported_kawara_triangles':tr,'tile_gauge_m':.260}
