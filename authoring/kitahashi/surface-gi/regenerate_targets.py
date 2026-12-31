"""Generate fresh V5 optional surface targets from the final authored lock.
The inherited V4 mask/indices/old Hoshino refinement receipt are historical,
not a current asset approval. No stale GI or source vertex data is imported.
"""
from pathlib import Path
import argparse,json,hashlib
from surface_receivers import decode
from geometry_lock import optical_lock

def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('out',type=Path);p.add_argument('--budget',type=int,default=650000);a=p.parse_args();D=a.authored.resolve();doc=json.loads((D/'imports/placements.json').read_text());model={m['id']:m for m in doc['models']};selected=['aki-hinata','aki-hoshino','aki-kikuya','arch-chuo','arch-kyoto-gate'];assert set(selected)<=set(model);raw={m:model[m]['url']for m in selected};exclude={'aki-hoshino':['Scanned grey roofing ceramic surface'],'aki-kikuya':['Scanned grey roofing ceramic surface'],'arch-chuo':['Y2004 tile','Indigo porcelain teacups','Smoked porcelain teacups','Iron kettle','Peabody two-panel Satsuma stoneware; glazed']};details={};actual={}
 for k,url in raw.items():
  f=D/'imports'/url;j,b=decode(f);names={m.get('name','') for m in j.get('materials',[])};actual[k]=[q for q in exclude.get(k,[])if q in names];details[k]={'sourceSha256':hashlib.sha256(f.read_bytes()).hexdigest(),'instanceIndices':[i for i,r in enumerate(doc['instances'])if r['model']==k],'sourceMaterialNames':sorted(names),'sourceKnownExcludedMaterials':actual[k]};assert details[k]['instanceIndices']
 d={'description':'Current exact V5 authored source, fresh physical surface GI selection; inherited V4 results prohibited. Prioritize Aki street3 + merchant and Kyoto gate; new north rest SH.', 'models':selected,'excludeMaterialsByModel':actual,'receiverBudget':a.budget,'maxRecommendedWorldEdge':.55,'heldoutMax':256,'sourceTargetReceipt':details,'canonicalAuthoredLock':optical_lock(D)['canonicalGeometry']};a.out.write_text(json.dumps(d,ensure_ascii=False,indent=1));print('Fresh target source receipt lock',d['canonicalAuthoredLock'],[(k,v['instanceIndices'],v['sourceSha256'][:12])for k,v in details.items()])
if __name__=='__main__':main()
