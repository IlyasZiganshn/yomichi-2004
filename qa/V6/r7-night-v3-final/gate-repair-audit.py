"""Read-only exact current ordinary night v2 photo/physical source proof.
Project authored utility patch polygon; actual nearest source rays and underlying
geometry separation; actual continuous probe E and source material albedo.
No browser, no source/game mutation."""
from pathlib import Path
import sys,json,struct,numpy as np,gzip,hashlib,math,collections
from PIL import Image
D=Path.cwd();stage=D/'v6-r7-night-v3-aa-pages';cap=D/'v6-r7-native-night/main';qa=D/'qa-v6/night-v3-aa-final-short';out=D/'transport-v6/r7-night-gate-patch-audit'
# Reuse exact independent continuous field functions against actual current stage.
p=D/'night-road-v6/verify_continuous_town.py';s=p.read_text();sys.argv=[str(p),str(stage),str(out)];exec(s[:s.index('# Full grid interior')],globals())
assert (stage/'town-field.mjs').read_bytes()==(D/'night-road-v6/overlay/town-field.mjs').read_bytes()
# Current actual floor .001 is unchanged; bounded photographic shoulder separate.
r=json.load(open(qa/'report.json'));photo=next(x for x in r['photos']if x['label']=='02-gate-interior');im=np.asarray(Image.open(qa/photo['file']).convert('RGB'));h,w=im.shape[:2];eye=np.array(photo['actualBefore']['eye']);fw=np.array(photo['actualBefore']['forward']);rt=np.cross(fw,[0,1,0]);rt/=np.linalg.norm(rt);up=np.cross(rt,fw);tf=math.tan(math.radians(33))
info=json.load(open(cap/'capture-input.json'));assert info['inputDigest']==d['inputDigest'];n=info['triangles'];G=np.memmap(cap/'mixed.f32','<f4','r',shape=(n,12));FD=np.dtype([('mi','<i4'),('uv','<f4',(2,3,2)),('col','u1',(3,4)),('norm','i1',(3,4))]);F=np.memmap(cap/'face-info.bin',FD,'r',shape=(n,));matpath=cap/'optical-materials.bin';f=matpath.open('rb');magic,mc,tc,nc=struct.unpack('<4I',f.read(16));mr=[f.read(248)for _ in range(mc)];mm=[struct.unpack('<6i16f',x[:88])for x in mr];maps=[[struct.unpack_from('<4i6f',x,88+j*40)for j in range(4)]for x in mr];tex=[]
for i in range(tc):
 w0,h0=struct.unpack('<2I',f.read(8));off=f.tell();tex.append((w0,h0,off));f.seek(w0*h0*4,1)
f.close();TEX=np.memmap(matpath,'u1','r')
lo0=np.array([20.,-.3,19.5]);hi0=np.array([29.,.9,28.5]);ids0=[];T0=[]
for first in range(0,n,32768):
 T=G[first:min(first+32768,n),:9].reshape(-1,3,3);k=np.all(T.max(1)>=lo0,axis=1)&np.all(T.min(1)<=hi0,axis=1)&(T[:,:,1].max(1)<.9);ids0.extend((np.flatnonzero(k)+first).tolist());T0.append(T[k].copy())
ids0=np.asarray(ids0,'i4');T=np.concatenate(T0).astype(float);P0=T[:,0];E0=T[:,1]-P0;E1=T[:,2]-P0;mids=F[ids0]['mi'];N0=np.cross(E0,E1);N0/=np.maximum(1e-20,np.linalg.norm(N0,axis=1))[:,None]
def hit(ray):
 c=np.cross(ray,E1);det=(E0*c).sum(1);ok=abs(det)>1e-10;iv=np.divide(1,det,out=np.zeros_like(det),where=ok);q=eye-P0;u=(q*c).sum(1)*iv;v=(np.cross(q,E0)@ray)*iv;t=(np.cross(q,E0)*E1).sum(1)*iv;ok&=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>0)&(t<60);i=np.flatnonzero(ok);return [(int(j),float(t[j]),float(u[j]),float(v[j]))for j in i[np.argsort(t[i])]]
def ray(x,y):
 q=fw+rt*((2*(x+.5)/w-1)*tf*w/h)+up*((1-2*(y+.5)/h)*tf);return q/np.linalg.norm(q)
