"""CPU source-geometry shadow-map comparison emulation (texel center + PCF compare, same shadow projections), not GPU rasterization guarantee."""
from pathlib import Path
import os,json,math,numpy as np,hashlib
P=Path(__file__).resolve().parents[1];R=P.parent;os.chdir(R);src=(R/'transport-v6/r7-room-audit/audit.py').read_text();exec(src[:src.index('rowsout=[];views=')],globals());# actual mixed source + alpha/material sampler
Q=P/'QA';J=json.loads((R/'transport-v6/r7-room-audit/independent-physical-report.json').read_text());shader=json.loads((Q/'shader-components.json').read_text());S=np.asarray(info['lightingProfile']['solarDirection']);S=S/np.linalg.norm(S);basisX=np.cross([0,1,0],S);basisX/=np.linalg.norm(basisX);basisY=np.cross(S,basisX);eye=np.array([4.5003784,1.602911,6.4770919]);l0=eye-np.array([11,5,11]);h0=eye+np.array([11,12,11]);ids=[];geom=[];overallMin=np.array([np.inf]*3);overallMax=-overallMin
for a in range(0,n,65536):
 t=np.asarray(G[a:min(n,a+65536),:9]).reshape(-1,3,3);flags=np.all(t.max(1)>=l0,1)&np.all(t.min(1)<=h0,1);ids.extend((np.flatnonzero(flags)+a).tolist());geom.append(t[flags].copy());
 if a+len(t)>len(legacyIds):
  s=max(0,len(legacyIds)-a);overallMin=np.minimum(overallMin,t[s:].min((0,1)));overallMax=np.maximum(overallMax,t[s:].max((0,1)))
ids=np.array(ids,'i4');T0=np.concatenate(geom).astype(float);A0=T0[:,0];B0=T0[:,1]-A0;C0=T0[:,2]-A0;midx=F[ids]['mi'];native=ids<len(legacyIds);cross=np.cross(S,C0);det=(B0*cross).sum(1);minT=T0.min(1);maxT=T0.max(1);norms=np.cross(B0,C0);norms/=np.maximum(1e-20,np.linalg.norm(norms,axis=1))[:,None]
# Shape source transforms exactly; opaque ray trace excludes source blend and thin to upper bound static shadow leakage. Source MASK uses actual texture at ray barycentric.
def first(p,kind='all',skip=-1,maxdist=12.):
 q=p+S*maxdist;lo=np.minimum(p,q);hi=np.maximum(p,q);ok=(abs(det)>1e-10)&np.all(minT<=hi,axis=1)&np.all(maxT>=lo,axis=1)&(ids!=skip)&((ds[midx]!=0)|(det>0))
 if kind=='native':ok&=native
 if kind=='import':ok&=~native
 ii=np.flatnonzero(ok);d=det[ii];e=B0[ii];f=C0[ii];aa=A0[ii];h=cross[ii];w=p-aa;u=(w*h).sum(1)/d;c=np.cross(w,e);v=(c*S).sum(1)/d;t=(c*f).sum(1)/d;ks=np.flatnonzero((u>=-1e-8)&(v>=-1e-8)&(u+v<=1.00000001)&(t>1e-6)&(t<maxdist))
 for k in ks[np.argsort(t[ks])]:
  r=ii[k];mi=int(midx[r]);mode=int(alpha[mi]);fi=int(ids[r]);w=np.array([1-u[k]-v[k],u[k],v[k]]);
  if mode in (2,3,4):continue
  if mode==1:
   a,_=sample(mi,0,fi,w);al=meta[mi][9]*(w@F[fi]['col'][:,3]/255)*a[3];
   if al<meta[mi][16]:continue
  return {'mixedFace':fi,'sourceFace':int(legacyIds[fi])if fi<len(legacyIds)else None,'model':model(fi),'materialName':info['materialNames'][mi],'distanceM':float(t[k]),'hitXYZ':(p+S*t[k]).tolist()}
 return None
