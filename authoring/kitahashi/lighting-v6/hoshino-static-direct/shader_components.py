"""CPU replicate actual native wall shader at exact R7 independent photo receivers. Estimate calibrated GGX local rough capture and required direct light; no browser or shader edits."""
from pathlib import Path
import json,gzip,struct,math,hashlib
import numpy as np
P=Path(__file__).resolve().parents[1];R=P.parent;D=R/'v6-r7-day-continuous-runtime';A=R/'v6-r7-prepared-day/authored';T=R/'transport-v6/r7-room-audit';qa=R/'qa-v6/r7-live-rerun';J=lambda p:json.loads(p.read_text());norm=lambda x:x/max(1e-20,np.linalg.norm(x));L=np.array([.2126,.7152,.0722]);lum=lambda x:float(x@L);q=J(T/'independent-physical-report.json');poses=J(qa/'report.json')['photos'];pose=next(p for p in poses if p['file']=='desktop-33-Hoshino-actual-public-counter.png')['actualBefore'];eye=np.array(pose['eye']);sun=np.array(J(D/'lighting-profile.json')['solarDirection']);sun=norm(sun);sunRGB=np.array(J(D/'lighting-profile.json')['solarEoverPi']);F0=np.array([.038]*3)
dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);g=np.frombuffer(gzip.decompress((D/'scene.bin.gz').read_bytes()),dt).reshape(-1,3);b=gzip.decompress((D/'rough-ibl.bin.gz').read_bytes());magic,W,H,K=struct.unpack_from('<4I',b);roughTable=np.frombuffer(b,'<f2',offset=16).reshape(K,H,W,4).astype(float);df=gzip.decompress((D/'dc-ggx.bin.gz').read_bytes());_,w,h=struct.unpack_from('<3I',df);dfg=np.frombuffer(df,'<f2',offset=12).reshape(h,w,2).astype(float)
def bilinear(A,u,v,wrap=True):
 h,w=A.shape[:2];x=u*w-.5;y=v*h-.5;a=math.floor(x);b=math.floor(y);dx=x-a;dy=y-b;z=np.zeros(A.shape[2]);
 for i in range(2):
  for j in range(2):z+=A[max(0,min(h-1,b+j)),(a+i)%w if wrap else max(0,min(w-1,a+i))]*(dx if i else 1-dx)*(dy if j else 1-dy)
 return z
def lay(loc,t,uv):
 k=int(t);f=t-k;return bilinear(roughTable[loc*5+k],*uv)[:3]*(1-f)+bilinear(roughTable[loc*5+min(k+1,4)],*uv)[:3]*f
def latlong(d):return ((math.atan2(d[2],d[0])/(2*np.pi)+.5)%1,math.asin(np.clip(d[1],-1,1))/np.pi+.5)
def smooth(a,b,x):x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
from PIL import Image
tex={};from pathlib import Path
for tile in set(int(g[x['oldTri']]['tile'][0])for x in q['points']if 'Hoshino'in x['view']):tex[tile]=np.array(Image.open(D/'maps'/f'{tile}-c.webp').convert('RGB'),dtype=float)/255
# Shader native byte color factors and source normal texture by exact receiver. Because native atlas/material texture mean is part of mixed transport meta, use QA albedoLuma and actual source sample to reconstruct per-channel albedo with source vertex colors.
# Read exact original source material metadata mean and tile; shader runtime calculates texture average from source maps in JS.
means=[]
for tile in range(len(J(D/'world.json')['materials'])):
 im=np.array(Image.open(D/'maps'/f'{tile}-c.webp').convert('RGB'),dtype=float)/255;means.append(im.mean((0,1)))
