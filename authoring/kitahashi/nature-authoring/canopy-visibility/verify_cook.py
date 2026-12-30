"""Verify the optical input lock saved by the native path tracer against both canonical source and packed GPU loader's real model records.
python verify_cook.py <KitahashiDir> <native-bake/optical-lock.json> <GPU-DIST> [REPORT]
No browser is needed. This is NOT a gameplay test."""
from pathlib import Path
import sys,json,gzip,hashlib
P=Path(__file__).resolve().parent;K,N,D=map(Path,sys.argv[1:4]);get=lambda f:json.loads(f.read_text());h=lambda b:hashlib.sha256(b).hexdigest()
facts=get(K/'credits/canopy-visibility.json')['models'];nat=get(N)['components']['staticGLBs'];M={m['id']:m for m in get(D/'imports/placements.json')['models']};proof={}
for a in facts:
 path=Path(a['asset']);mid=('nature-'if path.parts[0]=='nature'else'garden-')+path.stem;canonical=a['modelForNativeCaptureAndGPUCookSHA256'];row=M[mid];assert nat[mid]==canonical==h((K/'assets'/path).read_bytes())==row['adaptedSourceSha256'],mid
 if path.parts[0]=='courtyard':assert h((K/'courtyard/assets'/path).read_bytes())==canonical
 raw=(D/'imports'/row['url']).read_bytes();b=gzip.decompress(raw)if raw[:2]==b'\x1f\x8b'else raw;assert h(b)==row['sourceSha256'],mid;proof[mid]=[canonical,h(b)]
out={'method':'identical native optical input & GPU-cook input; verify cooked transport against the actual decompressed bytes independently','models':proof,'passed':True}
if len(sys.argv)>4:Path(sys.argv[4]).write_text(json.dumps(out,indent=2))
print('PASS: '+str(len(proof))+' equivalent optical/cook inputs and shipped decodes.')
