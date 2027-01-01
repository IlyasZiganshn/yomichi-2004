#!/usr/bin/env python3
"""Night display-only spherical star cube. Exact authored source profile/time/HYG catalogue,
actual photopic flux and extinction reused from source sky physics; do NOT modify native
96x48 transport nor original equal-area display bytes. Isotropic angular reconstruction PSF
with per-texel exact solid-angle normalization, six cube faces and weighted mip pyramid.
Khronos ES cube face orientation table (sc/tc/major axis, +X -X +Y -Y +Z -Z).
"""
import argparse,datetime as dt,gzip,hashlib,importlib.util,json,math,pathlib,sys
import numpy as np
P=pathlib.Path;SHA=lambda p:hashlib.file_digest(P(p).open('rb'),'sha256').hexdigest();LUMA=np.array([.2126,.7152,.0722]);FACES=['+X','-X','+Y','-Y','+Z','-Z']
# d = normal + s*basisS + t*basisT; t increases with GL texture row number.
N=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float);U=np.array([[0,0,-1],[0,0,1],[1,0,0],[1,0,0],[1,0,0],[-1,0,0]],float);V=np.array([[0,-1,0],[0,-1,0],[0,0,1],[0,0,-1],[0,-1,0],[0,-1,0]],float)
def norm(d):return d/np.linalg.norm(d,axis=-1,keepdims=True)
def area(S):
 e=np.linspace(-1,1,S+1);y,x=np.meshgrid(e,e,indexing='ij');f=np.arctan2(x*y,np.sqrt(1+x*x+y*y));omega=f[1:,1:]-f[1:,:-1]-f[:-1,1:]+f[:-1,:-1];assert omega.min()>0 and abs(omega.sum()*6-4*np.pi)<1e-12;return omega

