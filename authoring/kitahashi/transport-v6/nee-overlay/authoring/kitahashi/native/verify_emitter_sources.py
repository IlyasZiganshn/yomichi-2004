"""Independent current raw geometry/material area proof for actual mode lamps.
Read-only, no BVH, no ray trace, not a source brightness simulation."""
from pathlib import Path
import argparse,json,sys
import numpy as np
from lighting_profile import emissive_overrides,verify_emissive_override,source_receipt
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'surface-gi'))
import surface_receivers as S
def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('profile_dir',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();D=a.authored;P=a.profile_dir;q=source_receipt(P);ov=emissive_overrides(P)
 doc=json.loads((D/'imports/placements.json').read_text());rows={m['id']:m for m in doc['models']};out=[]
 for (model,label),r in ov.items():
  j,b=S.decode(D/'imports'/rows[model]['url']);found=[(i,m)for i,m in enumerate(j['materials'])if m.get('name')==label];assert len(found)==1
  mi,m=found[0];verify_emissive_override(model,m,r)
  actual=[];cts=[];ii=[]
  for i,inst in enumerate(doc['instances']):
   if inst['model']!=model:continue
   area=0.;count=0
   def node(k,M):
    nonlocal area,count
    n=j['nodes'][k];X=M@S.trs(n)
    if 'mesh'in n:
     for z in j['meshes'][n['mesh']]['primitives']:
      if z.get('material')!=mi:continue
      v=S.av(j,b,z['attributes']['POSITION']).astype(float)@X[:3,:3].T+X[:3,3];I=S.triangle_indices(j,b,z);T=v[I]
      area+=float(np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1).sum()*.5);count+=len(I)
    for c in n.get('children',[]):node(c,X)
   for k in j['scenes'][j.get('scene',0)]['nodes']:node(k,S.trs(inst))
   actual.append(area);cts.append(count);ii.append(i)
  assert actual
  if 'sourceAreaM2PerInstance'in r:assert len(actual)==len(r['sourceAreaM2PerInstance']) and np.allclose(actual,r['sourceAreaM2PerInstance'],rtol=.002,atol=.0001),(model,label,actual,r['sourceAreaM2PerInstance'])
  if 'sourceEmitterTrianglesPerInstance'in r:assert cts==r['sourceEmitterTrianglesPerInstance'],(model,label,cts,r['sourceEmitterTrianglesPerInstance'])
  out.append({'modelId':model,'materialName':label,'instanceIndices':ii,'actualAreaM2PerInstance':actual,'actualTrianglesPerInstance':cts,'emissionRGB':r['emissionRGB'],'sourceMaterialSHA256':r['sourceMaterialSHA256']})
 report={'profile':q,'effectiveEmitterTriangles':sum(sum(r['actualTrianglesPerInstance'])for r in out if max(r['emissionRGB'])>0),'actualEmitterAreaM2':sum(sum(r['actualAreaM2PerInstance'])for r in out if max(r['emissionRGB'])>0),'sourceMaterials':out}
 print('Mode',q['kind'],len(out),'exact material rows',report['effectiveEmitterTriangles'],'actual operating emitter triangles',report['actualEmitterAreaM2'],'m2')
 if a.out:a.out.write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
