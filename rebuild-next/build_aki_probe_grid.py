#!/usr/bin/env python3
"""Precompute a conservative pilot irradiance volume from the actual new C++ bake.
The nearest visible probe search uses captured opaque range, not just distance.
It is an internal comparison approximation, not a receiver lightmap or final GI.
"""
import argparse,gzip,hashlib,json
from pathlib import Path
import numpy as np
from bake_aki_probes import projection
H=lambda b:hashlib.sha256(b).hexdigest()
SOURCE='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
INPUT='2ac33226abef7c22abd0383a1b4466b0a71ce5efec1e8cefd609208bdd52fc04'
CANONICAL='a3197b3d5d7a47a7ded09277cb3488e883da7c6345be5a393bc018353e61fee9'
PILOT='508f1c207879531b8c3d277f66828f6be534e636593a1fe63790ae66b7041d3c'

def visible_ranges(delta,ranges):
    """delta: Nx3 from each probe to a receiver. Probe lat-long ranges at
    actual sample centres. Minimum surrounding opaque range rejects leakage
    through a wall more conservatively than linear blending of far samples.
    It is not a true visibility query; thin/oblique walls can still leak.
    """
    n,h,w=ranges.shape;dist=np.linalg.norm(delta,axis=1)
    q=delta/np.maximum(dist[:,None],1e-12)
    u=(np.arctan2(q[:,2],q[:,0])/(2*np.pi)+.5)*w-.5
    v=np.clip((np.arcsin(np.clip(q[:,1],-1,1))/np.pi+.5)*h-.5,0,h-1)
    x=np.floor(u).astype(int);y=np.floor(v).astype(int);j=np.arange(n)
    r=np.minimum.reduce([ranges[j,y,x%w],ranges[j,y,(x+1)%w],ranges[j,np.minimum(y+1,h-1),x%w],ranges[j,np.minimum(y+1,h-1),(x+1)%w]])
    return dist,(dist<=r+.12)|(dist<1e-5)

def interpolate(P,probes,ranges,sh):
    dist,clear=visible_ranges(P-probes,ranges)
    valid=np.flatnonzero(clear&(dist<=14.))
    if len(valid)==0:return np.zeros(28,dtype=np.float64)
    order=valid[np.argsort(dist[valid],kind='stable')[:4]]
    w=1./np.maximum(dist[order],.25)**2
    # No high-confidence extrapolation into unmeasured neighbourhoods.
    confidence=float(np.clip((14.-dist[order[0]])/7.,0.,1.))
    coeff=np.average(sh[order],axis=0,weights=w)*confidence
    return np.r_[coeff,confidence]

def make_volume(probes,ranges,sh,origin,dim,step):
    nx,ny,nz=dim;out=np.zeros((nz,ny,nx,28),np.float64)
    for k in range(nz):
        for j in range(ny):
            for i in range(nx):out[k,j,i]=interpolate(np.array(origin)+step*np.array([i,j,k]),probes,ranges,sh)
    assert np.isfinite(out).all() and (out[...,27]>=0).all() and (out[...,27]<=1).all()
    return out

def pack_volume(v):
    nz,ny,nx,w=v.shape;assert w==28
    # Seven RGBA bands along Z; shader samples a band separately with clamped
    # texel-centre coordinates, so interpolation cannot mix coefficient bands.
    return v.astype('<f2').reshape(nz,ny,nx,7,4).transpose(3,0,1,2,4).copy().tobytes()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pilot',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    jraw=(a.pilot/'aki-probes.json').read_bytes();assert H(jraw)==PILOT,'Wrong fresh pilot artifact'
    j=json.loads(jraw);r=j['report'];cap=json.loads((a.pilot/'capture-input.json').read_bytes());lock=json.loads((a.pilot/'optical-lock.json').read_bytes())
    assert r['sourceManifestSHA256']==SOURCE and r['inputDigest']==cap['inputDigest']==INPUT and r['canonicalGeometry']==cap['canonicalGeometry']==lock['canonicalGeometry']==CANONICAL
    assert r['bounces']==4 and r['spp']==128 and r['runtimeApproval'] is False and len(r['positions'])==53
    z=(a.pilot/'aki-radiance.bin.gz').read_bytes();raw=gzip.decompress(z);assert H(z)==r['radianceSHA256'] and H(raw)==r['radianceRawSHA256']
    radiance=np.frombuffer(raw,'<f2').reshape(53,32,64,4).astype(np.float64);assert np.isfinite(radiance).all() and radiance.min()>=0
    probes=np.array(r['positions'],np.float64);sh=np.array(j['irradianceSH9'],np.float64);assert sh.shape==(53,27)
    # Independently reconstruct from transported half-floats, allowing only
    # expected quantization loss relative to original float32 SH coefficients.
    sh2,_,_=projection(radiance);difference=np.abs(sh2.reshape(53,27)-sh)
    assert difference.max()<.02,(difference.max(),'Packed radiance inconsistent with SH')
    origin=[-18,.1,-46];dim=[37,9,73];step=1.
    v=make_volume(probes,radiance[:,:,:,3],sh,origin,dim,step);raw=pack_volume(v);gz=gzip.compress(raw,6,mtime=0)
    a.out.mkdir(parents=True,exist_ok=True);(a.out/'aki-probe-grid.bin.gz').write_bytes(gz)
    # Verify original coeff & confidence survive half precision; no accepted final receiver field.
    conf=v[...,27];report={'schema':'yomichi/aki-probe-grid-pilot/1','sourceManifestSHA256':SOURCE,'inputDigest':INPUT,'canonicalGeometry':CANONICAL,'pilotJSONSHA256':PILOT,
        'units':'E cosine-convolved SH9, premultiplied by confidence; no direct sun; use instead of matching portion of unoccluded sky, not in addition',
        'origin':origin,'dim':dim,'stepM':step,'layout':'RGBA16F little-endian seven contiguous Z bands; final component confidence',
        'packedSHA256':H(gz),'rawSHA256':H(raw),'rawBytes':len(raw),'packedBytes':len(gz),'confidenceNonzero':int(np.count_nonzero(conf)),'totalVoxels':int(conf.size),'fullConfidence':int(np.count_nonzero(conf==1)),
        'maximumHalfQuantizationSHError':float(difference.max()),'replicateRelativeL2P90':r['replicateRelativeL2P90'],'runtimeApproval':False,
        'scope':'Internal range-gated nearest four pilot only. Opaque ranges coarse, not guaranteed receiver visibility. Unknown cells blend to analytic sky baseline. Actual charts/geometry and visual comparison required.'}
    (a.out/'aki-probe-grid.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