def directions(face,s,t):return norm(N[face]+s[...,None]*U[face]+t[...,None]*V[face])
def setup(D):
 spec=importlib.util.spec_from_file_location('source_sky_profiles',D/'sky_profiles.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M);return M

def create(a):
 out=a.out;assert not out.exists();out.mkdir();src=a.lighting;M=setup(src);runtime=a.runtime;cap=a.capture;profile=json.loads((runtime/'lighting-profile.json').read_text());cfg=json.loads((cap/'capture-report.json').read_text());assert profile['kind']=='night' and profile['solarEoverPi']==[0,0,0] and profile['starInfo']['visibleStars']==4262 and SHA(runtime/'sky-angular.bin.gz')==profile['skyAngularSHA256'] and SHA(runtime/'sky-display.bin.gz')==profile['skyDisplaySHA256'] and cfg['lightingProfile']['sourceSHA256']==SHA(runtime/'lighting-profile.json') and cfg['geometryDigest']==json.loads((runtime/'imports/irradiance.json').read_text())['inputDigest'];cat=src/'hyg-v41-mag65.json.gz';assert SHA(cat)==profile['starInfo']['catalogueSHA256'];j=json.loads(gzip.decompress(cat.read_bytes()));assert j['source']==M.CAT_URL and j['license']==M.CAT_LICENSE;scale=profile['radianceScale'];t=dt.datetime.fromisoformat(profile['localTime']);assert profile['latitudeDegrees']==M.LAT and profile['longitudeDegreesEast']==M.LON;stars=np.array(j['stars']);ds=M.horizon(stars[:,2],M.lmst(t)-stars[:,1]);mask=ds[:,1]>.005;sky=norm(ds[mask]);mag=stars[mask,3];od,_=M.optical_depth(np.broadcast_to(np.array([0.,M.OBS,0.]),sky.shape),sky,n=64);flux=2.54e-6*np.power(10.,-.4*mag)[:,None]*M.atten(od)/M.DAY_UNIT_CD;expected=flux.sum(0);assert len(sky)==profile['starInfo']['visibleStars'] and np.allclose(expected,profile['starInfo']['integratedFluxSceneUnits'],rtol=1e-9);flux*=scale
 S=a.size;assert S in [512,768,1024];sig=math.radians(a.sigma);rad=4*sig;omega=area(S);centers=(np.arange(S)+.5)/S*2-1;gridT,gridS=np.meshgrid(centers,centers,indexing='ij');field=np.zeros((6,S,S,3),np.float64);background=np.empty_like(field)
 for face in range(6):
  dirs=directions(face,gridS,gridT);yy=np.maximum(0,dirs[:,:,1]);background[face]=((1+.24*(1-yy)**2)*.00025/M.DAY_UNIT_CD*scale)[:,:,None]
 # Cube-to-sphere gnomonic stretch bounded for all face-edge/corner texels.
 # Enumerate candidates on every bordering face, evaluate the actual angular
 # distance and normalize by the exact solid angle of each texel.
 rp=int(math.ceil(3*S*math.tan(rad)/2))+3;margin=3.1*math.tan(rad);stats=[]
 for d,f in zip(sky,flux):
  boxes=[];weights=[];points=[];areas=[]
  for face in range(6):
   major=d@N[face]
   if major<=0:continue
   u=d@U[face]/major;v=d@V[face]/major
   if abs(u)>1+margin or abs(v)>1+margin:continue
   ix=int(math.floor((u+1)*S/2));iy=int(math.floor((v+1)*S/2));x0=max(0,ix-rp);x1=min(S,ix+rp+1);y0=max(0,iy-rp);y1=min(S,iy+rp+1)
   if x0>=x1 or y0>=y1:continue
   tt,ss=np.meshgrid(centers[y0:y1],centers[x0:x1],indexing='ij');dirs=directions(face,ss,tt);theta=np.arccos(np.clip(dirs@d,-1,1));sel=(theta<=rad)&(dirs[:,:,1]>=0)
   if not sel.any():continue
   g=np.exp(-.5*(theta[sel]/sig)**2);iy0,ix0=np.where(sel);boxes.append((face,iy0+y0,ix0+x0));weights.append(g);areas.append(omega[iy0+y0,ix0+x0]);points.append(dirs[sel])
  assert boxes,'no cube texel for actual star';w=np.concatenate(weights);ar=np.concatenate(areas);normF=float(w@ar);assert normF>0;energy=w*ar/normF;dirs=np.concatenate(points);dot0=np.clip(dirs@d,-1,1);ang=np.arccos(dot0);assert abs(energy.sum()-1)<1e-12 and ang.max()<=rad+1e-9;cent=norm((dirs*energy[:,None]).sum(0));ce=math.degrees(math.acos(float(np.clip(cent@d,-1,1))));
  # Per-star angular footprint (not latlong UV extents). Exact sky-pole and cube
  # edge crossings are equivalent, no source intensity replicated along longitude.
  stats.append([float(d[1]),ce,math.degrees(float(ang.max())),len(boxes)])
  for (face,yy,xx),g in zip(boxes,weights):field[face,yy,xx]+=g[:,None]*f/normF
 exact=(field*omega[None,:,:,None]).sum((0,1,2));assert np.allclose(exact,flux.sum(0),rtol=1e-10)
 # Build true solid-angle average mip pyramid, separate from transport. For a
 # final 3->1 aggregate all 9 texels exactly; no face-space box flux distortion.
 srcRGB=field+background;expectedTotal=(srcRGB*omega[None,:,:,None]).sum((0,1,2));levels=[];chunks=[];mip=[];cur=srcRGB;curS=S;bg=background
 while True:
  O=area(curS);raw=np.empty((6,curS,curS,4),dtype='<f2');raw[:,:,:,:3]=cur.astype('<f2');raw[:,:,:,3]=1;assert np.isfinite(raw).all() and np.all(raw>=0);fluxTotal=(raw[:,:,:,:3].astype(np.float64)*O[None,:,:,None]).sum((0,1,2));mip.append({'size':curS,'integratedTotalRGB':fluxTotal.tolist(),'relativeTotalErrorMax':float(np.max(abs(fluxTotal/expectedTotal-1)))})
  if curS==S:
   qb=bg.astype('<f2').astype(float);diff=np.maximum(0,raw[:,:,:,:3].astype(float)-qb);quant=(diff*O[None,:,:,None]).sum((0,1,2));mip[-1]['quantizedPointFluxRGB']=quant.tolist();mip[-1]['relativePointFluxErrorMax']=float(np.max(abs(quant/flux.sum(0)-1)))
  levels.append(curS);chunks.append(raw.tobytes());
  if curS==1:break
  fac=3 if curS==3 else 2;assert curS%fac==0;S2=curS//fac;weighted=cur*O[None,:,:,None];combined=weighted.reshape(6,S2,fac,S2,fac,3).sum((2,4));O2=area(S2);assert np.max(abs(O.reshape(S2,fac,S2,fac).sum((1,3))-O2))<1e-12;cur=combined/O2[None,:,:,None];assert np.allclose((cur*O2[None,:,:,None]).sum((0,1,2)),expectedTotal,rtol=1e-10);curS=S2
 raw=b''.join(chunks);wire=out/'night-sky-cube.bin.gz';wire.write_bytes(gzip.compress(raw,compresslevel=6,mtime=0));st=np.array(stats);polar=st[st[:,0]>=.99];assert len(polar)>0 and st[:,2].max()<=math.degrees(rad)+1e-6 and st[:,1].max()<.15
 meta={'version':1,'kind':'night','encoding':'rgba16f-linear-cube-level-major','faceOrder':FACES,'size':S,'levels':levels,'bin':wire.name,'rawBytes':len(raw),'sha256':SHA(wire),'rawSHA256':hashlib.sha256(raw).hexdigest(),'profileSHA256':SHA(runtime/'lighting-profile.json'),'sourceNativeSkyAngularSHA256':profile['skyAngularSHA256'],'sourceOriginalDisplaySHA256':profile['skyDisplaySHA256'],'inputDigest':cfg['geometryDigest'],'canonicalGeometry':cfg['canonicalGeometry'],'catalogueSHA256':SHA(cat),'catalogueSource':M.CAT_URL,'catalogueLicense':M.CAT_LICENSE,'localTime':profile['localTime'],'latitudeDegrees':M.LAT,'longitudeDegreesEast':M.LON,'visibleStars':len(sky),'radianceScale':scale,'psfSigmaDegrees':a.sigma,'psfSupportDegrees':math.degrees(rad),'displayOnly':True,'nativeTransportUnchanged':True};(out/'night-sky-cube.json').write_text(json.dumps(meta,indent=2)+'\n');receipt={'status':'PASS','cubeMetadataSHA256':SHA(out/'night-sky-cube.json'),'cubeSHA256':SHA(wire),'rawSHA256':meta['rawSHA256'],'profileSHA256':meta['profileSHA256'],'inputDigest':cfg['geometryDigest'],'sourceFluxRGBUnscaled':expected.tolist(),'renderedFluxRGBScaledPreQuantization':exact.tolist(),'expectedFluxRGBScaled':flux.sum(0).tolist(),'maxRelativeFloatFluxError':float(np.max(abs(exact/flux.sum(0)-1))),'allCubeTexelSolidAngleSumSr':float(omega.sum()*6),'maxAngularCentroidErrorDegrees':float(st[:,1].max()),'maxSupportDegrees':float(st[:,2].max()),'polarStarsAboveSinAltitude099':len(polar),'polarMaxCentroidErrorDegrees':float(polar[:,1].max()),'polarMaxSupportDegrees':float(polar[:,2].max()),'actualCrossFaceStars':int(np.sum(st[:,3]>1)),'mips':mip,'originalNativeAndDisplaySourceBytesUnchanged':True,'method':'actual HYG time/location and atmospheric extinction, 4 sigma isotropic angular PSF normalized by each positive exact cubemap solid angle; weighted radiance mip averages, no arbitrary star or brightness creation','references':['https://registry.khronos.org/OpenGL/specs/es/3.1/es_spec_3.1.pdf','https://google.github.io/filament/main/filament.html',M.CAT_URL]};(out/'cube-proof.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items()if k!='mips'},indent=2));print('cube bytes',wire.stat().st_size,'base quantized point flux error',mip[0]['relativePointFluxErrorMax'],'max mip total flux error',max(x['relativeTotalErrorMax']for x in mip))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime',type=P);p.add_argument('capture',type=P);p.add_argument('lighting',type=P);p.add_argument('out',type=P);p.add_argument('--size',type=int,default=768);p.add_argument('--sigma',type=float,default=.085);create(p.parse_args())
