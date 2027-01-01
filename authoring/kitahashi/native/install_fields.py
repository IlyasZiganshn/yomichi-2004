"""Stage verified, scene-matching native lighting. On the GPU cook, validate original
source lineage and preserve valid GGX convolution (or build exactly what the renderer
consumes). Nothing changes until geometry and all submitted checksums pass.
"""
from pathlib import Path
import argparse,hashlib,json,gzip,shutil,sys,tempfile,subprocess
from geometry_lock import optical_lock

def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);p.add_argument('baked',type=Path);p.add_argument('--legacy',type=Path);p.add_argument('--ground',type=Path);p.add_argument('--authored-dist',type=Path);p.add_argument('--check-only',action='store_true');p.add_argument('--specular-samples',type=int,default=128);q=p.parse_args();cap=q.baked.resolve();d=q.dist.resolve();r=json.loads((cap/'capture-report.json').read_text());lock=json.loads((cap/'optical-lock.json').read_text());actual=optical_lock(d)
 if lock['canonicalGeometry']!=actual['canonicalGeometry']:
  if not q.authored_dist:raise ValueError('Different decoded input: provide --authored-dist for cooked shipping version or rebake.')
  from verify_cook import check
  print('Verified GPU cook:',check(q.authored_dist,d,lock),flush=True)
 ij=json.loads((cap/'irradiance.json').read_text());rj=json.loads((cap/'reflections.json').read_text());assert ij['positions']==rj['positions']and len(ij['positions'])==r['positions']<=252;assert ij['inputDigest']==rj['inputDigest']==r['geometryDigest'];assert len(gzip.decompress((cap/'reflections.bin.gz').read_bytes()))==r['positions']*rj['width']*rj['height']*8;files=[]
 def stage(src,dest,name,expect):
  source=src/name;assert source.is_file() and h(source)==expect,f'Wrong checksum {name}';files.append((source,dest/name))
 for n,x in r['sha256'].items():assert h(cap/n)==x,f'Bad raw capture {n}'
 if q.legacy:
  src=q.legacy.resolve();ql=json.loads((src/'legacy-field-report.json').read_text());assert ql['inputDigest']==r['geometryDigest'] and ql.get('lightingProfile')==r.get('lightingProfile');edges=json.loads((src/'receiver-seam-audit.json').read_text());assert edges['town']['newP90']<=edges['town']['oldP90']+.002,'Legacy edge regression'
  for n,x in ql['hashes'].items():stage(src,d,n,x)
 if q.ground:
  src=q.ground.resolve();qg=json.loads((src/'ground-report.json').read_text());assert qg['geometryDigest']==r['geometryDigest'] and qg['staticImportedCasters']==0 and qg.get('lightingProfile')==r.get('lightingProfile');assert not r.get('lightingProfile') or (qg.get('allLegacyReceiverVisibilityRecomputed') and qg['originallyValidAndUnchanged']==0);stage(src,d/'imports','ground-receivers.bin.gz',qg['sha256'])
 engine=Path(__file__).resolve().parents[1]/'engine'/'install_transport.py';ds=d/'imports';existing=json.loads((ds/'irradiance.json').read_text()) if (ds/'irradiance.json').exists() else {};rad=existing.get('radiance',{});src=rad.get('sourceSha256');already=src==r['sha256']['reflections.bin.gz']and existing.get('positions')==ij['positions'] and existing.get('sh9')==ij['sh9'] and (ds/rad.get('bin','---')).is_file() and h(ds/rad['bin'])==rad.get('sha256') and rad.get('samplesPerRoughTexel',0)>=q.specular_samples
 print('Validated raw',r['primaryPaths'],'primary paths,',len(files),'legacy/ground files. Existing cooked GGX:',already)
 if q.check_only:return
 with tempfile.TemporaryDirectory(prefix='yomichi-native-integration-') as temp:
  if (d/'town-field.mjs').exists():
   if not already:
    t=Path(temp);subprocess.run([sys.executable,engine,cap,t,'--samples',str(q.specular_samples)],check=True);src=t/'imports';gg=json.loads((src/'irradiance.json').read_text());assert gg['radiance']['sourceSha256']==r['sha256']['reflections.bin.gz'];stage(src,ds,gg['radiance']['bin'],gg['radiance']['sha256']);stage(src,ds,'irradiance.json',h(src/'irradiance.json'))
  else:
   for n,x in r['sha256'].items():stage(cap,ds,n,x)
  for source,dest in files:
   t=dest.with_suffix(dest.suffix+'.transport-tmp');shutil.copyfile(source,t);t.replace(dest)
 print('Staged',len(files),'verified runtime files on',actual['canonicalGeometry'])
if __name__=='__main__':main()
