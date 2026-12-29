"""Convert native triangle irradiance to RGBA host format; preserve secondary face transport exactly before quantization."""
from pathlib import Path
import hashlib,sys,gzip,numpy as np
d=Path(sys.argv[1]);out=Path(sys.argv[2]);a=np.fromfile(d/'light.f32','<f4').reshape(-1,6);flags=np.fromfile(out/'optics.bin','u1');back=np.fromfile(d/'light.f32.leafback.f32','<f4').reshape(-1,6);assert len(a)==len(flags) and len(back)==sum(flags==2) and np.isfinite(a).all() and np.isfinite(back).all()
def gz(path,data):
 with open(path,'wb')as f:
  with gzip.GzipFile(fileobj=f,mtime=0,mode='wb',compresslevel=6)as z:z.write(data)
gz(out/'light.bin.gz',a[:,:4].astype('<f4').tobytes());b=np.zeros((len(a),4),dtype='<f2');b[flags==2]=back[:,:4];gz(out/'leaf-back.bin.gz',b.tobytes())
