"""Read linear Radiance RGBE panorama with exact documented scan orientation.
No JPG/tonemap or conversion through display gamma. Code for expected -Y +X files.
"""
import numpy as np,struct
from pathlib import Path

def read(path):
 with Path(path).open('rb') as f:
  assert f.readline().startswith(b'#?RADIANCE')
  mode=None
  while (line:=f.readline().strip()):
   if line.startswith(b'FORMAT='):mode=line.split(b'=')[1]
  assert mode==b'32-bit_rle_rgbe'
  direction,h,bearing,w=f.readline().split();assert direction==b'-Y' and bearing==b'+X';w=int(w);h=int(h)
  dst=np.empty((h,w,4),dtype='u1')
  for y in range(h):
   a,b,hi,lo=struct.unpack('<4B',f.read(4));assert a==b==2 and (hi<<8)+lo==w
   for c in range(4):
    x=0
    while x<w:
     n,j=f.read(2)
     if n>128:k=n-128;dst[y,x:x+k,c]=j;x+=k
     else:assert n>0;dst[y,x,c]=j;dst[y,x+1:x+n,c]=np.frombuffer(f.read(n-1),dtype='u1');x+=n
  assert f.read()==b''
 ex=dst[:,:,3];factor=np.ldexp(np.float32(1),ex.astype('i2')-136);factor[ex==0]=0;return dst[:,:,:3].astype('f4')*factor[:,:,None]
