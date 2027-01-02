#!/usr/bin/env python3
"""Fresh actual expanded physical capture -> one exterior + twelve indoor
domains; 8-bit probe selection means <=254 probes. No old radiance reuse."""
import argparse,json,gzip
from pathlib import Path
import numpy as np
from bake_west_neighborhood import FACECOUNT,SOURCE,ADDED
from bake_neighborhood_candidate import IDS
from build_hinata_lightfield import H,select,prefilter,brdf_lut,payload
from build_aki_probe_grid import pack_volume
from bake_aki_probes import projection
from build_neighborhood_lightfield import probe_info
REG='b4ea05053d89f3b9bb7643166f135cae0b912749956ee1f4616698465d04014a'
def dims_for(bounds):
 d={'outdoor':([-82,-.15,-46],[101,35,73],1.)}
 for n,b in bounds.items():
  a,c=np.array(b,float);origin=a+.025;dim=np.ceil((c-.025-origin)/.25).astype(int)+1
  assert np.all(dim>=2)
  d[n]=(origin.tolist(),dim.tolist(),.25)
 return d
def grid(n,p,ranges,sh,labels,origin,dim,step,bounds):
 nx,ny,nz=dim;v=np.zeros((nz,ny,nx,28),np.float32);ids=np.zeros((nz,ny,nx,4),np.uint8)
 allowed=np.isin(labels,['outdoor','outdoor-west']) if n=='outdoor'else labels==n
 assert allowed.sum()>0
 inside=n!='outdoor'
 for k in range(nz):
  for j in range(ny):
   for i in range(nx):
    P=np.array(origin)+np.array([step,.25,step] if n=='outdoor' else [step]*3)*np.array([i,j,k])
    if inside:P=np.clip(P,np.array(bounds[n][0])+.025,np.array(bounds[n][1])-.025)
    q,w,c=select(P,p,ranges,allowed,2.5 if inside else 7.,5. if inside else 14.)
    if not len(q):continue
    v[k,j,i,:27]=np.sum(sh[q]*w[:,None],axis=0)*c;v[k,j,i,27]=c;ids[k,j,i,:len(q)]=q+1
 assert np.all(np.isfinite(v))and np.all((v[...,27]>=0)&(v[...,27]<=1))
 return v,ids
