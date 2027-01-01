"""Ray-free actual welded receiver budget on copied target GLBs, one model at a time."""
from pathlib import Path
import argparse,json,resource
import numpy as np
import surface_receivers as S

def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('refined',type=Path);p.add_argument('target',type=Path);p.add_argument('out',type=Path);a=p.parse_args();doc=json.loads((a.authored/'imports/placements.json').read_text());models={v['id']:v for v in doc['models']};target=json.loads(a.target.read_text());R=[];peak=0
 for idx,o in S.select(doc,target):
  n=o['model'];loc=a.refined/models[n]['url'];j,b=S.decode(loc if loc.is_file()else a.authored/'imports'/models[n]['url']);keys=[];acc={'verts':0,'draws':0,'long':0};M=S.trs(o);maxE=0
  def walk(i,par):
   nd=j['nodes'][i];X=par@S.trs(nd)
   if 'mesh'in nd:
    for p in j['meshes'][nd['mesh']]['primitives']:
     mat=j['materials'][p['material']]if 'material'in p else {};at=p['attributes'];
     if mat.get('alphaMode','OPAQUE')!='OPAQUE' or 'KHR_materials_unlit'in mat.get('extensions',{}) or mat.get('name','')in target.get('excludeMaterialsByModel',{}).get(n,[]):continue
     P=S.av(j,b,at['POSITION']);ids=S.triangle_indices(j,b,p);X3=X[:3,:3];W=P@X3.T+X[:3,3];N=S.av(j,b,at['NORMAL'])if 'NORMAL'in at else np.zeros_like(P)
     if 'NORMAL'not in at:
      gn=np.cross(P[ids[:,1]]-P[ids[:,0]],P[ids[:,2]]-P[ids[:,0]])
      for k in range(3):np.add.at(N,ids[:,k],gn)
     norm=S.normalise(N@np.linalg.inv(X3));valid=np.unique(ids);valid=valid[np.linalg.norm(norm[valid],axis=1)>.97];xyz=np.rint(W[valid]/5e-5).astype('i8');ns=np.rint(norm[valid]/1e-4).astype('i8');keys.append(np.hstack([xyz,ns]));
     if mat.get('doubleSided',False):keys.append(np.hstack([xyz,-ns]));
     acc['verts']+=len(P);acc['draws']+=1
   for c in nd.get('children',[]):walk(c,X)
  for k in j['scenes'][j.get('scene',0)]['nodes']:walk(k,M)
  if keys:
   K=np.vstack(keys);U=np.unique(K,axis=0);r={'model':n,'instance':idx,'vertices':acc['verts'],'uniqueSides':len(U),'beforeWeldSides':len(K),'draws':acc['draws']};R.append(r);print(r,flush=True)
  del keys,j,b
 nr=sum(r['uniqueSides']for r in R);Nv=sum(r['vertices']for r in R);out={'fixture':'actual provisional target5 copied refined files; no rays','targets':R,'totalVertices':Nv,'totalUniqueSides':nr,'atlasRawBytesUnpadded':Nv*16,'pathsAt48SPP':nr*48,'pathsAt64SPP':nr*64,'maxReceiverBudget':target['receiverBudget'],'budgetPass':nr<=target['receiverBudget'],'peakRSSMiB':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)};a.out.write_text(json.dumps(out,indent=1));print({k:v for k,v in out.items() if k!='targets'});assert out['budgetPass']
if __name__=='__main__':main()
