"""Numerical transport tests in metres. Writes solely to a new temp directory."""
import numpy as np, subprocess as sp, tempfile, os, sys, hashlib
from pathlib import Path
T=Path(__file__).resolve().parent
def flat(y,half,up,color):
 a=[-half,y,-half];b=[half,y,-half];c=[half,y,half];d=[-half,y,half]
 return [[*a,*c,*b,*color],[*a,*d,*c,*color]] if up else [[*a,*b,*c,*color],[*a,*c,*d,*color]]
with tempfile.TemporaryDirectory() as tmp:
 tmp=Path(tmp);scene=tmp/'s.f32';op=tmp/'o.bin';out=tmp/'b.f32'
 def setup(t,m):
  np.array(t,dtype='<f4').tofile(scene);op.write_bytes(bytes(m))
 def bake(S=256,B=3,N=2):
  sp.run([T/'transport','bake',scene,op,T/'day-sky.bin',out,str(S),str(B),str(N)],check=True,stdout=sp.DEVNULL);return np.fromfile(out,'<f4').reshape(-1,6)
 recv=flat(0,.1,True,[.5]*3);cover=flat(1,80,False,[.6]*3)
 setup(recv,[0,0]);ex=bake();assert np.all(ex[:,3:5]==1);assert np.all(ex[:,5]==0)
 # Each side of a clear uncoated pane is included; no daylight is added behind it.
 setup(recv+cover,[0,0,1,1]);gl=bake();assert np.all((.84<gl[:2,3])&(gl[:2,3]<.94));assert gl[0,4]<1 and gl[0,4]>.78
 setup(recv+cover,[0]*4);roof=bake();assert np.max(roof[:2,3])==0 and np.max(roof[:2,4])<.01
 # Red reflected sunlight illuminates the underside even though direct sun and the sky are both invisible.
 setup(flat(0,80,True,[.8,.12,.08])+flat(1,.1,False,[.7]*3),[0]*4);r0=bake(B=0);r3=bake();assert r0[2,3]==r0[2,4]==0 and r3[2,5]>.1 and r3[2,0]>4*r3[2,1];assert np.allclose(r3,bake(N=1),rtol=0,atol=0)
 # Transparent texels are holes for both the visible membrane and shadow rays.
 setup(recv+cover,[0,0,2,2]);UV=np.zeros((4,7),'<f4');UV[:2,6]=-1;UV.tofile(str(scene)+'.alpha-uv.f32')
 width=height=2;head=np.array([2,2,1],'<u4').tobytes();mp=Path(str(scene)+'.alpha.u8');mp.write_bytes(head+bytes(4));hole=bake();assert np.max(abs(hole[:2,:5]-ex[:2,:5]))<1e-7
 mp.write_bytes(head+bytes([255])*4);blocked=bake();assert np.max(blocked[:2,3])==0
 # A covered leaf does not pass the direct solar disc, but its *underside* receives
 # light transmitted diffusely from the sun and sky on its upper side.
 for path in [Path(str(scene)+'.alpha-uv.f32'),Path(str(scene)+'.alpha.u8')]:path.unlink()
 setup(recv+cover,[0,0,2,2]);under=bake();backs=np.fromfile(str(out)+'.leafback.f32','<f4').reshape(-1,6)
 assert backs.shape==(2,6) and (backs[:,3]>.99).all() and np.max(under[2:,3])==0
 assert under[0,5]>.08 and under[0,1]>under[0,0]*1.8
 print('PASS: open sky, solar disk, pane transmittance, blocked roof, red diffuse transfer, multiple workers bit-identical, alpha hole equivalence, two-sided leaf BTDF and backside field. Glass solar T=%.6f; bounced red RGB=%s'%(gl[0,3],np.round(r3[2,:3],3)))
