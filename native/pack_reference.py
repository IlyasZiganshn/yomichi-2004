"""Pack exact authored GPU-triangle UVs, checked against the C++ input order.
The diffuse reference uses bilinear level-zero sampling (not a replica of GPU mip choice)."""
from PIL import Image
import numpy as np,pathlib,struct,json,gzip,sys
r=pathlib.Path(sys.argv[1]);dst=pathlib.Path(sys.argv[2]);dst.mkdir(parents=True,exist_ok=True)
s=json.loads((r/'world.json').read_text());a=np.frombuffer(gzip.decompress((r/'scene.bin.gz').read_bytes()),dtype=np.dtype([('p','<f4',3),('flags','i1',4),('uv','<f4',2),('rgba','u1',4)])).reshape(-1,3)
soup=np.fromfile(r/'bake-input.f32','<f4').reshape(-1,12);assert np.array_equal(a['p'].reshape(-1,9),soup[:,:9]);nt=len(s['materials']);m=np.zeros((len(a),8),'<f4');m[:,:6]=a['uv'].reshape(-1,6);m[:,6]=a['rgba'][:,0,3];m[:,7]=a['flags'][:,0,3];m.tofile(dst/'sample-uv.f32')
D=256
with (dst/'sample-colors.bin').open('wb')as f:
 f.write(struct.pack('<4I',0x314c4f43,D,D,nt));np.array(s['averages'],'<f4').tofile(f)
 for i in range(nt):
  for ch in ['c','n']:
   f.write(np.array(Image.open(r/'maps'/f'{i}-{ch}.webp').convert('RGB').resize((D,D),Image.Resampling.LANCZOS),np.uint8).tobytes())
print('Offline rays can sample',nt,'actual material arrays;',len(a),'UV triangles verified.')
