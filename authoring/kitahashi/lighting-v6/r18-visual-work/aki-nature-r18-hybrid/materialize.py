from pathlib import Path
import json,gzip,struct,hashlib,sys
O=Path('aki-nature-r18-hybrid')
for name,f in [('before','r16-b/imports/nature/nature-yamazakura-far-pruned-i6-combined.glb.gz'),('after',O/'yamazakura-i6-hybrid.glb.gz')]:
 b=gzip.decompress(Path(f).read_bytes());n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n]);B=bytearray(b[28+n:])
 for im in d['images']:
  p=im.get('extras',{}).get('yomichiFallback')
  if not p:continue
  grp=(Path('r16-b/imports/texture-fallback')/p['groupURL']).read_bytes();g=grp[p['offset']:p['offset']+p['packedBytes']];assert hashlib.sha256(g).hexdigest()==p['sha256']
  B+=b'\0'*((-len(B))%4);i=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':len(B),'byteLength':len(g)});B+=g;im.pop('uri',None);im['bufferView']=i
  im['mimeType']='image/png' if g.startswith(b'\x89PNG') else 'image/jpeg'
 d['buffers'][0]['byteLength']=len(B);J=json.dumps(d,separators=(',',':')).encode();J+=b' '*((-len(J))%4);B+=b'\0'*((-len(B))%4);raw=struct.pack('<III',0x46546c67,2,28+len(J)+len(B))+struct.pack('<II',len(J),0x4e4f534a)+J+struct.pack('<II',len(B),0x004e4942)+B;(O/(name+'.glb')).write_bytes(raw)