lin=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
rows=[]
for p in q['points']:
 if 'Hoshino'not in p['view']:continue
 t=g[p['oldTri']];X=t['p'].astype(float);UV=t['uv'].astype(float);Ng=np.array(p['ng']);G=Ng.copy();pts=np.array(p['p']);V=norm(eye-pts);u,v=p['bary'];weights=np.array([1-u-v,u,v]);coord=weights@UV;tile=int(t['tile'][0]);C0=bilinear(tex[tile],*coord);clr=weights@t['c'].astype(float)/255;C=lin(np.clip(C0 if 14<=tile<=19 else clr*(np.ones(3)if tile==0 else C0/np.maximum(.1,means[tile])),.008,1));# align to exact QA albedo meas because JS native mean uses a subsample; actual ratio and photo cause remain
 C*=p['albedoLuma']/max(.001,lum(C));m=np.array(p['normalTexel']);U=UV[1:]-UV[0];B=X[1:]-X[0];Derv=np.linalg.solve(U,B);# rows tangent dP/du,dP/dv; shader tangent sign equivalent positive UV tangent direction
 T0=norm(Derv[0]-Ng*(Ng@Derv[0]));B0=norm(np.cross(Ng,T0));# determinant of screen UV and orientation; actual v coordinate for shader orientation from world n and camera side
 detSign=np.sign(np.dot(np.cross(Derv[0],Derv[1]),Ng));# B=normalize(cross(N,T))*sign(det) ; screen dFdx/dFdy orientation positive when frontface n points toward eye; GPU screen y up -> det sign relation.
 B0*=detSign
 xy=(m[:2]*2-1)*.64;N=norm(T0*xy[0]+B0*xy[1]+Ng*np.sqrt(max(.02,1-xy@xy)));nl=max(N@sun,0);nv=max(N@V,.001);ro=np.clip(m[2],.32,.98);Rf=norm(2*(N@V)*N-V);uvr=latlong(Rf);tt=np.clip((ro-.32)/.165,0,4);z0,z1=5.9,9.25;rr=pts+G*.012;assert rr[0]>3.77 and rr[0]<9.39 and rr[2]>3.28 and rr[2]<11.37 and rr[1]<3.15;blend=smooth(0,1,(pts[2]-z0)/(z1-z0));Li=lay(14,tt,uvr)*(1-blend)+lay(15,tt,uvr)*blend;ab=bilinear(dfg,nv,ro,False);spec=Li*(F0*ab[0]+ab[1]);diff=C*np.array(p['fieldRGB'])*(1-F0);H0=norm(sun+V);nh=max(N@H0,0);vh=max(V@H0,0);a=ro*ro;a2=a*a;D0=a2/max(np.pi*(nh*nh*(a2-1)+1)**2,1e-7);Gg=2*nl/max(.001,nl+np.sqrt(a2+(1-a2)*nl*nl))*2*nv/max(.001,nv+np.sqrt(a2+(1-a2)*nv*nv));f=F0+(1-F0)*(1-vh)**5;direct= C*sunRGB*nl*(1-F0)+sunRGB*np.pi*nl*D0*Gg*f/max(.002,4*nl*nv)
 rows.append(dict(pixel=p['pixel'],p=p['p'],normal=N.tolist(),sourceGeometricNormal=Ng.tolist(),roughness=float(ro),albedoLuma=lum(C),ambientDiffuseLuma=lum(diff),roughGGXSpecularLuma=lum(spec),specularFractionIfDirectBlocked=lum(spec)/max(.001,lum(diff+spec)),unshadowedDirectLuma=lum(direct),expectedNoSolarLuma=lum(diff+spec),photoLuma=p['photoLuma'],solarActualA=p['actualSunDiskVisibilityA'],solarActualB=p['actualSunDiskVisibilityB'],roughProbeIndices=[14,15],zBlend=float(blend),roughDirectionUV=list(uvr)))
# Photographic display at actual photo exposure unknown uniform scalar. Fit exposure factor using dark witnesses away from bright left stripe; invert exact yPhotographic luminance curve for approximate direct contribution. Screen AA means only a diagnostic, not exact GPU per-pixel.
print('\n'.join(f"{p['pixel']} photo {p['photoLuma']:.1f} E_diff {p['ambientDiffuseLuma']:.4f} IBL_spec {p['roughGGXSpecularLuma']:.5f} direct_if_unshadowed {p['unshadowedDirectLuma']:.3f} blocked_L {p['expectedNoSolarLuma']:.4f}" for p in rows))
ref=[p for p in rows if p['pixel'][0]>=166];photo=np.array([p['photoLuma'] for p in ref])/255;pred=np.array([p['expectedNoSolarLuma']for p in ref]);# approximate sRGB of per-pixel luma; shader's post exposure scales sRGB after photographic mapping
sRGB=lambda x:np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055);curve=lambda x:np.where(x<=.48,x,.48+(x-.48)/(1+(x-.48)/.52));scale=float(np.median(photo/sRGB(curve(pred))));
for p in rows:
 q=np.clip(p['photoLuma']/255/scale,0,0.99999);lin0=float(lin(q));inverse=lin0 if lin0<=.48 else .48+(lin0-.48)/(1-(lin0-.48)/.52);p['approxInferredStaticSolarFractionFromPhotoLuma']=(inverse-p['expectedNoSolarLuma'])/max(1e-6,p['unshadowedDirectLuma']);
(P/'QA/shader-components.json').write_text(json.dumps({'scope':'CPU actual native source materials/room rough GGX textures, actual independent receiver points. Shader normal and albedo sampled approximately at source texels (not exact mip derivatives); per-pixel display exposure estimated uniform from blocked interior dark witnesses. Useful order-of-magnitude direct vs rough spec, not exact GPU screenshot reproduction.','maxSpecularFractionBlocked':max(p['specularFractionIfDirectBlocked']for p in rows),'specularLumaRange':[min(p['roughGGXSpecularLuma']for p in rows),max(p['roughGGXSpecularLuma']for p in rows)],'approxDisplayScaleFittedDarkWitnesses':scale,'rows':rows},indent=2));print('scale',scale)
