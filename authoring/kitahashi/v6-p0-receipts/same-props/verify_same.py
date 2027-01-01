import json,numpy as np,sys,csv,subprocess,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parent;sys.path.insert(0,str(R/'props-within-v6'))
from mesh_doc import read,prims,inst,cross,acc
from examine_pairs import pair_scan
from build_same import SOURCES,PLACEMENTS
proof=json.load(open(P/'build-proof.json'));qa=R/'qa-v6';substantial=json.load(open(qa/'same-material-audit/substantial-direct.json'));ex=json.load(open(qa/'final-geometry-audit/extraction.json'))
TRI=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);out=P/'verification';out.mkdir(exist_ok=True)
before=[];after=[];checks=[]
for a in proof['assets']:
 mid=a['model'];src=SOURCES[mid][0];dst=P/'export'/a['path'];X=inst(PLACEMENTS[mid]);owner=next(i for i,x in enumerate(ex['owners']) if x.get('model')==mid);mids={m['index']:i for i,m in enumerate(ex['materials']) if m.get('model')==mid}
 j,b=read(src);j2,b2=read(dst);assert j['materials']==j2['materials'] and j['images']==j2['images'] and j['textures']==j2['textures'] and bytes(b)==bytes(b2[:len(b)])
 old=list(prims(j,b));new=list(prims(j2,b2));pi=a['primitive'];T=old[pi][6];t2=new[pi][6];fr=new[-1][6]
 mapping=a['retainedFaceIDs'];assert len(t2)==len(mapping) and len(fr)==len(a['fragmentOriginFaces'])
 # Exact original coordinates for every retained triangle.
 assert np.array_equal(t2,T[mapping])
 auth=np.array([t2[mapping.index(i)] for i in a['authorityFaces']]);back0=[t2[k] for k,i in enumerate(mapping) if i in a['backingFaces']];back1=[t for t,i in zip(fr,a['fragmentOriginFaces']) if i in a['backingFaces']];back=np.array(back0+back1)
 A=(auth@X[:3,:3].T+X[:3,3]).astype('f4');B=(back@X[:3,:3].T+X[:3,3]).astype('f4')
 remain=[r for r in pair_scan(A,B) if r['exact']];assert not remain,(mid,len(remain))
 pairs={tuple(sorted((x['authorityFace'],x['backingFace']))) for x in a['sourcePairsExact']}
 qaPairs=[]
 for r in substantial['allSubstantial']:
  if r['ownerA'].get('model')!=mid:continue
  i,jj=r['sourceFaceA'],r['sourceFaceB']
  if mid=='ky-vending':i-=2616;jj-=2616
  qaPairs.append(tuple(sorted((i,jj))))
 assert all(p in pairs for p in qaPairs),(mid,qaPairs,pairs)
 # Whole model geometry with actual QA owner/material IDs. Other triangles
 # retain exact position; fragment source origins recorded for reproducibility.
 for pp,container,doc in [(old,before,j),(new,after,j2)]:
  ff=0
  for n,me,pi2,p,P0,I,T0,M in pp:
   m=p['material'];mat0=doc['materials'][m];t=np.empty(len(T0),dtype=TRI);t['xyz']=T0@X[:3,:3].T+X[:3,3];t['owner']=owner;t['material']=mids[m];t['face']=np.arange(ff,ff+len(T0));t['flags']={'OPAQUE':0,'MASK':1,'BLEND':2}[mat0.get('alphaMode','OPAQUE')]|(4 if mat0.get('doubleSided',False) else 0);ff+=len(T0);container.append(t)
 # Fragment shape/UV valid. Old untouched existing source micro flags not
 # represented as repaired; the new real geometry must introduce none.
 N,ar=cross(fr);assert ar.min()>1e-10
 fq=new[-1][3];uv=acc(j2,b2,fq['attributes']['TEXCOORD_0']);ix=new[-1][5];u=uv[ix];x=u[:,1]-u[:,0];y=u[:,2]-u[:,0];uvarea=abs(x[:,0]*y[:,1]-x[:,1]*y[:,0])*.5
 assert uvarea.min()>1e-12
 checks.append({'model':mid,'actualSubstantialDirectPairsBefore':len(qaPairs),'allSourcePhysicalPairExactBefore':a['sourcePairCountExact'],'allSourcePhysicalPairExactAfter':len(remain),'actualDirectPairIDs':qaPairs,'retainedOriginalTrianglesBitIdentical':True,'materialTexturesOriginalBinaryPrefixIdentical':True,'minNewFragmentAreaM2':float(ar.min()),'minNewUVArea':float(uvarea.min())});print(checks[-1],flush=True)
A=np.concatenate(before);B=np.concatenate(after);A.tofile(out/'before.bin');B.tofile(out/'after.bin')
def run(name):
 with (out/(name+'.log')).open('w') as f:subprocess.run([str(qa/'overlap-bvh'),str(out/(name+'.bin')),str(out/(name+'.tsv'))],stdout=f,stderr=f,check=True)
 return {(int(x['ownerA']),int(x['ownerB']),int(x['matA']),int(x['matB']),int(x['category'])):x for x in csv.DictReader((out/(name+'.tsv')).open(),delimiter='\t')}
old=run('before');new=run('after')
news=[{'key':list(k),'pairs':int(v['pairs']),'area':float(v['sumOverlapM2'])} for k,v in new.items() if k[-1]==0 and k not in old]
delta=[]
for a in proof['assets']:
 owner=next(i for i,x in enumerate(ex['owners']) if x.get('model')==a['model']);mat=next(i for i,m in enumerate(ex['materials']) if m.get('model')==a['model'] and m['index']==a['material']);key=(owner,owner,mat,mat,0);o=old.get(key);n=new.get(key);delta.append({'model':a['model'],'wholeSameMaterialExactPairBefore':int(o['pairs']) if o else 0,'wholeSameMaterialExactPairAfter':int(n['pairs']) if n else 0,'wholeGroupAreaBeforeM2':float(o['sumOverlapM2']) if o else 0.,'wholeGroupAreaAfterM2':float(n['sumOverlapM2']) if n else 0.})
print('all model C++ exact groups new',news,'same material delta',delta)
assert not news and all(q['wholeGroupAreaAfterM2']<=q['wholeGroupAreaBeforeM2']+1e-6 for q in delta)
result={'status':'PASS','targetedActualSubstantialPairsEliminated':sum(x['actualSubstantialDirectPairsBefore'] for x in checks),'targetedPhysicalPairCounts':checks,'wholeModelExactNewGroups':news,'wholeMaterialGroupDelta':delta,'trianglesBefore':len(A),'trianglesAfter':len(B),'sourceOnlyNoBrowser':True,'qaBinarySHA256':hashlib.sha256((qa/'overlap-bvh').read_bytes()).hexdigest()}
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
