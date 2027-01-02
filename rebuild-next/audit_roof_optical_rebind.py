#!/usr/bin/env python3
"""Only rebind arch-house2 glass registry to the original-roof candidate
after proving all registered pane material, topology, and accessor bytes
are unchanged. Full registry remains immutable in public source."""
import argparse,gzip,hashlib,json,struct
from pathlib import Path
H=lambda a:hashlib.sha256(a).hexdigest()
def decode(path):
 raw=gzip.decompress(path.read_bytes());n=struct.unpack_from('<I',raw,12)[0]
 return raw,json.loads(raw[20:20+n]),raw[28+n:]
def audit(site,replacement):
 raw,a,ab=decode(site/'imports/architecture/house2-r16.glb.gz');new,b,bb=decode(replacement)
 reg=json.loads((site/'imports/glass-registry.json').read_bytes());r=reg['models']['arch-house2']
 assert H(raw)==r['sourceSha256']=='58ce7deef947d3323ba664fdcdc60b2fcb4e0267bad6d0893bbaf72f60b180f4'
 assert H(new)=='6088223e0206b169511a246db783ca9bd686e210a85fa4305ed5be210b0481f3'
 verified=[]
 for q in r['materials']:
  mi,i,j=q['materialIndex'],q['meshIndex'],q['primitiveIndex']
  mat=a['materials'][mi];pa=a['meshes'][i]['primitives'][j];pb=b['meshes'][i]['primitives'][j]
  assert mat==b['materials'][mi] and pa==pb and mat['name']==q['materialName'] and pa['material']==mi
  for k in [*pa['attributes'].values(),pa['indices']]:
   acc=a['accessors'][k];assert acc==b['accessors'][k]
   v=a['bufferViews'][acc['bufferView']];assert v==b['bufferViews'][acc['bufferView']]
   o=v.get('byteOffset',0);n=v['byteLength'];assert ab[o:o+n]==bb[o:o+n]
  verified.append({'materialIndex':mi,'meshIndex':i,'primitiveIndex':j,'sheets':len(q['sheets'])})
 old=r['sourceSha256'];r['sourceSha256']=H(new)
 return reg,{'schema':'yomichi/roof-glass-registry-rebind/1','originalGLB':old,'replacementGLB':H(new),'exactUnchangedRegisteredPrimitives':verified,'sourceRegistrySHA256':H((site/'imports/glass-registry.json').read_bytes()),'scope':'Only source digest rebinding; original registered optical panes and geometry byte-identical.'}
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('site',type=Path);q.add_argument('replacement',type=Path);q.add_argument('out',type=Path);a=q.parse_args();reg,report=audit(a.site,a.replacement)
 a.out.mkdir(parents=True,exist_ok=True);p=a.out/'glass-registry-rebound.json';p.write_text(json.dumps(reg,ensure_ascii=False,separators=(',',':'))+'\n');report['reboundSHA256']=H(p.read_bytes());(a.out/'roof-optical-rebind.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
