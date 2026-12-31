"""Exact V5 world-space road source contract shared by runtime and native BVH.
Optional on old authored dist; mandatory if any measured overlay files present.
Only the measured old pavement (tile1 up-facing y<.6) is changed, never glTF
road assets using own authored shapes/materials. Source hashes enter input lock.
"""
from pathlib import Path
import hashlib,json,struct,io,shutil
from PIL import Image
SHADER_SHA='3f7975e935efc7e0ae4f11a111ccbd3bf430e0ec47f8f7dc132e075b19fd31c1'
MAPS=['surface0-color.webp','surface1-color.webp','surface0-nrough.webp','surface1-nrough.webp','civil-field.webp']

def source_receipt(dist):
 d=Path(dist);root=d/'materials'/'road';shader=d/'day-road.mjs';q=root/'NATIVE-CONTRACT.json';have=shader.exists()or any((root/m).exists()for m in MAPS)
 if not have:return None
 assert shader.is_file()and all((root/m).is_file()for m in MAPS) and q.is_file(),'Incomplete authored measured-road overlay; install exact V5 source maps before optical lock'
 assert hashlib.sha256(shader.read_bytes()).hexdigest()==SHADER_SHA,'Renderer road function changed; native BSDF contract must be deliberately updated'
 raw={'shaderSHA256':SHADER_SHA,'mapSHA256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest()for name in MAPS},'mapDims':[1024,1024],'encoding':'road-optical YRD5 full RGBA8; sRGB decoded before bilinear for colour; normal/rough/civil linear; world p.xz and shader utility-patch transforms; LOD0 physical .012m seam floor for offline rays'};assert json.loads(q.read_text())==raw,'Measured-road lock differs from source receipt';return raw

def stage(dist,source):
 d=Path(dist);source=Path(source);shader=source/'day-road.mjs';assert hashlib.sha256(shader.read_bytes()).hexdigest()==SHADER_SHA;root=d/'materials/road';root.mkdir(exist_ok=True,parents=True);shutil.copyfile(shader,d/'day-road.mjs');M=source/'pack';
 for name in MAPS+['MATERIAL-SOURCES.json']:shutil.copyfile(M/name,root/name)
 raw={'shaderSHA256':SHADER_SHA,'mapSHA256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest()for name in MAPS},'mapDims':[1024,1024],'encoding':'road-optical YRD5 full RGBA8; sRGB decoded before bilinear for colour; normal/rough/civil linear; world p.xz and shader utility-patch transforms; LOD0 physical .012m seam floor for offline rays'};(root/'NATIVE-CONTRACT.json').write_text(json.dumps(raw,separators=(',',':')));return source_receipt(d)

def pack(dist,out,hashed):
 r=source_receipt(dist);dist=Path(dist);out=Path(out);target=out/'road-optical.bin'
 if not r:
  assert not target.exists(),'Stale road optical sidecar without authored source maps';return None
 hashed(dist/'day-road.mjs');hashed(dist/'materials/road/NATIVE-CONTRACT.json');root=dist/'materials/road';
 with target.open('wb')as f:
  f.write(struct.pack('<4I',0x35524459,1024,1024,len(MAPS)))
  for name in MAPS:
   im=Image.open(io.BytesIO(hashed(root/name))).convert('RGBA');assert im.size==(1024,1024);f.write(im.tobytes())
 r['nativeWireSHA256']=hashlib.sha256(target.read_bytes()).hexdigest();return r

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(stage(a.dist,a.source),indent=1))
