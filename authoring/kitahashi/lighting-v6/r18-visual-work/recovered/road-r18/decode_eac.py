"""Khronos unsigned EAC RG11 exact decoded data from actual R17 packed texture pages."""
from pathlib import Path
import numpy as np,json,gzip,struct,hashlib
B=Path('../r17-light/imports');P=B/'texture-pages'
index=json.load(open(P/'index.json'));b=gzip.decompress((B/'infra/district-road.glb.gz').read_bytes());L=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+L])
T=np.array([[-3,-6,-9,-15,2,5,8,14],[-3,-7,-10,-13,2,6,9,12],[-2,-5,-8,-13,1,4,7,12],[-2,-4,-6,-13,1,3,5,12],[-3,-6,-8,-12,2,5,7,11],[-3,-7,-9,-11,2,6,8,10],[-4,-7,-8,-11,3,6,7,10],[-3,-5,-8,-11,2,4,7,10],[-2,-6,-8,-10,1,5,7,9],[-2,-5,-8,-10,1,4,7,9],[-2,-4,-8,-10,1,3,7,9],[-2,-5,-7,-10,1,4,6,9],[-3,-4,-7,-10,2,3,6,9],[-1,-2,-3,-10,0,1,2,9],[-4,-6,-8,-9,3,5,7,8],[-3,-5,-7,-9,2,4,6,8]])
pages={}
def mip(r,lev):
 for pg,off,a,z in r['segments']:
  if a<=lev<z:
   if pg not in pages:
    q=index['pages'][pg];z=(P/q['url']).read_bytes();pages[pg]=gzip.decompress(z) if z[:2]==b'\x1f\x8b' else z;assert len(pages[pg])==q['decodedBytes']
   off+=sum(q[2] for q in r['levels'][a:lev]);w,h,n=r['levels'][lev];return w,h,pages[pg][off:off+n]
 raise RuntimeError()
def decode(buf,w,h):
 blocks=np.frombuffer(buf,dtype='>u8').astype(np.uint64).reshape(-1,2)
 base=(blocks>>56).astype(np.int32);mult=((blocks>>52)&15).astype(np.int32);table=((blocks>>48)&15).astype(np.int32)
 ix=((blocks[:,:,None]>>np.arange(45,-1,-3,dtype=np.uint64))&7).astype(np.int32)
 mods=T[table[:,:,None],ix];vals=np.clip(base[:,:,None]*8+4+mods*np.where(mult[:,:,None]==0,1,8*mult[:,:,None]),0,2047)/2047.
 vals=vals.reshape((h+3)//4,(w+3)//4,2,4,4).transpose(0,4,1,3,2).reshape((h+3)//4*4,(w+3)//4*4,2)
 return vals[:h,:w]
out={}
for i in [1,2,4,5,7,8]:
 im=j['images'][i];key=next(iter(next(iter(im['extras']['yomichiRaster']['refs'].values())).values()));r=index['records'][key];assert r['mode']=='rg';rec={}
 for lev in [0,1,2,3,4]:
  w,h,buf=mip(r,lev);a=decode(buf,w,h);rec[w]={'mean':a.mean((0,1)).tolist(),'std':a.std((0,1)).tolist(),'p10p90':np.quantile(a,[.1,.9],axis=(0,1)).tolist()};print(i,im['name'],w,a.mean((0,1)).round(5),a.std((0,1)).round(5))
 out[i]=rec
Path('actual-gpu-stats.json').write_text(json.dumps(out,indent=2))
