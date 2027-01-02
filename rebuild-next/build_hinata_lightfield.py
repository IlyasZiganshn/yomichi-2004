#!/usr/bin/env python3
"""Exact candidate diffuse + GGX specular pilot cook. No old geometry/field reuse.

Two spatial domains prevent interpolation across the room wall. Probe selection
uses conservative captured opaque range. This is still probe approximation,
not actual receiver ray visibility, final dielectric compositing or acceptance.
GGX split sum: Karis SIGGRAPH 2013; Filament PBR IBL docs. Original implementation.
"""
import argparse,gzip,hashlib,json
from pathlib import Path
import numpy as np
from bake_aki_probes import projection
from build_aki_probe_grid import visible_ranges,pack_volume
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
ART=['6fa179b5ae1c9eddd82223603bf45f702a6d8e6cc9d2616543d813a42c2c1ac1','9fca3e975b840e0c25207783fa7b0254296bb38a58d441f86d005e720ee24207']
ROOM_LO=np.array([3.58,.145,-9.935])
ROOM_HI=np.array([7.87,2.84,-4.175])
def inside(P):return np.all((P>=ROOM_LO)&(P<=ROOM_HI))
def select(P,probes,ranges,allowed,near,far):
 dist,clear=visible_ranges(P-probes,ranges);valid=np.flatnonzero(clear&allowed&(dist<=far))
 if not len(valid):return np.array([],int),np.array([],float),0.
 order=valid[np.argsort(dist[valid],kind='stable')[:4]];w=1./np.maximum(dist[order],.15)**2;w=w/w.sum()
 confidence=float(np.clip((far-dist[order[0]])/(far-near),0.,1.))
 return order,w,confidence
def grid(probes,ranges,sh,origin,dim,step,indoor):
 nx,ny,nz=dim;v=np.zeros((nz,ny,nx,28),np.float32);idx=np.zeros((nz,ny,nx,4),np.uint8)
 allowed=np.array([inside(P)==indoor for P in probes])
 assert allowed.sum()>0 and probes.shape[0]<255
 for z in range(nz):
  for y in range(ny):
   for x in range(nx):
    P=np.array(origin)+step*np.array([x,y,z])
    # Separate interpolation domain, no mixing indoor/outdoor probe IDs.
    if indoor:P=np.clip(P,ROOM_LO+.025,ROOM_HI-.025)
    else:
     # Exterior field should contain exterior extrapolation even on voxel
     # centers in the room; shader chooses separate domain at exact receiver.
     pass
    q,w,c=select(P,probes,ranges,allowed,2.5 if indoor else 7.,5. if indoor else 14.)
    if not len(q):continue
    v[z,y,x,:27]=np.sum(sh[q]*w[:,None],axis=0)*c;v[z,y,x,27]=c;idx[z,y,x,:len(q)]=q+1
 return v,idx
def radical_inverse(i):
 v=np.uint32(i);v=(v<<16)|(v>>16);v=((v&0x55555555)<<1)|((v&0xaaaaaaaa)>>1);v=((v&0x33333333)<<2)|((v&0xcccccccc)>>2);v=((v&0x0f0f0f0f)<<4)|((v&0xf0f0f0f0)>>4);v=((v&0x00ff00ff)<<8)|((v&0xff00ff00)>>8);return v.astype(np.float64)/4294967296.
def hammersley(n):
 i=np.arange(n,dtype=np.uint32);return (i.astype(np.float64)+.5)/n,radical_inverse(i)
def half_vectors(r,n):
 u,v=hammersley(n);a=max(.045,r)**2;a2=a*a;phi=2*np.pi*u
 ct=np.sqrt((1-v)/(1+(a2-1)*v));st=np.sqrt(np.maximum(0,1-ct*ct))
 return np.stack([st*np.cos(phi),st*np.sin(phi),ct],-1)
