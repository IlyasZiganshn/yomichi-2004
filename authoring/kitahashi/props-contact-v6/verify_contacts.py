"""Run the actual QA C++ coplanarity gate on the exact R2 target owners +
local neighbours of the repositioned planter, replacing only authored props.
This is targeted geometry evidence, not full-world visibility/browser QA."""
import json,numpy as np,hashlib,subprocess,csv,os
from pathlib import Path
from mesh_doc import read,prims,inst,cross
P=Path(__file__).resolve().parent;ROOT=P.parent;R=ROOT/'v6-r2-geometry/imports';BASE=ROOT/'architecture-v6/verification/r2-audit'
TRI=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')])
assert TRI.itemsize==52
d=json.load(open(ROOT/'qa-v6/r2-visibility/visibility-detailed.json'));ex=json.load(open(BASE/'extraction.json'));p=json.load(open(P/'contact-proof.json'));placements=json.load(open(R/'placements.json'))
assert d['geometrySceneSha256']==ex['sceneSha256'] and d['placementSha256']==ex['placementsSha256']==p['sourcePlacementSHA256']
owners=ex['owners'];mats=ex['materials'];midid={(m['model'],m['index']):i for i,m in enumerate(mats) if m['kind']=='imported'};models={m['id']:m['url'] for m in placements['models']}
ids=[1,3,5,6,12,13,15,21,38,39,42,49,51,52,53,56,93,*range(96,104),122,124]
changedModels={a['model'] for a in p['assets'] if a['model'] not in ('nature-planter','nature-potted-broadleaf')}
oldVariants={266:('nature-planter','nature/planter-ground-contact.glb',p['instanceChanges'][0]['new']),267:('nature-potted-broadleaf','nature/potted-broadleaf-ground-contact.glb',p['instanceChanges'][1]['new'])}
changed={i:q for i,q in enumerate(owners) if q.get('model') in changedModels or q.get('instance') in oldVariants}
target={g[k] for i in ids for g in [d['groups'][i]] for k in ('ownerA','ownerB')}|set(changed)
raw=np.memmap(BASE/'world-triangles.bin',dtype=TRI,mode='r');assert len(raw)==ex['triangleCount']
out=P/'verification';out.mkdir(exist_ok=True)
before=[];after=[];neighborOwners=set()
for k in range(0,len(raw),200000):
 t=raw[k:k+200000];geo=t['xyz'];included=np.isin(t['owner'],list(target))
 neighbor=(geo[:,:,0].max(1)>36.9)&(geo[:,:,0].min(1)<38.5)&(geo[:,:,2].max(1)>26.05)&(geo[:,:,2].min(1)<27.15)&(geo[:,:,1].max(1)>.06)&(geo[:,:,1].min(1)<.9)
 neighborOwners.update(int(x) for x in np.unique(t['owner'][neighbor]))
 selected=t[included|neighbor];before.append(selected);after.append(selected[~np.isin(selected['owner'],list(changed))])
B=np.concatenate(before);A0=np.concatenate(after);del before,after
A=[A0]
for oid,o in changed.items():
 mid=o['model'];idx=o['instance'];q=o['placement'];file=P/'export'/models[mid]
 if idx in oldVariants:mid,fileRel,q=oldVariants[idx];file=P/'export'/fileRel
 j,b=read(file);X=inst(q);ff=0
 for n,me,pi,p0,Ps,I,T,M in prims(j,b):
  mi=p0.get('material',-1);matid=midid[(mid,mi)];a=np.empty(len(T),dtype=TRI);a['xyz']=T@X[:3,:3].T+X[:3,3];a['owner']=oid;a['material']=matid;a['face']=np.arange(ff,ff+len(T));m=j['materials'][mi];a['flags']={'OPAQUE':0,'MASK':1,'BLEND':2}[m.get('alphaMode','OPAQUE')]|(4 if m.get('doubleSided',False) else 0);ff+=len(T);A.append(a)
A=np.concatenate(A);B.tofile(out/'before.bin');A.tofile(out/'after.bin')
print('target owners',len(target),'changed owners',len(changed),'neighbour owners',len(neighborOwners),'before/after triangles',len(B),len(A),flush=True)
del A,B
def run(name):
 cmd=[str(ROOT/'qa-v6/overlap-bvh'),str(out/(name+'.bin')),str(out/(name+'.tsv'))]
 with (out/(name+'.log')).open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=f)
 rows=list(csv.DictReader((out/(name+'.tsv')).open(),delimiter='\t'))
 return {(int(x['ownerA']),int(x['ownerB']),int(x['matA']),int(x['matB']),int(x['category'])):x for x in rows}
old=run('before');new=run('after')
def key(g):return tuple(g[k] for k in ('ownerA','ownerB','matA','matB','category'))
resolved=[];unresolved=[]
for i in ids:
 g=d['groups'][i];k=key(g);a=old.get(k);b=new.get(k)
 assert a is not None,(i,k,'missing in exact baseline')
 assert int(a['pairs'])==g['pairs'],(i,a['pairs'],g['pairs'],'baseline QA mismatch')
 row={'groupIndex':i,'ownerA':g['sourceA']['label'],'ownerB':g['sourceB']['label'],'classBefore':g['classification'],'pairsBefore':int(a['pairs']),'pairsAfter':int(b['pairs']) if b else 0,'areaBeforeM2':float(a['sumOverlapM2']),'areaAfterM2':float(b['sumOverlapM2']) if b else 0.}
 (unresolved if b else resolved).append(row)
 print('group',i,row['pairsBefore'],'->',row['pairsAfter'],row['ownerA'],'|',row['ownerB'],flush=True)
# No new hard exact group involving any altered prop in target/local-neighbour
# subset. Report rather than conceal if a source topology had latent defects.
newExact=[]
for k,v in new.items():
 if k[-1]!=0 or not(set(k[:2])&set(changed)):continue
 if k not in old:
  newExact.append({'key':list(k),'owners':[owners[k[0]]['label'],owners[k[1]]['label']],'pairs':int(v['pairs']),'areaM2':float(v['sumOverlapM2'])})
result={'status':'PASS' if not unresolved and not newExact else 'FAIL_REMAINING','baselineExactR2Groups':len(ids),'resolved':resolved,'unresolved':unresolved,'newExactGroups':newExact,'subsetOnly':True,'targetOwners':len(target),'changedOwners':len(changed),'nearPlanterOwners':len(neighborOwners),'qaBinarySHA256':hashlib.sha256((ROOT/'qa-v6/overlap-bvh').read_bytes()).hexdigest()}
(out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('resolved',len(resolved),'unresolved',len(unresolved),'new exact',len(newExact),flush=True)
if unresolved or newExact:raise SystemExit(1)