def compile_field(c,out):
 out.mkdir(parents=True,exist_ok=True);jb=(c/'west-neighborhood-probes.json').read_bytes();j=json.loads(jb);r=j['report'];cap=json.loads((c/'capture-input.json').read_bytes());lock=json.loads((c/'optical-lock.json').read_bytes())
 assert r['schema']=='yomichi/west-neighborhood-physical-pilot/1' and r['sourceManifestSHA256']==SOURCE and r['sourceTriangles']==FACECOUNT and r['spp']==128 and r['bounces']==4 and not r['runtimeApproval']
 assert r['canonicalGeometry']==cap['canonicalGeometry']==lock['canonicalGeometry']and r['inputDigest']==cap['inputDigest']and [lock['components']['staticGLBs'][m]for m in IDS+[q[0]for q in ADDED]]==r['sourceArtSHA256']and cap['glassRegistrySHA256']==REG
 z=(c/'west-neighborhood-radiance.bin.gz').read_bytes();raw=gzip.decompress(z);assert H(z)==r['radianceSHA256']and H(raw)==r['radianceRawSHA256']
 N=len(r['positions']);assert N==234;A=np.frombuffer(raw,'<f2').reshape(N,32,64,4).astype(np.float32);assert np.isfinite(A).all()and A.min()>=0
 p=np.array(r['positions'],float);labels=np.array(r['domains']);bounds=r['roomBounds'];dims=dims_for(bounds);rooms=list(bounds);assert len(rooms)==12
 counts={n:int((labels==n).sum())for n in set(labels)};assert counts['outdoor']==50 and counts['outdoor-west']==46 and counts['hinata']==30 and counts['w4']==counts['e5']==18 and all(counts[n]==8 for n in rooms[3:])
 for n,b in bounds.items():
  assert np.all(p[labels==n]>=np.array(b[0])-.00001) and np.all(p[labels==n]<=np.array(b[1])+.00001)
 sh=np.array(j['irradianceSH9']);assert sh.shape==(N,27);s2,_,_=projection(A.astype(float));err=float(np.abs(s2.reshape(N,27)-sh).max());assert err<.02
 grids={};meta={}
 for n,(o,d,s)in dims.items():
  v,q=grid(n,p,A[:,:,:,3],sh,labels,o,d,s,bounds);grids[n]=(v,q)
  meta[n]=dict(origin=o,dim=d,stepM=s,probeCount=counts['outdoor']+counts['outdoor-west']if n=='outdoor'else counts[n],totalVoxels=int(v[...,27].size),nonzeroConfidence=int(np.count_nonzero(v[...,27])),fullConfidence=int(np.count_nonzero(v[...,27]==1)))
  if n=='outdoor':meta[n]['stepXYZ']=[1.,.25,1.]
  print(n,meta[n],flush=True)
 v,q=grids['outdoor'];meta['outdoor'].update(irradiance=payload(out,'outdoor-irr.bin.gz',pack_volume(v)),selection=payload(out,'outdoor-select.bin.gz',q.tobytes()))
 nx=max(grids[n][0].shape[2]for n in rooms);ny=max(grids[n][0].shape[1]for n in rooms);nz=sum(grids[n][0].shape[0]for n in rooms)
 assert max(nx,ny,nz*7)<=2048,'Indoor atlas exceeds bound'
 ir=np.zeros((nz*7,ny,nx,4),'<f2');sel=np.zeros((nz,ny,nx,4),np.uint8);zi=0
 for n in rooms:
  v,q=grids[n];nz0,ny0,nx0,_=v.shape
  ir[7*zi:7*(zi+nz0),:ny0,:nx0,:]=np.frombuffer(pack_volume(v),'<f2').reshape(7*nz0,ny0,nx0,4);sel[zi:zi+nz0,:ny0,:nx0,:]=q
  meta[n].update(irrZ=7*zi,selZ=zi);zi+=nz0
 indoor=dict(irrDim=[nx,ny,nz*7],selDim=[nx,ny,nz],irradiance=payload(out,'indoor-atlas-irr.bin.gz',ir.tobytes()),selection=payload(out,'indoor-atlas-select.bin.gz',sel.tobytes()))
 levels=[]
 for mip in range(6):
  w,h=64>>mip,32>>mip
  if mip==0:m=A.astype('<f2')
  else:
   rgb=prefilter(A,w,h,mip/5);m=np.concatenate([rgb,np.zeros((*rgb.shape[:3],1),np.float32)],-1).astype('<f2')
  levels.append(payload(out,f'specular-{mip}.bin.gz',m.tobytes(),width=w,height=h,layers=N,roughness=mip/5))
 lut=brdf_lut();brdf=payload(out,'ggx-brdf.bin.gz',lut.astype('<f2').tobytes(),width=lut.shape[1],height=lut.shape[0]);pp=payload(out,'probe-info.bin.gz',probe_info(p,sh).tobytes(),count=N,height=8)
 report=dict(schema='yomichi/west-neighborhood-candidate-lightfield/1',sourceManifestSHA256=SOURCE,sourceArtSHA256=r['sourceArtSHA256'],sourceTriangles=FACECOUNT,sourceRegistrySHA256=REG,inputDigest=r['inputDigest'],canonicalGeometry=r['canonicalGeometry'],sourceProbeJSONSHA256=H(jb),sourceRadianceSHA256=r['radianceSHA256'],probeCount=N,domains=meta,roomBounds=bounds,roomOrder=rooms,indoorAtlas=indoor,specularMips=levels,brdf=brdf,probeInfo=pp,maxSHQuantizationError=err,replicateRelativeL2P90=r['replicateRelativeL2P90'],runtimeApproval=False,scope='Exact expanded physical lightfield, distinct storey domains, no runtime acceptance yet.')
 (out/'west-neighborhood-lightfield.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('capture',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();compile_field(a.capture,a.out)
