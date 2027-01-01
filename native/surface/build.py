"""Build a spatial physically integrated incident-radiance field on architecture where simple per-face resolution is inadequate."""
from pathlib import Path
import sys,subprocess,numpy as np,struct,hashlib,gzip,json,time,os
P=Path(__file__).resolve().parent;T=P.parent;B,Q,O=map(lambda v:Path(v).resolve(),sys.argv[1:4]);O.mkdir(exist_ok=True,parents=True);F=B/'bake-input.f32';srcsha=hashlib.sha256(F.read_bytes()).hexdigest();assert json.loads((B/'world.json').read_text())['sourceSha']==srcsha
def run(*args,env=None):subprocess.run(list(map(str,args)),check=True,env=env)
run('g++','-O3','-std=c++17','-pthread',P/'field.cpp','-o',O/'field')
for _ in range(450):
 if (Q/'bake.json').exists() and (Q/'light.f32').stat().st_size==F.stat().st_size//2:break
 time.sleep(1)
start=time.monotonic();run(O/'field',F,B/'optics.bin',T/'day-sky.bin',Q/'light.f32',O/'field.raw',O/'field.json',env=dict(os.environ,YOMI_REFERENCE_MAPS=str(Q/'materials')))
raw=(O/'field.raw').read_bytes();m,n,k,s=struct.unpack_from('<4I',raw);ids=np.frombuffer(raw,'<u4',k,16);v=np.frombuffer(raw,'<f4',-1,16+4*k).reshape(k,s,s,3);assert np.isfinite(v).all() and v.min()>=0 and v.max()<60000
tiles=64;h=(k+tiles-1)//tiles;A=np.ones((h*s,tiles*s,4),'<f2')
for i,q in enumerate(v):y,x=divmod(i,tiles);A[y*s:(y+1)*s,x*s:(x+1)*s,:3]=q
with (O/'surface-field.bin.gz').open('wb')as ff:
 with gzip.GzipFile(fileobj=ff,mode='wb',mtime=0,filename='',compresslevel=7)as z:z.write(struct.pack('<5I',m,n,k,s,tiles));z.write(ids.tobytes());z.write(A.tobytes())
res=json.loads((O/'field.json').read_text());res.update(sourceSha=srcsha,inputLightSHA256=hashlib.sha256((Q/'light.f32').read_bytes()).hexdigest(),wireSHA256=hashlib.sha256((O/'surface-field.bin.gz').read_bytes()).hexdigest(),wireBytes=(O/'surface-field.bin.gz').stat().st_size,solveSeconds=time.monotonic()-start);(O/'field.json').write_text(json.dumps(res,indent=2));print(res,flush=True)
