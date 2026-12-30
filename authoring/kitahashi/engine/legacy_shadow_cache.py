"""Compile invalid hover/shadow cache region mask without changing legacy source.
G=0 is the existing native receiver shader's explicit 'no cached measurement'
sentinel. The shader falls through to the actual matching shadow trajectories.
"""
import gzip,json,math,struct
from pathlib import Path
def prepare(d,doc):
 p=d/'ground-sun.bin.gz';out=d/'imports'/'ground-receivers.bin.gz'
 src=bytearray(gzip.decompress(p.read_bytes()));gm,w,h=struct.unpack_from('<3I',src)
 areas=doc.get('replacedShadowAreas',[])
 if not areas:return 'ground-sun.bin.gz',0
 L=4 if gm in (0x344e5553,0x354e5553) else 2 if gm==0x324e5553 else 1
 west=-21 if gm==0x354e5553 else -18
 Z=-52 if L>=2 else -26;dz=34 if L>=2 else 42
 grid=[(-6,Z,12,dz),(-6,Z+dz,12,dz),(west,-72,-2-west,35),(-2,-72,16,35)][:L]
 changed=0
 for layer,(X,Z,sx,sz) in enumerate(grid):
  for rect in areas:
   if len(rect)!=4 or any(not math.isfinite(float(v)) for v in rect) or rect[0]>rect[2]or rect[1]>rect[3]:raise ValueError('Bad replacedShadowAreas rectangle')
   x0,z0,x1,z1=rect
   ix0=max(0,math.floor((x0-X)*w/sx)-1);ix1=min(w,math.ceil((x1-X)*w/sx)+1)
   iy0=max(0,math.floor((z0-Z)*h/sz)-1);iy1=min(h,math.ceil((z1-Z)*h/sz)+1)
   if ix1<=ix0 or iy1<=iy0:continue
   for row in range(iy0,iy1):
    k=12+2*((layer*h+row)*w+ix0)+1
    cut=src[k:k+2*(ix1-ix0):2];changed+=sum(v!=0 for v in cut);src[k:k+2*(ix1-ix0):2]=bytes(len(cut))
 out.write_bytes(gzip.compress(src,6,mtime=0));return 'imports/ground-receivers.bin.gz',changed
