"""Apply the V4 narrow-pavement tree, preserving its actual root and original source materials. Raw, pre-optics/cook stage only."""
from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,j:p.write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')))
def apply(root):
 f=json.loads((R/'fit.json').read_text());P=root/'imports/placements.json';W=root/'world.json';m=json.loads(P.read_text());w=json.loads(W.read_text());assert not m.get('textureStorage'),'Apply to authored geometry before native/GPU cooking';ids={x['id']:x['url']for x in m['models']};assert 'aki-kikuya'in ids and sha(root/'imports'/ids['nature-ginkgo'])==f['ginkgoSha256'];old={'model':'nature-buna','position':[-2.83,.027,-4.2],'yaw':1.65,'scale':[.3909,.3833,.3909],'landmark':f['beforeLandmark']};new={'model':'nature-ginkgo','position':f['newPosition'],'quaternion':f['newQuaternion'],'scale':1,'landmark':f['newLandmark']};ii=[i for i,a in enumerate(m['instances'])if a in [old,new]];ss=[i for i,a in enumerate(w['solids'])if a in [f['oldSolid'],f['newSolid']]];assert len(ii)==len(ss)==1,'Only change the exact old tree and collider';records={}
 for p,o,arr,i,row in [(P,m,m['instances'],ii[0],new),(W,w,w['solids'],ss[0],f['newSolid'])]:
  before=sha(p);change=arr[i]!=row;arr[i]=row
  if change:write(p,o)
  records[p.name]={'before':before,'after':sha(p),'changed':int(change)}
 print(json.dumps(records));return records
if __name__=='__main__':apply(Path(sys.argv[1]))
