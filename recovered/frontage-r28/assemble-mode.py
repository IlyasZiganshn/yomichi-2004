import sys,json,hashlib,concurrent.futures
from urllib.request import urlopen
from pathlib import Path
R=Path('r28-architecture');D=Path('r28-bake');m=sys.argv[1];ref=sys.argv[2];assert len(ref)==40 and m in ['day','evening','night']
root=R/(''if m=='day'else m);base='https://raw.githubusercontent.com/IlyasZiganshn/yomichi-2004/'+ref+'/'
def get(p):return urlopen(base+p,timeout=60).read()
def sha(b):return hashlib.sha256(b).hexdigest()
pr=f'recovery-proof/r28-{m}/';q=json.loads(get(pr+'mode-delta.json'));assert q['base']=='cd5950a95268c269bfa25776fed371cac3ecbacd' and q['mode']==m
out=D/('durable-proof-'+m);out.mkdir(exist_ok=True)
def asset(x):
 b=get(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'];(R/x['path']).write_bytes(b)
def proof(n):
 b=get(pr+n);(out/n).write_bytes(b)
 if n in [m+'-install.json',m+'-installed.json','night-sky-rebind.json']:(D/n).write_bytes(b)
with concurrent.futures.ThreadPoolExecutor(8)as e:
 fs=[e.submit(asset,x)for x in q['files']]+[e.submit(proof,n)for n in [m+'-installed.json',m+'-install.json','capture-input.json','capture-report.json','points-receipt.json','probe-install-manifest.json','chart-reconstruction-receipt.json','independent-evidence.json','seam-receipt.json']+(['night-sky-rebind.json']if m=='night'else[])]
 for f in fs:f.result()
c=json.load(open(out/'capture-input.json'));pts=json.load(open(out/'points-receipt.json'));i=json.load(open(out/(m+'-installed.json')));assert c['triangles']==4467831 and len(pts['positions'])==236 and not pts['relocations'];assert c['inputDigest']==q['inputDigest']==i['newPhysicalInputDigest'];assert sha((root/'imports/irradiance.json').read_bytes())==i['installedIrradianceSha'] and sha((root/'imports/contact-atlas.json').read_bytes())==i['contactAtlasSha']
(out/'mode-delta.json').write_text(json.dumps(q,indent=2));(D/(m+'-COMMIT.txt')).write_text(ref+'\n');print(m,ref,c['inputDigest'],i['validTexels'],flush=True)
