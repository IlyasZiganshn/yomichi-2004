"""Independent exact source receiver raster witness for two ordinary R7 photos.
Actual camera and metric triangles, source UV/albedo/normal maps, installed native
field charts or actual imported SH/contact when applicable; no runtime edits."""
from pathlib import Path
import numpy as np,json,math,gzip,struct,hashlib,collections
from PIL import Image
D=Path.cwd();cap=D/'v6-r7-native-day/main';rt=D/'v6-r7-day-pages';auth=D/'v6-r7-prepared-day/authored';qa=D/'qa-v6/r7-live-rerun';out=D/'transport-v6/r7-room-audit';out.mkdir(exist_ok=True)
info=json.load(open(cap/'capture-input.json'));report=json.load(open(qa/'report.json'));irr=json.load(open(rt/'imports/irradiance.json'));assert info['inputDigest']==irr['inputDigest'];n=info['triangles'];G=np.memmap(cap/'mixed.f32','<f4','r',shape=(n,12))
FD=np.dtype([('mi','<i4'),('uv','<f4',(2,3,2)),('col','u1',(3,4)),('norm','i1',(3,4))]);F=np.memmap(cap/'face-info.bin',FD,'r',shape=(n,));matf=cap/'optical-materials.bin';f=matf.open('rb');magic,mc,tc,nc=struct.unpack('<4I',f.read(16));rows=[f.read(248)for i in range(mc)];meta=[struct.unpack('<6i16f',x[:88])for x in rows];alpha=np.array([x[0]for x in meta]);ds=np.array([x[1]for x in meta]);tex=[]
for i in range(tc):
 w,h=struct.unpack('<2I',f.read(8));off=f.tell();tex.append((w,h,off));f.seek(w*h*4,1)
assert not f.read();f.close();rawtex=np.memmap(matf,'u1','r');mt=[]
for x in rows:mt.append([struct.unpack_from('<4i6f',x,88+j*40)for j in range(4)])
ranges=[];j=0
for k,c in info['byModel'].items():ranges.append((j,j+c,k));j+=c
model=lambda i:next(k for a,b,k in ranges if a<=i<b)
oldT=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);old=np.frombuffer(gzip.decompress((auth/'scene.bin.gz').read_bytes()),oldT).reshape(-1,3);legacyIds=np.flatnonzero(old['flag'][:,0]!=-1);assert len(legacyIds)==info['byModel']['legacy'];raw=gzip.decompress((rt/'surface-field.bin.gz').read_bytes());magic,n0,k,W,H=struct.unpack_from('<5I',raw);assert magic==0x33534659 and n0==len(old);entries=np.frombuffer(raw,'<u4',k*4,20).reshape(-1,4);atlas=np.frombuffer(raw,'<f2',offset=20+16*k).reshape(H,W,4);rc={int(x[0]):x for x in entries};light=np.frombuffer(gzip.decompress((rt/'light.bin.gz').read_bytes()),'<f4').reshape(-1,4)
def interp(x,y,z,u,v):
 a=np.clip(u,0,1)*(z-1);b=np.clip(v,0,1)*(z-1);i=int(a);j=int(b);a-=i;b-=j;i2=min(i+1,z-1);j2=min(j+1,z-1);return ((atlas[y+j,x+i].astype(float)*(1-a)+atlas[y+j,x+i2].astype(float)*a)*(1-b)+(atlas[y+j2,x+i].astype(float)*(1-a)+atlas[y+j2,x+i2].astype(float)*a)*b)
L=np.array([.2126,.7152,.0722]);lum=lambda c: float(np.array(c)@L);sun=np.asarray(info['lightingProfile']['solarDirection']);linear=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def wrap(q,n,mode):
 if mode==33071:return min(max(q,0),n-1)
 if mode==33648:
  q=q%(n*2);return n*2-1-q if q>=n else q
 # pack uses 0/1/2? inspect actual values and map below
 if mode==1:return min(max(q,0),n-1)
 if mode==2:
  q=q%(n*2);return n*2-1-q if q>=n else q
 return q%n
