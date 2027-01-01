import argparse,pathlib,gzip,json,numpy as np
a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('coords');a.add_argument('dest');a.add_argument('--width',type=int,default=128);a.add_argument('--height',type=int,default=64);o=a.parse_args();d=pathlib.Path(o.dest);d.mkdir(parents=True,exist_ok=True)
c=np.loadtxt(o.coords).reshape(-1,3);v=np.fromfile(o.source,'<f4').reshape(len(c),o.height,o.width,4);assert np.isfinite(v).all() and (v[...,:3]>=0).all() and (v[...,3]>0).all()
b=v.astype('<f2').tobytes()
with open(d/'probe.bin.gz','wb') as f:
 with gzip.GzipFile(fileobj=f,mode='wb',mtime=0,compresslevel=7)as z:z.write(b)
(d/'probe.json').write_text(json.dumps({'width':o.width,'height':o.height,'positions':c.tolist(),'format':'linear RGBA16F; alpha = distance metres'},separators=(',',':')))
print('HDR positions',len(c),'width',o.width,'height',o.height,'sky pixels',int((v[...,3]>127).sum()),'surface pixels',int((v[...,3]<=127).sum()),'wire bytes',(d/'probe.bin.gz').stat().st_size)
s=pathlib.Path(__file__).with_name('day-sky.bin').read_bytes();assert s[:4]==b'SKY1'
a=np.frombuffer(s[12:],'<f4').reshape(48,96,3);buf=np.ones((48,96,4),'<f2');buf[...,:3]=a
with open(d/'sky-angular.bin.gz','wb') as f:
 with gzip.GzipFile(fileobj=f,mode='wb',mtime=0,compresslevel=7)as z:z.write(buf.tobytes())
