#!/usr/bin/env python3
"""Fresh exact five-asset neighborhood lightfield. Separate exterior and three
indoor domain atlases; per-probe SH row packed with positions for receiver-range
checks. No old radiance or inferred light. Actual candidate receipt required."""
import argparse,json,gzip
from pathlib import Path
import numpy as np
from bake_neighborhood_candidate import SOURCE,HASHES,FACECOUNT,IDS,BOUNDS,domain
from build_hinata_lightfield import H,select,prefilter,brdf_lut,payload
from build_aki_probe_grid import pack_volume
from bake_aki_probes import projection
DIMS={'outdoor':([-18,.1,-46],[37,9,73],1.),'hinata':([3.605,.17,-9.91],[18,12,24],.25),
      'w4':([-10.855,.278,-17.755],[26,11,20],.25),
      'e5':([5.9225,.295,-23.364],[25,11,21],.25)}
ROOMS=['hinata','w4','e5']
def grid_for(name,probes,ranges,sh,labels):
 origin,dim,step=DIMS[name];nx,ny,nz=dim
 v=np.zeros((nz,ny,nx,28),np.float32);idx=np.zeros((nz,ny,nx,4),np.uint8)
 allowed=np.array(labels)==name;assert allowed.sum()>0 and len(labels)<255
 indoor=name!='outdoor'
 for k in range(nz):
  for j in range(ny):
   for i in range(nx):
    p=np.array(origin)+step*np.array([i,j,k])
    if indoor:p=np.clip(p,np.array(BOUNDS[name][0])+.025,np.array(BOUNDS[name][1])-.025)
    ids,w,c=select(p,probes,ranges,allowed,2.5 if indoor else 7.,5. if indoor else 14.)
    if not len(ids):continue
    v[k,j,i,:27]=np.sum(sh[ids]*w[:,None],axis=0)*c;v[k,j,i,27]=c
    idx[k,j,i,:len(ids)]=ids+1
 assert np.all(np.isfinite(v))and np.all((v[...,27]>=0)&(v[...,27]<=1))
 return v,idx
def atlas(domains):
 nx=max(domains[n][0].shape[2]for n in ROOMS);ny=max(domains[n][0].shape[1]for n in ROOMS);nz=sum(domains[n][0].shape[0]for n in ROOMS)
 ir=np.zeros((nz*7,ny,nx,4),'<f2');sel=np.zeros((nz,ny,nx,4),np.uint8)
 meta={};z=0
 for name in ROOMS:
  v,q=domains[name];nz0,ny0,nx0,_=v.shape
  ir[7*z:7*(z+nz0),:ny0,:nx0,:]=np.frombuffer(pack_volume(v),'<f2').reshape(7*nz0,ny0,nx0,4)
  sel[z:z+nz0,:ny0,:nx0,:]=q
  meta[name]={'irrZ':7*z,'selZ':z}
  z+=nz0
 return ir,sel,meta
def probe_info(probes,sh):
 # RGBA32F, 8 rows: row0 xyz position, rows1..7 SH9 packed 27 floats.
 # Last SH component unused. Separately sample each coefficient with texelFetch.
 p=np.zeros((8,len(probes),4),'<f4');p[0,:,:3]=probes;p[0,:,3]=1
 coeff=np.zeros((len(probes),28),'<f4');coeff[:,:27]=sh;p[1:]=coeff.reshape(len(probes),7,4).transpose(1,0,2)
 return p
