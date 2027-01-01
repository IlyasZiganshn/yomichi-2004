"""Guard every sequential native phase against stale/missing profile/sky and
changed packed geometry. No source rewrite, no rays. First seal after main;
subsequent phases read exact source/wire sidecar lock.
"""
from pathlib import Path
import argparse,hashlib,json,gzip,struct
import numpy as np
from lighting_profile import source_receipt,wire
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('capture',type=Path);p.add_argument('--seal',action='store_true');a=p.parse_args();D=a.authored;C=a.capture
 r=json.loads((C/'capture-report.json').read_text());j=json.loads((C/'capture-input.json').read_text());q=source_receipt(D);assert q
 b=wire(q);assert (C/'lighting-profile.bin').read_bytes()==b
 expect=dict(q,nativeWireSHA256=hashlib.sha256(b).hexdigest())
 assert j['lightingProfile']==r['lightingProfile']==expect and j['inputDigest']==r['geometryDigest']
 sky=np.frombuffer(gzip.decompress((D/'sky-angular.bin.gz').read_bytes()),'<f2').reshape(48,96,4)[:,:,:3].astype('<f4')
 assert (C/'capture-sky.bin').read_bytes()==struct.pack('<3I',0x31594b53,96,48)+sky.tobytes()
 n=j['triangles'];assert (C/'mixed.f32').stat().st_size==48*n and (C/'face-info.bin').stat().st_size==76*n
 paths=['mixed.f32','face-info.bin','optical-materials.bin','road-optical.bin','capture-sky.bin','lighting-profile.bin']
 receipt={'nativeInputDigest':j['inputDigest'],'profile':expect,'wireSHA256':{x:sha(C/x)for x in paths}}
 f=C/'native-sidecar-lock.json'
 if a.seal:assert not f.exists();f.write_text(json.dumps(receipt,indent=2))
 else:assert json.loads(f.read_text())==receipt,'Packed native input changed between sequential optical phases'
 print('Exact current profile/sky/native sidecars', 'SEALED'if a.seal else 'MATCH',j['inputDigest'][:16])
if __name__=='__main__':main()