def directions(w,h):
 Y,X=np.indices((h,w));lat=((Y+.5)/h-.5)*np.pi;phi=((X+.5)/w-.5)*2*np.pi
 return np.stack([np.cos(lat)*np.cos(phi),np.sin(lat),np.cos(lat)*np.sin(phi)],-1).reshape(-1,3)
def radiance_sample(A,D):
 # D: (...,3); input N,H,W,C. Bilinear lat-long, longitude wrap.
 n,h,w,c=A.shape;x=(np.arctan2(D[...,2],D[...,0])/(2*np.pi)+.5)*w-.5;y=np.clip((np.arcsin(np.clip(D[...,1],-1,1))/np.pi+.5)*h-.5,0,h-1)
 xi=np.floor(x).astype(int);yi=np.floor(y).astype(int);fx=(x-xi)[None,...,None];fy=(y-yi)[None,...,None]
 a=A[:,yi,xi%w]*(1-fx)+A[:,yi,(xi+1)%w]*fx
 b=A[:,np.minimum(yi+1,h-1),xi%w]*(1-fx)+A[:,np.minimum(yi+1,h-1),(xi+1)%w]*fx
 return a*(1-fy)+b*fy
def prefilter(A,w,h,r,samples=256):
 # Standard split-sum first term with N=V=R, normalized NoL weighting.
 # Exact same directional captured radiance, no sun disk or synthetic ambient.
 dirs=directions(w,h);half=half_vectors(r,samples);z=half[:,2];nl=np.maximum(0,2*z*z-1);keep=nl>0
 half=half[keep];nl=nl[keep];Llocal=2*half*half[:,2,None];Llocal[:,2]-=1
 out=np.empty((len(A),h*w,3),np.float32)
 for i in range(0,len(dirs),32):
  N=dirs[i:i+32];up=np.tile([0,1,0],(len(N),1));up[np.abs(N[:,1])>.99]=[1,0,0]
  T=np.cross(up,N);T/=np.linalg.norm(T,axis=1,keepdims=True);B=np.cross(N,T)
  L=T[:,None,:]*Llocal[None,:,0,None]+B[:,None,:]*Llocal[None,:,1,None]+N[:,None,:]*Llocal[None,:,2,None]
  S=radiance_sample(A[:,:,:,:3],L);out[:,i:i+len(N)]=np.einsum('ndsc,s->ndc',S,nl)/nl.sum()
 return out.reshape(len(A),h,w,3)
def brdf_lut(size=96,samples=512):
 out=np.empty((size,size,2),np.float32)
 nv=(np.arange(size)+.5)/size;V=np.stack([np.sqrt(1-nv**2),np.zeros_like(nv),nv],-1)
 for j in range(size):
  r=(j+.5)/size;a=max(.045,r)**2;a2=a*a;half=half_vectors(r,samples)
  vh=np.maximum(0,V@half.T);nl=2*vh*half[None,:,2]-nv[:,None];nh=half[None,:,2]
  # Smith correlated visibility used by actual direct shader. G_Vis=4 NV NL Vcorr * VH/(NH NV).
  nv2=nv[:,None];lp=np.maximum(0,nl);vis=.5/np.maximum(1e-10,lp*np.sqrt(nv2*nv2*(1-a2)+a2)+nv2*np.sqrt(lp*lp*(1-a2)+a2))
  Gvis=np.where(nl>0,4*lp*vis*vh/np.maximum(1e-10,nh),0);fc=(1-vh)**5
  out[j,:,0]=np.mean((1-fc)*Gvis,axis=1);out[j,:,1]=np.mean(fc*Gvis,axis=1)
 assert np.isfinite(out).all() and out.min()>=0 and out.max()<1.03
 return np.clip(out,0,1)
