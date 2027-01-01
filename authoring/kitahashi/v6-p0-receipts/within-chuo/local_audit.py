"""Independent old/new GLB attribute, exact projected overlap, and source-area audit."""
from pathlib import Path
import numpy as np, json, struct, hashlib, itertools, collections, subprocess, argparse
P=argparse.ArgumentParser();P.add_argument('old',type=Path);P.add_argument('new',type=Path);P.add_argument('out',type=Path);P.add_argument('pairdump',type=Path);a=P.parse_args();a.out.mkdir(parents=True,exist_ok=True)
D=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);Q=np.dtype([('a','<u4'),('b','<u4'),('exactArea','<f4'),('maxSep','<f4'),('dot','<f4')])
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
pairs=[(9,11),(8,9),(0,1),(8,10),(0,4),(9,10),(5,6),(0,6),(0,2)]
def glb(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];ln,tag=struct.unpack_from('<II',b,20+n);assert tag==0x004e4942;return b,json.loads(b[20:20+n]),b[28+n:28+n+ln]
def ac(j,b,i):
 q=j['accessors'][i];v=j['bufferViews'][q['bufferView']];d=DM[q['type']];dt=np.dtype(DT[q['componentType']]);assert not q.get('sparse')
 return np.ndarray((q['count'],d),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+q.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*d),dt.itemsize))
ob,oj,of=glb(a.old);nb,nj,nf=glb(a.new);m=len(oj['materials']);assert nf[:len(of)]==of and nj['materials'][:m]==oj['materials'];assert all(nj.get(k)==oj.get(k) for k in ('nodes','scenes','scene','images','textures','samplers','extensionsUsed','extensionsRequired','extensions'))
maps={i:i for i in range(m)}
for i in range(m,len(nj['materials'])):
 n=nj['materials'][i];label=n['name'].removesuffix(' | proven paired physical side');orig=next(j for j,x in enumerate(oj['materials']) if x['name']==label);assert oj['materials'][orig].get('doubleSided',False) and n['doubleSided']==False and {k:v for k,v in n.items()if k not in ('name','doubleSided')}=={k:v for k,v in oj['materials'][orig].items()if k not in ('name','doubleSided')};maps[i]=orig