def sample(mi,slot,face,weights,srgb=False):
 m=mt[mi][slot];ix,uv,ws,wt,*M=m
 if ix<0:return np.ones(4),None
 uv=weights@F[face]['uv'][uv]
 q=np.array([M[0]*uv[0]+M[1]*uv[1]+M[2],M[3]*uv[0]+M[4]*uv[1]+M[5]])
 w,h,off=tex[ix];x=q[0]*w-.5;y=q[1]*h-.5;xi=math.floor(x);yi=math.floor(y);u=x-xi;v=y-yi;c=np.zeros(4)
 for ii in range(2):
  for jj in range(2):
   a=wrap(xi+ii,w,ws);b=wrap(yi+jj,h,wt);z=rawtex[off+4*(b*w+a):off+4*(b*w+a)+4].astype(float)/255
   if srgb:z[:3]=linear(z[:3])
   c+=z*((u if ii else 1-u)*(v if jj else 1-v))
 return c,q.tolist()
# physical native chart center solar estimate on actual nearby geometry; use
# exact source ray through masks/clear glass, distant beyond 12m excluded.
rowsout=[];views=[('desktop-20-Moriyama-service-room.png',(55,302,82,263),12),('desktop-15-Komatsu-open-shop.png',(30,438,8,110),12)]
for name,roi,step in views:
 pho=next(x for x in report['photos']if x['file']==name);pose=pho['actualBefore'];eye=np.asarray(pose['eye']);fw=np.asarray(pose['fw']);fw/=np.linalg.norm(fw);right=np.cross(fw,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,fw);im=np.asarray(Image.open(qa/name).convert('RGB'));h,w=im.shape[:2];tf=math.tan(math.radians(33))
 lo=eye-np.array([10.,3,10]);hi=eye+np.array([10.,9,10]);ids=[];geom=[]
 for s in range(0,n,32768):
  T=np.asarray(G[s:min(n,s+32768),:9]).reshape(-1,3,3);keep=np.all(T.max(1)>=lo,1)&np.all(T.min(1)<=hi,1);ids.extend((np.flatnonzero(keep)+s).tolist());geom.append(T[keep].copy())
 ids=np.array(ids,'i4');T=np.concatenate(geom).astype(float);A=T[:,0];E=T[:,1]-A;Q=T[:,2]-A;N=np.cross(E,Q);N/=np.maximum(1e-20,np.linalg.norm(N,axis=1))[:,None];mi=F[ids]['mi']
 def hits(o,d,maxdist=12.,skip=-1):
  c=np.cross(d,Q);det=(E*c).sum(1);m=(abs(det)>1e-10)&((ds[mi]!=0)|(det>0))&(ids!=skip);inv=np.divide(1,det,out=np.zeros_like(det),where=m);v=o-A;u=(v*c).sum(1)*inv;k=np.cross(v,E);v2=k@d*inv;dist=(Q*k).sum(1)*inv;m&=(u>=-1e-7)&(v2>=-1e-7)&(u+v2<=1+1e-7)&(dist>1e-5)&(dist<maxdist)
  return [(int(i),float(dist[i]),float(u[i]),float(v2[i]))for i in np.flatnonzero(m)[np.argsort(dist[m])]]
 def opaque(o,d,maxdist=12.,skip=-1):
  for j,t,u,v in hits(o,d,maxdist,skip):
   fi=int(ids[j]);m=int(mi[j]);weights=np.array([1-u-v,u,v])
   if alpha[m] in (2,3,4):continue
   if alpha[m]==1:
    a,_=sample(m,0,fi,weights);al=meta[m][9]*(weights@F[fi]['col'][:,3]/255)*a[3]
    if al<meta[m][16]:continue
   return j,t,u,v
  return None
 for y in range(roi[2],roi[3],step):
  for x in range(roi[0],roi[1],step):
   ray=fw+right*((2*(x+.5)/w-1)*tf*w/h)+up*((1-2*(y+.5)/h)*tf);ray/=np.linalg.norm(ray);hh=opaque(eye,ray)
   if hh is None:continue
   j,t,u,v=hh;fi=int(ids[j]);m=int(mi[j]);weights=np.array([1-u-v,u,v]);pos=eye+ray*t;ng=N[j].copy();ng*=1 if ng@(-ray)>0 else -1;ns=weights@F[fi]['norm'][:,:3].astype(float)/127;ns/=max(1e-20,np.linalg.norm(ns));ns*=1 if ns@ng>0 else -1
   legacy=fi<len(legacyIds);oldid=int(legacyIds[fi])if legacy else None;chart=rc.get(oldid);base,buv=sample(m,0,fi,weights,not legacy);norm,nuv=sample(m,2,fi,weights);basefactor=np.array(meta[m][6:9]);cl=(weights@F[fi]['col'][:,:3])/255
   if legacy:
    tile=meta[m][5];mean=np.array(meta[m][18:21]);C=linear(np.clip(base[:3]if 14<=tile<=19 else (cl if tile==0 else cl*base[:3]/np.maximum(.1,mean)),.008,1))
   else:C=base[:3]*cl*basefactor
   field=interp(*map(int,chart[1:]),u,v)[:3]if chart is not None else (light[oldid,:3]if legacy else None)
   blocker=opaque(pos+ng*.006,sun,12.,fi)
   rec={'view':name,'pixel':[x,y],'photoRGB':im[y,x].tolist(),'photoLuma':lum(im[y,x]),'mixedFace':fi,'oldTri':oldid,'model':model(fi),'material':info['materialNames'][m],'mindex':m,'alpha':int(alpha[m]),'sourceUV':buv,'normalTextureUV':nuv,'normalTexel':norm[:3].tolist(),'normalTextureIndex':mt[m][2][0],'albedoLinear':C.tolist(),'albedoLuma':lum(C),'p':pos.tolist(),'ng':ng.tolist(),'sourceNs':ns.tolist(),'ray':ray.tolist(),'bary':[u,v],'chartSize':int(chart[3])if chart is not None else None,'fieldRGB':field.tolist()if field is not None else None,'fieldLuma':lum(field)if field is not None else None,'dotSun':float(ng@sun),'localCenterSunBlocker':[int(ids[blocker[0]]),model(int(ids[blocker[0]])),info['materialNames'][int(mi[blocker[0]])],blocker[1]]if blocker else None}
   rowsout.append(rec)
 print(name,'local triangles',len(ids),'source material census',collections.Counter((x['model'],x['material'],x['chartSize'])for x in rowsout if x['view']==name),flush=True)
