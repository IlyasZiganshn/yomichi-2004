"""Reproduce light for Aki rail-court in an independent output folder. Requires frozen scene and the exact source hash; never edits the source site.
Actual runtime QA still required. Usage .../author_court.py BUILD OUT expected-soup-sha256 [--jobs 5] [--camera]."""
from pathlib import Path
import subprocess,os,sys,hashlib,argparse,gzip,json,shutil
p=argparse.ArgumentParser(description=__doc__);p.add_argument('build',type=Path);p.add_argument('out',type=Path);p.add_argument('expected');p.add_argument('--jobs',type=int,default=5);p.add_argument('--district',action='store_true');p.add_argument('--lane',action='store_true');p.add_argument('--camera',action='store_true');args=p.parse_args();args.lane|=args.district;T=Path(__file__).resolve().parent; B=args.build.resolve(); O=args.out.resolve();O.mkdir(parents=True,exist_ok=True);P=O/'packed';P.mkdir(exist_ok=True);M=O/'materials';E=dict(os.environ,YOMI_REFERENCE_MAPS=str(M))
def hashes(paths):return {str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
inputs=[B/'bake-input.f32',B/'optics.bin',B/'bake-input.f32.alpha-uv.f32',B/'bake-input.f32.alpha.u8',B/'scene.bin.gz',B/'world.json',T/'day-sky.bin']
w=json.loads((B/'world.json').read_text());saved=hashes(inputs);assert saved['bake-input.f32']==args.expected==w['sourceSha'], 'refusing nonmatching scene hash'
N=str(max(1,min(16,args.jobs)));L=O/'light.f32'
def run(args,log=None,env=None):
 r=subprocess.run([str(x)for x in args],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);print(r.stdout.strip(),flush=True)
 if log:(O/log).write_text(r.stdout)
 r.check_returncode()
def stage(mode,*tail,log=None,env=None):run([T/'transport',mode,B/'bake-input.f32',B/'optics.bin',T/'day-sky.bin',*tail],log,env or E)
run([sys.executable,T/'pack_reference.py',B,M]);stage('bake',L,96,4,N,log='bake.json',env=dict(os.environ))
stage('probes',O/'probe.f32',L,T/('probe-points-district.txt' if args.district else 'probe-points-lane.txt' if args.lane else 'probe-points-court.txt'),128,64,8,N,log='probe-result.json');run([sys.executable,T/'pack_probes.py',O/'probe.f32',T/('probe-points-district.txt' if args.district else 'probe-points-lane.txt' if args.lane else 'probe-points-court.txt'),P])
stage('probes',O/'glossy.f32',L,T/('glossy-points-district.txt' if args.district else 'glossy-points-lane.txt' if args.lane else 'glossy-points.txt'),128,64,8,N,log='rough.json');run([sys.executable,T/'split_sum.py',O/'glossy.f32',P], 'rough-integral.txt')
stage('ground',O/'ground-sun.raw',640 if args.lane else 512,1536,12,N,log='ground.json',env=dict(E,**({'YOMI_SUN_DISTRICT':'1'} if args.district else {'YOMI_SUN_LANE':'1'} if args.lane else {'YOMI_SUN_COURT':'1'})))
with (O/'ground-sun.raw').open('rb')as src,(P/'ground-sun.bin.gz').open('wb')as df:
 with gzip.GzipFile(fileobj=df,mode='wb',compresslevel=6,mtime=0,filename='')as dst:shutil.copyfileobj(src,dst)
assert hashes(inputs)==saved,'source changed during build'
sumout=hashes([L,O/'light.f32.leafback.f32',*sorted(P.iterdir())]);(O/'build-report.json').write_text(json.dumps(dict(scene=saved,generated=sumout,triangles=w['tris'],skyGain=.24694190344,samples=96,bounces=4,sharpProbes=32 if args.district else 29 if args.lane else 20,roughProbes=51 if args.district else 43 if args.lane else 34,groundResolution=[640,1536,4] if args.lane else [512,1536,2],hardwareCertification=False),indent=2))
if args.camera:
 stage('camera',O/'court.pfm',640,360,32,4,N,.12,1.605,-27.4,.159904886457,1.669954238835,-28.39709003951,66,log='camera-court.json')
 run([sys.executable,T/'develop.py',O/'court.pfm',O/'court.png','--curve','daylight','--ev','.03984'])
