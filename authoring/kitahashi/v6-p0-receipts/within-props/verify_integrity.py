from examine_pairs import *
from pathlib import Path
import hashlib,copy
P=Path(__file__).resolve().parent;d=json.load(open(P/'build-proof.json'));rows=[]
def stats(path,orig_count):
 j,b=read(path);faces=deg=uv=0;newdeg=newuv=0;minNewArea=None;minNewUV=None
 for n,me,pi,p,P0,I,T,M in prims(j,b):
  N,A=cross(T);faces+=len(T);D=int(np.sum(A<=1e-10));deg+=D
  if pi>=orig_count:newdeg+=D;minNewArea=min(float(A.min()),minNewArea if minNewArea is not None else float(A.min()))
  k=p['attributes'].get('TEXCOORD_0');mat0=j['materials'][p['material']]
  if k is not None and mat0.get('pbrMetallicRoughness',{}).get('baseColorTexture'):
   x=acc(j,b,k);dt=x.dtype;x=x.astype('f8')
   if j['accessors'][k].get('normalized') and np.issubdtype(dt,np.integer):x=np.clip(x/np.iinfo(dt).max,-1,1)
   a=x[I];v=a[:,1]-a[:,0];w=a[:,2]-a[:,0];U=np.abs(v[:,0]*w[:,1]-v[:,1]*w[:,0])*.5;bad=int(((U<=1e-12)&(A>1e-10)).sum());uv+=bad
   if pi>=orig_count:newuv+=bad;minNewUV=min(float(U.min()),minNewUV if minNewUV is not None else float(U.min()))
 return j,b,{'faces':faces,'degenerate':deg,'texturedCollapsedUV':uv,'newPrimitiveDegenerate':newdeg,'newPrimitiveCollapsedUV':newuv,'minNewFaceAreaM2':minNewArea,'minNewUVArea':minNewUV}
for a in d['assets']:
 src=R/a['path'];dst=P/'export'/a['path'];jo,bo,old=stats(src,a['sourcePrimitives']);j,b,new=stats(dst,a['sourcePrimitives'])
 assert jo.get('images')==j.get('images') and jo.get('textures')==j.get('textures') and jo.get('samplers')==j.get('samplers') and j['materials'][:len(jo['materials'])]==jo['materials'] and bo==b[:len(bo)]
 assert new['degenerate']<=old['degenerate'] and new['texturedCollapsedUV']<=old['texturedCollapsedUV'] and new['newPrimitiveDegenerate']==new['newPrimitiveCollapsedUV']==0
 # Exact source artist labels / price placard meshes and every source texture
 # are untouched, not re-textured or altered by the new substrate primitive.
 keep=[5,6,7] if a['model']=='ky-capsule' else [5] if a['model']=='ky-vending' else []
 for i in keep:assert jo['meshes'][0]['primitives'][i]==j['meshes'][0]['primitives'][i]
 if a['model']=='kitahashi-gate':
  for i,orig in [(9,1),(10,2)]:
   q=copy.deepcopy(j['materials'][i]);base=copy.deepcopy(jo['materials'][orig]);q.pop('name');base.pop('name');assert q.pop('doubleSided') is False and base.pop('doubleSided') is True and q==base
   assert j['meshes'][0]['primitives'][i]['attributes']==jo['meshes'][0]['primitives'][orig]['attributes']
  assert old['faces']==new['faces']
 row={'model':a['model'],'before':old,'after':new,'exactOriginalSourceTexturesMaterialsBinaryPrefix':True,'labelPrimitivesUnchanged':keep,'gateOnlyLocalCullingCopies':a['model']=='kitahashi-gate'};rows.append(row);print(row)
(P/'verification/integrity.json').write_text(json.dumps({'status':'PASS','rows':rows},indent=2)+'\n')