summary=[]
for nm,_,_ in views:
 rows1=[x for x in rowsout if x['view']==nm]
 for key,count in collections.Counter((x['model'],x['material'],x['chartSize'])for x in rows1).most_common():
  group=[x for x in rows1 if (x['model'],x['material'],x['chartSize'])==key]
  if count<5:continue
  quant=lambda v:np.quantile(v,[0,.1,.5,.9,1]).tolist();r={'view':nm,'receiver':key,'count':len(group),'photoLuma':quant([x['photoLuma']for x in group]),'albedoLuma':quant([x['albedoLuma']for x in group]),'normalTextureLumaRange':quant([lum(x['normalTexel'])for x in group]),'centerSunBlocked':sum(x['localCenterSunBlocker']is not None for x in group),'fieldLuma':quant([x['fieldLuma']for x in group])if group[0]['fieldLuma'] is not None else None,'oldTriIds':sorted(set(x['oldTri']for x in group if x['oldTri']is not None))}
  A00=np.array([x['photoLuma']for x in group]);B0=np.array([x['albedoLuma']for x in group]);r['photoVsAlbedoCorrelation']=float(np.corrcoef(A00,B0)[0,1])if np.std(B0)>1e-9 else None
  if group[0]['fieldLuma']is not None:
   B=np.array([x['fieldLuma']for x in group]);r['photoVsBakedIndirectCorrelation']=float(np.corrcoef(A00,B)[0,1])if np.std(B)>1e-9 else None
  summary.append(r);print(r,flush=True)
(out/'source-room-audit.json').write_text(json.dumps({'status':'SOURCE_DIAGNOSTIC','inputDigest':info['inputDigest'],'actualPhotoSHA256':{name:hashlib.sha256((qa/name).read_bytes()).hexdigest()for name,_,_ in views},'surfaceFieldSHA256':hashlib.sha256((rt/'surface-field.bin.gz').read_bytes()).hexdigest(),'scope':'Exact QA camera actual source local first opaque receiver, source optical albedo and normal texels, actual installed legacy field; local solar center rays (12m max), not full-world final shader ablation; imported SH/contact not yet evaluated.','summary':summary,'samples':rowsout},indent=2))