print('byte prefix and all original material/texture/scene objects exact, paired clones',maps,flush=True)
assert len(oj['meshes'])==len(nj['meshes'])==1 and oj['nodes']==[{'mesh':0}]
oldby={p['material']:p for p in oj['meshes'][0]['primitives']};newby=collections.defaultdict(list)
summary={}
for typ,j,b,out in [('old',oj,of,a.out/'old-world.bin'),('new',nj,nf,a.out/'new-world.bin')]:
 res=[];N=0;stats=[];faces=0;totalarea=0.
 for pi,p in enumerate(j['meshes'][0]['primitives']):
  mat=p['material'];om=maps[mat];at={n:ac(j,b,i)for n,i in p['attributes'].items()};I=ac(j,b,p['indices']).reshape(-1,3);W=at['POSITION'][I].astype('f8');S=at['NORMAL'];norms=np.linalg.norm(S,axis=1);deg=np.linalg.norm(np.cross(W[:,1]-W[:,0],W[:,2]-W[:,0]),axis=1)*.5
  F=(W+np.asarray([57.16,.075,20.95])).astype('f4');Fd=F.astype('f8');worlddeg=np.linalg.norm(np.cross(Fd[:,1]-Fd[:,0],Fd[:,2]-Fd[:,0]),axis=1)*.5
  td=j['materials'][mat];orig=oj['materials'][om];textured='normalTexture' in td or 'occlusionTexture' in td or any(k.endswith('Texture') for k in td.get('pbrMetallicRoughness',{}))
  uvarea=None;badUV=0;newBadUV=0
  if 'TEXCOORD_0' in at:
   UV=at['TEXCOORD_0'][I].astype('f8');e1=UV[:,1]-UV[:,0];e2=UV[:,2]-UV[:,0];uvarea=abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])*.5;badUV=int(np.sum(uvarea<=1e-12)) if textured else 0
  if typ=='new':
   op=oldby[om];oldAt={n:ac(oj,of,i)for n,i in op['attributes'].items()};assert set(oldAt)==set(at)
   for n,v in oldAt.items():assert np.array_equal(v,at[n][:len(v)]),(pi,n)
   newv=len(oldAt['POSITION']);newfaces=np.any(I>=newv,axis=1);newBadUV=int(np.sum(newfaces&(uvarea<=1e-12))) if textured else 0
   newby[om].append(p)
  flags={'OPAQUE':0,'MASK':1,'BLEND':2}[td.get('alphaMode','OPAQUE')]|(4*bool(td.get('doubleSided',False)))
  t=np.zeros(len(I),D);t['xyz']=F;t['owner']=0;t['material']=mat;t['face']=np.arange(faces,faces+len(I),dtype='u4');t['flags']=flags;res.append(t);faces+=len(I);N+=len(S);totalarea+=deg.sum()
  stats.append(dict(primitive=pi,material=mat,sourceMaterial=om,triangles=len(I),vertices=len(S),areaM2=float(deg.sum()),localDegenerate=int(np.sum(deg<=1e-10)),worldDegenerate=int(np.sum(worlddeg<=1e-10)),nonUnitNormals=int(np.sum(abs(norms-1.)>.001)),zeroOrTinyTexturedUV=badUV,newGeneratedTinyUV=newBadUV))
 arr=np.concatenate(res);arr.tofile(out);summary[typ]={'triangles':faces,'primitiveVertexTotal':N,'areaM2':float(totalarea),'localDegenerate':sum(x['localDegenerate']for x in stats),'worldDegenerate':sum(x['worldDegenerate']for x in stats),'nonUnitNormals':sum(x['nonUnitNormals']for x in stats),'zeroOrTinyTexturedUV':sum(x['zeroOrTinyTexturedUV']for x in stats),'newGeneratedTinyUV':sum(x['newGeneratedTinyUV']for x in stats),'primitives':stats}
 print(typ,{k:v for k,v in summary[typ].items() if k!='primitives'},flush=True)
 for x in stats:
  if x['localDegenerate'] or x['nonUnitNormals'] or x['zeroOrTinyTexturedUV'] or x['worldDegenerate']:print('attention',x,flush=True)
 variants=collections.defaultdict(list)
 for mat in range(len(j['materials'])):variants[maps[mat]].append(mat)
 keys=set(tuple(sorted((i,k)))for u,v in pairs for i in variants[u] for k in variants[v]);keys.update(tuple(sorted((i,k))) for s in variants.values() for i,k in itertools.combinations(s,2));keyfile=a.out/f'{typ}-keys.tsv';keyfile.write_text(''.join(f'0 0 {i} {k} 0\n'for i,k in sorted(keys)));pairfile=a.out/f'{typ}-pairs.bin'
 subprocess.run([str(a.pairdump),str(out),str(pairfile),str(keyfile)],check=True);r=np.fromfile(pairfile,Q);A=arr[r['a']];B=arr[r['b']];good=(r['dot']<0)&((A['flags']&4)==0)&((B['flags']&4)==0);same=r['dot']>0
 summary[typ]['pairs']={'count':len(r),'sameFacing':int(same.sum()),'sameFacingAreaM2':float(r['exactArea'][same].sum()),'opposingBothSingleSided':int(good.sum()),'opposingWithDoubleSide':int((~same&~good).sum()),'opposingWithDoubleSideAreaM2':float(r['exactArea'][~same&~good].sum()),'groups':[]}
 for ma,mb in sorted(set(tuple(sorted((int(x),int(y)))) for x,y in zip(A['material'],B['material']))):
  k=((A['material']==ma)&(B['material']==mb))|((A['material']==mb)&(B['material']==ma))
  s={'materials':[ma,mb],'count':int(k.sum()),'sameFacing':int((k&same).sum()),'sameFacingAreaM2':float(r['exactArea'][k&same].sum()),'opposedDouble':int((k&~same&~good).sum()),'opposedDoubleAreaM2':float(r['exactArea'][k&~same&~good].sum()),'opposedBothSingle':int((k&good).sum())};summary[typ]['pairs']['groups'].append(s)
 print(typ,summary[typ]['pairs'],flush=True)
summary['newSha256']=hashlib.sha256(nb).hexdigest();summary['oldSha256']=hashlib.sha256(ob).hexdigest();summary['exactOriginalVertexMaterialTexturePrefix']=True
(a.out/'local-audit.json').write_text(json.dumps(summary,indent=2))
