"""Apply validated old ABI optical arrays on a release staging copy only.
Never replace array addresses or room/rail indices; all checks precede writes.
"""
import argparse,gzip,hashlib,json,struct,shutil
from pathlib import Path
import numpy as np
from geometry_lock import optical_lock
from verify_cook import check

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);p.add_argument('capture',type=Path);p.add_argument('compat',type=Path);p.add_argument('--authored-dist',type=Path);p.add_argument('--check-only',action='store_true');q=p.parse_args();dest,cap,stage=[x.resolve()for x in (q.dist,q.capture,q.compat)];original=json.loads((cap/'optical-lock.json').read_text());rr=json.loads((cap/'capture-report.json').read_text());r=json.loads((stage/'compat-report.json').read_text());actual=optical_lock(dest)
 assert r['canonicalGeometry']==original['canonicalGeometry'] and r['nativeCaptureDigest']==rr['geometryDigest']and r['captureSkyHash']==rr['skyHash'] and r.get('lightingProfile')==rr.get('lightingProfile');assert r['DFG_Unchanged_GeometryIndependent']==sha(dest/'dc-ggx.bin.gz'), 'Geometry independent DFG unexpectedly changed'
 if actual['canonicalGeometry']!=original['canonicalGeometry']:
  assert q.authored_dist,'Wrong baked geometry or sky';print('GPU source equivalence:',check(q.authored_dist,dest,original))
 oldmeta=json.loads((dest/'probe.json').read_text());newmeta=json.loads((stage/'probe.json').read_text());assert len(oldmeta['positions'])==len(newmeta['positions'])==32 and oldmeta['positions']==newmeta['positions'];assert oldmeta['width']==newmeta['width']==128 and oldmeta['height']==newmeta['height']==64
 def raw(n):p=stage/n;assert p.is_file() and sha(p)==r['sha256'][n];return gzip.decompress(p.read_bytes())
 p=raw('probe.bin.gz');assert len(p)==32*128*64*8 and np.isfinite(np.frombuffer(p,'<f2')).all() and np.asarray(np.frombuffer(p,'<f2')).min()>=0
 a=raw('rough-ibl.bin.gz');assert len(a)==16+255*32*16*8 and struct.unpack_from('<4I',a)==(0x31474959,32,16,255)
 b=raw('rolling/rail-field.bin.gz');old=gzip.decompress((dest/'rolling/rail-field.bin.gz').read_bytes());assert struct.unpack_from('<4I',b)==(0x314c5259,64,32,40) and len(b)==len(old)==16+4*40+64*32*40*6*8 and b[:176]==old[:176], 'Rail knot identity changed'
 c=raw('rolling/rail-sun-volume.bin.gz');assert len(c)==16+701*11*13 and struct.unpack_from('<4I',c)==(0x31565259,701,11,13)
 for name in r['sha256']:assert sha(stage/name)==r['sha256'][name]
 print('Compatible: 32 sharp, 51×5 rough, 40×6 train, rail solar 701×11×13; same array IDs,',len(r['legacyProbePositionsNeedingVisualReview']),'legacy sites flagged for scene review.')
 if q.check_only:return
 for n in r['sha256']:
  p=(dest/n);t=p.with_suffix(p.suffix+'.compat-tmp');shutil.copyfile(stage/n,t);t.replace(p)
 print('Installed 5 validated legacy capture files. Repackage manifest and ZIP before public HTTPS QA.')
if __name__=='__main__':main()
