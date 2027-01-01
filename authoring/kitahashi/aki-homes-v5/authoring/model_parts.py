from pathlib import Path
import json,mmap,struct,sys,os,re
import numpy as np
B=Path(os.environ.get('YOMI_ARCH_SOURCE','/tmp/yomi-arch-rebuild'));sys.path.insert(0,str(B))
from modelio import GLB,bounds,rmat
class MGLB(GLB):
 def __init__(self,p):
  with Path(p).open('rb')as f:self.mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
  n=struct.unpack_from('<I',self.mm,12)[0];self.j=json.loads(self.mm[20:20+n]);self.blob=memoryview(self.mm)[28+n:];self.cache={};self.imcache={}
if __name__=='__main__':
 for f in sys.argv[1:]:
  src=Path(f);g=MGLB(src);pr=[]
  for q in g.meshes():
   a,b=bounds([q]);pr.append({'name':q['name'].split('/')[-1],'material':g.j['materials'][q['m']]['name'],'triangles':len(q['I']),'min':a.round(3).tolist(),'max':b.round(3).tolist()})
  (src.parent.parent/(src.stem+'-bounds.json')).write_text(json.dumps(pr,ensure_ascii=False));print(src.stem,len(pr))
