#!/usr/bin/env python3
"""Fresh four-bounce native probe pilot for Aki, on the exact full source context.

Full original source surroundings are included in transport for real bounce
and occlusion; topology is still frozen, and the current internal visible
corridor is a subset. This is not a validated final lightmap or GPU release.
"""
import argparse,gzip,hashlib,json,subprocess,time
from pathlib import Path
import numpy as np
H=lambda b:hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
def run(args):subprocess.run([str(x)for x in args],check=True)
def projection(a):
    n,h,w,_=a.shape
    Y,X=np.indices((h,w));lat=((Y+.5)/h-.5)*np.pi;phi=((X+.5)/w-.5)*2*np.pi
    x,y,z=np.cos(lat)*np.cos(phi),np.sin(lat),np.cos(lat)*np.sin(phi)
    om=2*np.pi/w*(np.sin(((Y+1)/h-.5)*np.pi)-np.sin((Y/h-.5)*np.pi));assert abs(om.sum()-4*np.pi)<1e-7
    basis=np.stack([np.full_like(x,.2820947918),.4886025119*y,.4886025119*z,.4886025119*x,1.092548431*x*y,1.092548431*y*z,.3153915653*(3*z*z-1),1.092548431*x*z,.5462742153*(x*x-y*y)],-1)
    sh=np.einsum('hwk,nhwc->nkc',basis*om[...,None]*np.pi*np.array([1]+[2/3]*3+[1/4]*5),a[:,:,:,:3])
    # Independent six-axis quadrature from actual raw radiance, units E not E/pi.
    normals=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
    direct=np.einsum('mhw,nhwc->nmc',np.maximum(0,np.einsum('mi,hwi->mhw',normals,np.stack([x,y,z],-1)))*om,a[:,:,:,:3])
    bx,by,bz=normals.T
    test=np.stack([np.full_like(bx,.2820947918),.4886025119*by,.4886025119*bz,.4886025119*bx,1.092548431*bx*by,1.092548431*by*bz,.3153915653*(3*bz*bz-1),1.092548431*bx*bz,.5462742153*(bx*bx-by*by)],-1)
    approx=np.einsum('mk,nkc->nmc',test,sh)
    return sh,direct,approx

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('site',type=Path);p.add_argument('capture',type=Path);p.add_argument('solver',type=Path);p.add_argument('points',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    site,cap,solver,out=[x.resolve()for x in [a.site,a.capture,a.solver,a.out]]
    source_hash=H((site/'manifest.sha256.json').read_bytes());assert source_hash=='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
    info=read(cap/'capture-input.json');assert info['triangles']==5950181 and info['maps']==811 and info['models']==169 and info['instances']==1139 and info['inputDigest']=='2ac33226abef7c22abd0383a1b4466b0a71ce5efec1e8cefd609208bdd52fc04' and info['canonicalGeometry']=='a3197b3d5d7a47a7ded09277cb3488e883da7c6345be5a393bc018353e61fee9'
    assert H((cap/'mixed.f32').read_bytes())=='9bbbde1f4c74459586d9db8137361613880bb055ef9a98caa18d32c728ffc971'
    pts=[q for q in read(a.points)['positions']if -14<=q[0]<=14 and -45<=q[2]<=23];assert len(pts)==53 and len(set(map(tuple,pts)))==53
    pt=cap/'aki-points.txt';pt.write_text(''.join(' '.join(map(str,q))+'\n'for q in pts))
    raw=cap/'aki-radiance.f32';scout=cap/'aki-scout.txt'
    run([solver,'--scout',cap/'mixed.f32',cap,cap/'capture-sky.bin',pt,scout,cap/'moving-native-triangles.txt'])
    s=np.loadtxt(scout).reshape(-1,3);assert len(s)==len(pts) and np.all((s[:,0]>.40)&(s[:,1]<.28)),s
    t=time.monotonic();run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',pt,raw,64,32,128,4,cap/'moving-native-triangles.txt'])
    elapsed=time.monotonic()-t
    A=np.fromfile(raw,'<f4').reshape(len(pts),32,64,4);assert np.isfinite(A).all() and A.min()>=0 and A.max()<65504
    sh,E,Esh=projection(A)
    # Fresh independent higher-spp replicate from a different site order.
    ix=[48,41,34,28,21,16,12,7];rep=cap/'replicate-points.txt';rep.write_text(''.join(' '.join(map(str,pts[i]))+'\n'for i in ix))
    rawn=cap/'replicate-radiance.f32';run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',rep,rawn,64,32,256,4,cap/'moving-native-triangles.txt'])
    R=np.fromfile(rawn,'<f4').reshape(len(ix),32,64,4);assert np.isfinite(R).all() and R.min()>=0
    _,Er,_=projection(R);ref=np.linalg.norm(Er,axis=-1);delta=np.linalg.norm(E[ix]-Er,axis=-1)
    relative=delta/np.maximum(ref,.02)
    out.mkdir(parents=True,exist_ok=True);gz=gzip.compress(A.astype('<f2').tobytes(),6,mtime=0);(out/'aki-radiance.bin.gz').write_bytes(gz)
    report={'schema':'yomichi/fresh-aki-probe-pilot/1','sourceManifestSHA256':source_hash,'inputDigest':info['inputDigest'],'canonicalGeometry':info['canonicalGeometry'],
            'mixedGeometrySHA256':'9bbbde1f4c74459586d9db8137361613880bb055ef9a98caa18d32c728ffc971','solverSHA256':H(solver.read_bytes()),'sourceTriangles':info['triangles'],'positions':pts,'spp':128,'bounces':4,'traceSeconds':elapsed,
            'units':'scene-linear diffuse irradiance E (not E/pi); SH9 convolved with cosine hemisphere, separate direct sunlight; full original surroundings transport, not final slice-specific geometry or visual acceptance',
            'radianceShape':[len(pts),32,64,4],'radianceSHA256':H(gz),'radianceRawSHA256':H(gzip.decompress(gz)),
            'scout':s.tolist(),'independentReplicateIndices':ix,'replicateSPP':256,'replicateRelativeL2Median':float(np.median(relative)),'replicateRelativeL2P90':float(np.quantile(relative,.9)),'replicateRelativeL2Max':float(np.max(relative)),'SHProjectionAbsP95':float(np.quantile(np.abs(E-Esh),.95)),
            'runtimeApproval':False,'scope':'Fresh original-source Aki probe pilot; visual integration and interpolation/occluded interiors still require independent actual tests'}
    (out/'aki-probes.json').write_text(json.dumps({'report':report,'irradianceSH9':sh.reshape(len(pts),27).tolist()},separators=(',',':')),encoding='utf8')
    (out/'capture-input.json').write_bytes((cap/'capture-input.json').read_bytes());(out/'optical-lock.json').write_bytes((cap/'optical-lock.json').read_bytes())
    print(json.dumps({k:v for k,v in report.items() if k not in ('positions','scout')},indent=2),flush=True)
if __name__=='__main__':main()