# Native fixed orthographic physical spans. Imported near projection fit is defined by exact PLAYABLE_SHADOW_RECEIVERS; XY origin/span are independent of overall caster bounds.
mid=np.array([0,3,-11],float);naOrigin=mid;naSize=np.array([108.,98.]);naNearFar=150.;naRes=2048
fit=np.array(list(__import__('itertools').product(*[[-31,78],[-1,14],[-84,46]])),dtype=float);x=fit@basisX;y=fit@basisY;iMid=np.array([(x.max()+x.min())*.5,(y.max()+y.min())*.5]);iSize=np.array([x.max()-x.min()+3,y.max()-y.min()+3]);c=(overallMin+overallMax)*.5;diam=np.linalg.norm(overallMax-overallMin);lpos=c+S*(diam+15);allCorners=np.array(list(__import__('itertools').product(*zip(overallMin,overallMax))),float);zFit=(fit-lpos)@S;zBound=(allCorners-lpos)@S;near=max(.05,-max(max(zFit),max(zBound))-12);far=-min(min(zFit),min(zBound))+22;iSpan=far-near;iRes=2048

def project(q,kind):
 if kind=='native':return np.array([(q-naOrigin)@basisX,(q-naOrigin)@basisY])/naSize+.5
 return(np.array([q@basisX,q@basisY])-iMid)/iSize+.5

def pcf(P,N,Ng,kind):
 if kind=='native':q=P+N*.016;uv=project(q,kind);span=naSize;res=naRes;bias=(.00016+.00032*(1-np.clip(N@S,0,1)))*naNearFar;ofs=list(__import__('itertools').product([-1,0,1],repeat=2))
 else:q=P+N*.006;uv=project(q,kind);span=iSize;res=iRes;bias=.000025*iSpan;ofs=[(-.8,-.32),(.32,-.8),(.8,.32),(-.32,.8)]
 tex=span/res;ret=[];sumvis=0
 for du,dv in ofs:
  # Same compare reference for bilinear comparator's four physical texel centers. Imported slope compensation follows actual planar geometric receiver.
  offset=np.array([du,dv]);u=uv+offset/res;P0=q+basisX*tex[0]*du+basisY*tex[1]*dv
  if kind=='import':P0=P0-S*((P0-q)@Ng)/max(Ng@S,1e-8)
  P0=P0+S*bias;xy=u*res-.5;ij=np.floor(xy).astype(int);fraction=xy-ij;value=0
  for a in (0,1):
   for b in (0,1):
    hitUV=(ij+[a,b]+.5)/res;delta=(hitUV-u)*span;Q=P0+basisX*delta[0]+basisY*delta[1];hit=first(Q,kind);w=(fraction[0]if a else 1-fraction[0])*(fraction[1]if b else 1-fraction[1]);lit=0 if hit else 1;value+=w*lit;ret.append(dict(sampleLightXYOffsetTexels=[du,dv],physicalRayOrigin=Q.tolist(),weight=float(w/len(ofs)),unoccluded=bool(lit),blocker=hit))
  sumvis+=value/len(ofs)
 return sumvis,ret,bias
rows=[]
for point in J['points']:
 if 'Hoshino'not in point['view']:continue
 V0=np.array(point['p']);ng=np.array(point['ng']);N=np.array(next(x['normal']for x in shader['rows']if x['pixel']==point['pixel']));actual=first(V0+ng*.00055,'all',point['mixedFace']);nv,nr,nb=pcf(V0,N,ng,'native');iv,ir,ib=pcf(V0,N,ng,'import');rows.append(dict(pixel=point['pixel'],p=V0.tolist(),actualPhysicalCenterOpaqueBlocker=actual,nativePCFUpperBound=nv,importedNearPCFUpperBound=iv,productApproxStaticSolar=nv*iv,nativeMetricReceiverDepthBiasM=nb,importedMetricReceiverDepthBiasApproxM=ib,nativeSampleProof=nr,importedSampleProof=ir));print(point['pixel'],'actual',actual and (actual['model'],actual['distanceM']),'native',round(nv,3),'import',round(iv,3),'product',round(nv*iv,3),flush=True)
out={'scope':'Analytical source-geometry emulation of native 2048 PCF and imported 2048 near slope-corrected PCF: actual world texel center ray queries and LEQUAL-like compare at actual bias. Ignores imported caster polygonOffset, extra soft solar taps and thin transmission, distant >12m blockers, angle-varying normal map derivatives, exact triangle rasterization; upper-bound-style diagnostic only, not actual GPU visibility output. Near XY projection uses exact fit PLAYABLE_SHADOW_RECEIVERS; depth range approximated from actual imported transformed source triangles.','nativeTexelPitchM':(naSize/naRes).tolist(),'importNearTexelPitchM':(iSize/iRes).tolist(),'importNearDepthRangeMApprox':iSpan,'actualMixedSourceInputDigest':info['inputDigest'],'samples':rows};(Q/'shadow-emulation.json').write_text(json.dumps(out,indent=2))