def sample(mi,slot,face,b,srgb=False):
 ix,uv,ws,wt,*M=maps[mi][slot]
 if ix<0:return np.ones(4),None
 z=b@F[face]['uv'][uv];UV=np.array([M[0]*z[0]+M[1]*z[1]+M[2],M[3]*z[0]+M[4]*z[1]+M[5]])
 w0,h0,off=tex[ix];x,y=UV*np.array([w0,h0])-.5;xi,yi=math.floor(x),math.floor(y);fx=x-xi;fy=y-yi;C=np.zeros(4)
 for i in (0,1):
  for j in (0,1):
   xx=(xi+i)%w0;yy=(yi+j)%h0;q=TEX[off+4*(yy*w0+xx):off+4*(yy*w0+xx)+4].astype(float)/255
   if srgb:q[:3]=np.where(q[:3]<=.04045,q[:3]/12.92,((q[:3]+.055)/1.055)**2.4)
   C+=q*(fx if i else 1-fx)*(fy if j else 1-fy)
 return C,UV.tolist()
def orient(j,Fid,mi,weights):
 ng=weights@F[Fid]['norm'][:,:3].astype(float)/127;ng/=np.linalg.norm(ng);s,_=sample(mi,2,Fid,weights);tn=s[:3]*2-1;tn[:2]*=mm[mi][15];tn/=np.linalg.norm(tn)
 bind=maps[mi][2];UV=F[Fid]['uv'][bind[1]].astype(float);a=UV[1]-UV[0];b=UV[2]-UV[0];M=np.array(bind[4:]).reshape(2,3)[:,:2];a=M@a;b=M@b;det=a[0]*b[1]-a[1]*b[0];n=ng
 if abs(det)>1e-10:
  T=(E0[j]*b[1]-E1[j]*a[1])/det;Bg=(E1[j]*a[0]-E0[j]*b[0])/det;T-=ng*(T@ng);T/=max(1e-20,np.linalg.norm(T));B=np.cross(ng,T);B*=1 if B@Bg>0 else -1;n=np.array([T,B,ng]).T@tn;n/=np.linalg.norm(n)
 return ng,n
def blend_at(P,ng,N):
 PP=P+ng*.08;S=np.clip(PP,lo,hi);idx=cell_id(S[None,:])[0];ix=cand[idx];ix=ix[ix>=0];cc=p[ix];dist=np.linalg.norm(S-cc,axis=1);r5=np.partition(dist,4)[4];radius=r5+margin;span=max(.999*margin,radius-dist.min());shape=smooth((radius-dist)/span);a=shape>0;ix=ix[a];cc=cc[a];shape=shape[a];q=PP-cc;r2=np.maximum(.03,(q*q).sum(1));r=np.sqrt(r2);dr=q/r[:,None];u,v=latlong(dr);lim=bilinear(A,ix,u,v);ep=np.clip(.14+.075*r,.2,.68);op=1-smooth((r-lim-ep)/.6);hemi=np.clip(.5-.5*(dr@ng),.1,1);weight=hemi*shape/(.7+r2);vis=weight@op;weight*=1+(.02+.98*op-1)*smooth((vis-.001)/.024);weight/=weight.sum();u,v=latlong(N);E=weight@bilinear(SH,ix,np.full(len(ix),u),np.full(len(ix),v));return E,ix,weight
rows=[]
for y in range(700,844,3):
 for x in range(0,202,3):
  dr=ray(x,y);hits=hit(dr)
  if not hits:continue
  j,t,u,v=hits[0];fi=int(ids0[j]);mi=int(mids[j])
  if mi not in (240,242):continue
  weights=np.array([1-u-v,u,v]);P=eye+dr*t;ng,ns=orient(j,fi,mi,weights);C,UV=sample(mi,0,fi,weights,True);C=C[:3]*np.asarray(mm[mi][6:9]);MR,_=sample(mi,1,fi,weights);E,ix,ww=blend_at(P,ng,ns);Egeom,_,_=blend_at(P,ng,ng);under=None
  if mi==242:
   for j2,t2,u2,v2 in hits[1:]:
    if int(mids[j2])==240:under={'face':int(ids0[j2]),'verticalHeightDifferenceM':float(P[1]-(eye+dr*t2)[1]),'rayDepthDifferenceM':t2-t};break
  rows.append(dict(pixel=[x,y],photoRGB=im[y,x].tolist(),photoLuma=float(im[y,x]@L),material=info['materialNames'][mi],mindex=mi,face=fi,p=P.tolist(),sourceUV=UV,albedoRGB=C.tolist(),albedoLuma=float(C@L),roughness=float(MR[1]*mm[mi][13]),mappedNormal=ns.tolist(),actualSHLuma=float(E@L),geomNormalSHLuma=float(Egeom@L),predictedDiffuseLuma=float((C*E*.96)@L),activeProbeIds=ix.tolist(),underlyingAsphalt=under))
# Actual screen projection of the authored patch corners.
def project(P):
 q=np.asarray(P)-eye;t=q@fw;return [(1+(q@rt)/(t*tf*w/h))*w*.5,(1-(q@up)/(t*tf))*h*.5]