def payload(out,name,b,**extra):
 z=gzip.compress(b,6,mtime=0);(out/name).write_bytes(z);return dict(path=name,packedSHA256=H(z),rawSHA256=H(b),packedBytes=len(z),rawBytes=len(b),**extra)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 c=a.capture;out=a.out;out.mkdir(parents=True,exist_ok=True)
 jb=(c/'hinata-probes.json').read_bytes();j=json.loads(jb);r=j['report'];cap=json.loads((c/'capture-input.json').read_bytes());lock=json.loads((c/'optical-lock.json').read_bytes())
 assert r['sourceManifestSHA256']==SOURCE and r['sourceArtSHA256']==ART and r['sourceTriangles']==6066021 and r['interiorProbeCount']==27 and r['bounces']==4 and r['spp']==128 and not r['runtimeApproval']
 assert r['canonicalGeometry']==cap['canonicalGeometry']==lock['canonicalGeometry'] and r['inputDigest']==cap['inputDigest']
 assert [lock['components']['staticGLBs'][m] for m in ('hinata-art-candidate','hinata-room-candidate')]==ART
 z=(c/'hinata-radiance.bin.gz').read_bytes();raw=gzip.decompress(z);assert H(z)==r['radianceSHA256'] and H(raw)==r['radianceRawSHA256']
 A=np.frombuffer(raw,'<f2').reshape(80,32,64,4).astype(np.float32);assert np.isfinite(A).all() and A.min()>=0
 probes=np.array(r['positions'],float);sh=np.array(j['irradianceSH9']);assert sh.shape==(80,27) and sum(inside(P)for P in probes[:53])==3 and all(inside(P)for P in probes[53:])
 s2,_,_=projection(A.astype(float));error=float(np.abs(s2.reshape(80,27)-sh).max());assert error<.02
 domains={}
 for name,origin,dim,step,indoor in [('outdoor',[-18,.1,-46],[37,9,73],1.,False),('indoor',[3.605,.17,-9.91],[18,12,24],.25,True)]:
  v,idx=grid(probes,A[:,:,:,3],sh,origin,dim,step,indoor)
  domains[name]=dict(origin=origin,dim=dim,stepM=step,irradiance=payload(out,name+'-irr.bin.gz',pack_volume(v)),selection=payload(out,name+'-select.bin.gz',idx.tobytes()),totalVoxels=int(v[...,27].size),nonzeroConfidence=int(np.count_nonzero(v[...,27])),fullConfidence=int(np.count_nonzero(v[...,27]==1)))
  print(name,domains[name],flush=True)
 levels=[]
 for mip in range(6):
  w,h=max(1,64>>mip),max(1,32>>mip)
  if mip==0:m=A.astype('<f2')
  else:
   rgb=prefilter(A,w,h,mip/5);m=np.concatenate([rgb,np.zeros((*rgb.shape[:3],1),np.float32)],-1).astype('<f2')
  levels.append(payload(out,f'specular-{mip}.bin.gz',m.tobytes(),width=w,height=h,layers=80,roughness=mip/5))
 lut=brdf_lut();brdf=payload(out,'ggx-brdf.bin.gz',lut.astype('<f2').tobytes(),width=lut.shape[1],height=lut.shape[0])
 pos=np.c_[probes,np.ones(len(probes))].astype('<f4');positions=payload(out,'probe-positions.bin.gz',pos.tobytes(),count=len(probes))
 report=dict(schema='yomichi/hinata-candidate-lightfield/1',sourceManifestSHA256=SOURCE,sourceArtSHA256=ART,inputDigest=r['inputDigest'],canonicalGeometry=r['canonicalGeometry'],sourceProbeJSONSHA256=H(jb),sourceRadianceSHA256=r['radianceSHA256'],probeCount=80,sourceProbeCount=53,roomProbeCount=30,outdoorProbeCount=50,domains=domains,specularMips=levels,brdf=brdf,positions=positions,roomBounds=[ROOM_LO.tolist(),ROOM_HI.tolist()],maxSHQuantizationError=error,replicateRelativeL2P90=r['replicateRelativeL2P90'],runtimeApproval=False,scope='Separate range-gated indoor/outdoor probe domains. Diffuse E cosine SH9 and split-sum GGX directional field; direct solar separate, no exact receiver or specular-parallax acceptance.')
 (out/'candidate-lightfield.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