def compile_field(c,out):
 out.mkdir(parents=True,exist_ok=True);jb=(c/'neighborhood-probes.json').read_bytes();j=json.loads(jb);r=j['report'];cap=json.loads((c/'capture-input.json').read_bytes());lock=json.loads((c/'optical-lock.json').read_bytes())
 assert r['schema']=='yomichi/neighborhood-physical-pilot/1'and r['sourceManifestSHA256']==SOURCE and r['sourceArtSHA256']==HASHES and r['sourceTriangles']==FACECOUNT and r['spp']==128 and r['bounces']==4 and not r['runtimeApproval']
 assert r['canonicalGeometry']==cap['canonicalGeometry']==lock['canonicalGeometry'] and r['inputDigest']==cap['inputDigest'] and [lock['components']['staticGLBs'][m]for m in IDS]==HASHES
 assert cap['glassRegistrySHA256']=='b4ea05053d89f3b9bb7643166f135cae0b912749956ee1f4616698465d04014a'
 z=(c/'neighborhood-radiance.bin.gz').read_bytes();raw=gzip.decompress(z);assert H(z)==r['radianceSHA256']and H(raw)==r['radianceRawSHA256']
 A=np.frombuffer(raw,'<f2').reshape(116,32,64,4).astype(np.float32);assert np.isfinite(A).all()and A.min()>=0
 p=np.asarray(r['positions'],float);labels=r['domains'];assert [domain(q)for q in p]==labels and {n:labels.count(n)for n in DIMS}=={'outdoor':50,'hinata':30,'w4':18,'e5':18}
 sh=np.array(j['irradianceSH9']);assert sh.shape==(116,27);s2,_,_=projection(A.astype(float));err=float(np.abs(s2.reshape(116,27)-sh).max());assert err<.02
 grids={n:grid_for(n,p,A[:,:,:,3],sh,labels)for n in DIMS}
 meta={}
 for name,(v,q)in grids.items():
  o,d,step=DIMS[name];meta[name]=dict(origin=o,dim=d,stepM=step,probeCount=labels.count(name),totalVoxels=int(v[...,27].size),nonzeroConfidence=int(np.count_nonzero(v[...,27])),fullConfidence=int(np.count_nonzero(v[...,27]==1)))
  print(name,meta[name],flush=True)
 v,q=grids['outdoor'];meta['outdoor'].update(irradiance=payload(out,'outdoor-irr.bin.gz',pack_volume(v)),selection=payload(out,'outdoor-select.bin.gz',q.tobytes()))
 ir,sel,offsets=atlas(grids)
 for n in ROOMS:meta[n].update(offsets[n])
 indoor=dict(irrDim=[ir.shape[2],ir.shape[1],ir.shape[0]],selDim=[sel.shape[2],sel.shape[1],sel.shape[0]],irradiance=payload(out,'indoor-atlas-irr.bin.gz',ir.tobytes()),selection=payload(out,'indoor-atlas-select.bin.gz',sel.tobytes()))
 levels=[]
 for mip in range(6):
  w,h=max(1,64>>mip),max(1,32>>mip)
  if mip==0:m=A.astype('<f2')
  else:
   rgb=prefilter(A,w,h,mip/5);m=np.concatenate([rgb,np.zeros((*rgb.shape[:3],1),np.float32)],-1).astype('<f2')
  levels.append(payload(out,f'specular-{mip}.bin.gz',m.tobytes(),width=w,height=h,layers=116,roughness=mip/5))
 lut=brdf_lut();brdf=payload(out,'ggx-brdf.bin.gz',lut.astype('<f2').tobytes(),width=lut.shape[1],height=lut.shape[0])
 info=probe_info(p,sh);pp=payload(out,'probe-info.bin.gz',info.tobytes(),count=116,height=8)
 report=dict(schema='yomichi/neighborhood-candidate-lightfield/1',sourceManifestSHA256=SOURCE,sourceArtSHA256=HASHES,sourceTriangles=FACECOUNT,sourceRegistrySHA256=cap['glassRegistrySHA256'],inputDigest=r['inputDigest'],canonicalGeometry=r['canonicalGeometry'],sourceProbeJSONSHA256=H(jb),sourceRadianceSHA256=r['radianceSHA256'],probeCount=116,domains=meta,roomBounds=BOUNDS,indoorAtlas=indoor,specularMips=levels,brdf=brdf,probeInfo=pp,maxSHQuantizationError=err,replicateRelativeL2P90=r['replicateRelativeL2P90'],runtimeApproval=False,scope='Full exact geometry lightfield: exterior plus separate indoor atlases, per-probe diffuse SH and range for visibility recheck; no final receiver acceptance.')
 (out/'neighborhood-lightfield.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('capture',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();compile_field(a.capture,a.out)