corners=[[22.7,.0385,23.16],[22.7,.0385,23.76],[25.17,.0385,23.76],[25.17,.0385,23.16]]
pp=[project(q)for q in corners]
# Adjacent actual source samples across boundary, 2 pixel steps, compare
# phase-independent continuous E and actual measured albedo. Match in both directions.
by={tuple(r['pixel']):r for r in rows};pairs=[]
for q in rows:
 if q['mindex']!=242:continue
 x,y=q['pixel']
 for dx,dy in [(-3,0),(3,0),(0,-3),(0,3)]:
  b=by.get((x+dx,y+dy))
  if b is not None and b['mindex']==240:
   pairs.append({'patchPx':q['pixel'],'asphaltPx':b['pixel'],'separationM':float(np.linalg.norm(np.array(q['p'])-b['p'])),'patchPhotoLuma':q['photoLuma'],'asphaltPhotoLuma':b['photoLuma'],'actualAlbedoRatio':q['albedoLuma']/b['albedoLuma'],'actualMappedSHRatio':q['actualSHLuma']/b['actualSHLuma'],'actualGeomNormalSHRatio':q['geomNormalSHLuma']/b['geomNormalSHLuma'],'predictedDiffuseRatio':q['predictedDiffuseLuma']/b['predictedDiffuseLuma'],'sourceFaces':[q['face'],b['face']]})
def hist(q):return [float(x)for x in np.quantile(q,[0,.1,.5,.9,1])]
summary={'patchInsideCount':sum(q['mindex']==242 for q in rows),'surroundingAsphaltCount':sum(q['mindex']==240 for q in rows),'actualAdjacentPairs':len(pairs),'patchVsAsphaltPhotoRatio':hist([x['patchPhotoLuma']/x['asphaltPhotoLuma']for x in pairs]),'patchVsAsphaltSourceAlbedoRatio':hist([x['actualAlbedoRatio']for x in pairs]),'patchVsAsphaltGeomNormalSHRatio':hist([x['actualGeomNormalSHRatio']for x in pairs]),'patchVsAsphaltMappedNormalSHRatio':hist([x['actualMappedSHRatio']for x in pairs]),'patchVsAsphaltPredictedDiffuseRatio':hist([x['predictedDiffuseRatio']for x in pairs]),'sourcePatchVerticalOffsetAboveAsphaltM':hist([x['underlyingAsphalt']['verticalHeightDifferenceM']for x in rows if x['mindex']==242 and x['underlyingAsphalt']])}
# Within each exact material, compare source roughness, albedo, photo and E
# at adjacent pairs. Speckle is not a hidden overlapping material if all rays
# recover the same unique physically raised repair surface.
for mi,name in [(242,'patch'),(240,'asphalt')]:
 q=[x for x in rows if x['mindex']==mi]
 summary[name+'PhotoLumaRange']=hist([x['photoLuma']for x in q]);summary[name+'AlbedoLumaRange']=hist([x['albedoLuma']for x in q]);summary[name+'MappedSHLumaRange']=hist([x['actualSHLuma']for x in q]);summary[name+'RoughnessRange']=hist([x['roughness']for x in q])
 by0={tuple(x['pixel']):x for x in q};dp=[];da=[];de=[]
 for x in q:
  for shift in [(3,0),(0,3)]:
   b=by0.get((x['pixel'][0]+shift[0],x['pixel'][1]+shift[1]))
   if b and x['face']==b['face']:
    dp.append(abs(x['photoLuma']-b['photoLuma']));da.append(abs(x['albedoLuma']-b['albedoLuma'])/max(.001,max(x['albedoLuma'],b['albedoLuma'])));de.append(abs(x['actualSHLuma']-b['actualSHLuma'])/max(.001,max(x['actualSHLuma'],b['actualSHLuma'])))
 summary[name+'WithinFaceAdjacentPairs']=len(dp);summary[name+'WithinFacePhotoAbsJump']=hist(dp);summary[name+'WithinFaceSourceAlbedoRelJump']=hist(da);summary[name+'WithinFaceSHRelJump']=hist(de)
rec={'scope':'Exact new ordinary night photo camera and first local source road rays. Actual current continuous physical probes evaluated using source optical albedo/normal maps, no tone/exposure reconstruction or full final shader ablation. Geometry source material explicitly intended utility cut; underlying height separation checked.','inputDigest':info['inputDigest'],'photoSHA256':hashlib.sha256((qa/photo['file']).read_bytes()).hexdigest(),'actualCamera':photo['actualBefore'],'sourcePatchCornersXYZ':corners,'sourcePatchProjectedPixels':pp,'summary':summary,'pairs':pairs,'samples':rows}
(out/'patch-proof.json').write_text(json.dumps(rec,indent=2));print('projected',pp);print(json.dumps(summary,indent=2))
