from pathlib import Path
import json,numpy as np,csv,subprocess,hashlib
from mesh_doc import *
P=Path(__file__).resolve().parent;R=P.parent;qa=R/'qa-v6';base=qa/'final-geometry-audit';orig=R/'v6-authored/imports'
EX=json.load(open(base/'extraction.json'));groups=json.load(open(qa/'final-within-visibility/visibility-detailed.json'));p=json.load(open('build-proof.json'))
assert EX['sceneSha256']==groups['geometrySceneSha256'] and EX['placementsSha256']==groups['placementSha256']
TRI=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')])
owners=EX['owners'];ma=EX['materials'];mmap={(m['model'],m['index']):i for i,m in enumerate(ma) if m['kind']=='imported'}
changed={i:q for i,q in enumerate(owners) if q.get('model') in ('ky-capsule','ky-vending','kitahashi-gate')};assert len(changed)==3
raw=np.memmap(base/'world-triangles.bin',dtype=TRI,mode='r');out=P/'verification';out.mkdir(exist_ok=True)
sel=[]
for i in range(0,len(raw),250000):
 v=raw[i:i+250000];sel.append(v[np.isin(v['owner'],list(changed))])
A=np.concatenate(sel);A.tofile(out/'before.bin');after=[];cloneMap={};extraMats={}
for oid,o in changed.items():
 mid=o['model'];f=next(x for x in p['assets'] if x['model']==mid);j,b=read(P/'export'/f['path']);X=inst(o['placement']);start=0
 for n,me,pi,q,P0,I,T,M in prims(j,b):
  mi=q['material'];label=j['materials'][mi]['name'];matid=mmap.get((mid,mi))
  if mid=='kitahashi-gate' and mi>=9:
   if (mid,mi) in extraMats:matid=extraMats[(mid,mi)]
   else:
    matid=len(ma)+len(cloneMap)
    source=1 if mi==9 else 2 if mi==10 else None;assert source
    cloneMap[matid]=mmap[(mid,source)];extraMats[(mid,mi)]=matid
  elif matid is None:
   raise RuntimeError((mid,mi))
  a=np.empty(len(T),dtype=TRI);a['xyz']=T@X[:3,:3].T+X[:3,3];a['owner']=oid;a['material']=matid;a['face']=np.arange(start,start+len(T));mat=j['materials'][mi];a['flags']={'OPAQUE':0,'MASK':1,'BLEND':2}[mat.get('alphaMode','OPAQUE')]|(4 if mat.get('doubleSided',False) else 0);after.append(a);start+=len(T)
B=np.concatenate(after);B.tofile(out/'after.bin')
def run(name):
 with (out/(name+'.log')).open('w') as f:subprocess.run([str(qa/'overlap-bvh'),str(out/(name+'.bin')),str(out/(name+'.tsv'))],stdout=f,stderr=f,check=True)
 return {(int(x['ownerA']),int(x['ownerB']),int(x['matA']),int(x['matB']),int(x['category'])):x for x in csv.DictReader((out/(name+'.tsv')).open(),delimiter='\t')}
old=run('before');new=run('after')
targets=[14,30,35,38,45,48]
rows=[]
for i in targets:
 g=groups['groups'][i];k=tuple(g[x] for x in ('ownerA','ownerB','matA','matB','category'));v=old[k];assert int(v['pairs'])==g['pairs'],(i,v['pairs'],g['pairs'])
 z=new.get(k);rows.append({'group':i,'model':g['sourceA']['model'],'materialA':g['materialA']['label'],'materialB':g['materialB']['label'],'before':int(v['pairs']),'afterOldMaterials':int(z['pairs']) if z else 0})
 print(i,rows[-1],flush=True)
def semantic(k):
 a,b,x,y,z=k;x=cloneMap.get(x,x);y=cloneMap.get(y,y);return (a,b,min(x,y),max(x,y),z)
newExact=[]
for k,v in new.items():
 if k[-1]==0 and semantic(k) not in old:newExact.append({'key':list(k),'semantic':list(semantic(k)),'pairs':int(v['pairs']),'area':float(v['sumOverlapM2'])})
gateOwner=next(i for i,q in changed.items() if q['model']=='kitahashi-gate')
cloneGroups={k:v for k,v in new.items() if k[-1]==0 and k[0]==gateOwner and (k[2] in cloneMap or k[3] in cloneMap)}
single=[k for k in cloneGroups if k[2] in cloneMap and k[3] in cloneMap]
print('cloneMap',cloneMap,'exact clone groups',[(list(k),v['pairs']) for k,v in cloneGroups.items()],'new exact',newExact)
# Actual QA continuous pair certification. Both localized single-sided gate
# face groups use the same actual reachable eye set; no browser needed.
keys=out/'gate-keys.tsv';keys.write_text(''.join(' '.join(map(str,k))+'\n' for k in single))
if single:
 with (out/'gate-visibility.log').open('w') as f:subprocess.run([str(qa/'overlap-visibility'),str(out/'after.bin'),str(out/'gate-visibility.tsv'),str(base/'walk-eyes.bin'),str(base/'walk-eyes.solids.bin'),'2200',str(keys)],stdout=f,stderr=f,check=True)
 cert=list(csv.DictReader((out/'gate-visibility.tsv').open(),delimiter='\t'))
else:cert=[]
gate_ok=bool(cert) and sum(int(q['pairsSeen']) for q in cert)==60 and all(q['classification']=='CONTINUOUS_BOX_OR_CULL_PROOF' and q['pairsSeen']==q['continuousBoxOrCull'] for q in cert)
print('actual gate continuous',gate_ok,[(x['pairsSeen'],x['continuousBoxOrCull'],x['classification']) for x in cert])
ok=all(r['afterOldMaterials']==0 for r in rows) and not newExact and gate_ok and len(cloneGroups)==len(single)
result={'status':'PASS' if ok else 'FAIL_REMAINING','actualGeometrySubsetOnly':True,'groups':rows,'gateContinuous':gate_ok,'gateCertificates':cert,'newExactSemanticGroups':newExact,'cloneMaterialMap':cloneMap,'trianglesBefore':len(A),'trianglesAfter':len(B),'qaBinarySHA256':hashlib.sha256((qa/'overlap-bvh').read_bytes()).hexdigest(),'visibilityBinarySHA256':hashlib.sha256((qa/'overlap-visibility').read_bytes()).hexdigest()}
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
if not ok:raise SystemExit(1)
