"""Raw authored scene only. Validates exact old trees and measured root colliders. Uses temp+replace, not in-place writes, so hardlinked source/rollback copies remain untouched."""
from pathlib import Path
import hashlib,json,sys,tempfile,os,copy
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
dump=lambda obj:json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
def apply(root):
 root=root.resolve(); assert root.name not in ['v4-authored','v4-sealed','v3-sealed','candidate-v2','v5-north-preflight'],'Never overwrite sealed or previous preflight';P=root/'imports/placements.json';W=root/'world.json';CR=root/'imports/credits';m=json.loads(P.read_text());w=json.loads(W.read_text());assert not m.get('textureStorage'),'Authored only, before GPU texture cook and native transport';d=json.loads((HERE/'source/delta.json').read_text());proof=json.loads((HERE/'QA/retained-source-geometry.json').read_text());record={};newfiles={}
 ids={a['id']:a['url'] for a in m['models']};assert all('aki-'+h in ids for h in ['imai','arakawa','hinata','kikuya']);cr=CR/'nature-asset-facts.json';facts=json.loads(cr.read_text());assert facts['yamazakura']['authoredBeforeVisibilitySHA256']==proof['imai']['sourceGLBSHA256'];p0=CR/'nature-sources.json';sources=json.loads(p0.read_text());up=next(a for a in sources if 'yamazakura'in a['modelIds']);assert up['sha256']=='578ba5bcfb6cd7859110441265ca65ff2a91e8a197f2d9219e9fc86964d694d8' and up['license']=='CC0-1.0';visibility=CR/'canopy-visibility.json';report=json.loads(visibility.read_text())
 for k,model in zip(['imai','arakawa'],d['models']):
  q=proof[k];asset=HERE/'pack'/model['url'];data=asset.read_bytes();assert sha(data)==q['transport']['outputSHA'];newfiles[root/'imports'/model['url']]=data
  if model['id'] in ids:assert ids[model['id']]==model['url']
  else:m['models'].append(model)
  n='yamazakura-'+k
  if n not in up['modelIds']:up['modelIds'].append(n)
  if n not in up['localVisibilityModels']:up['localVisibilityModels'].append(n)
  fact={**facts['yamazakura'],'id':n,'sourceFilter':'^TCH_ (source mesh graph; whole-bough/leaf-card subset)','runtimeSHA256':sha(data),'runtimeBytes':len(data),'tris':q['transport']['triangles'],'authoredBeforeVisibilitySHA256':q['transport']['inputSHA'],'retainedMeshDerivativeOf':'yamazakura','sourceOriginalAdaptationSHA256':q['sourceGLBSHA256'],'retainedMaterialImagesSHA256':q['sourceImageSha256']};fact.pop('height',None);fact.pop('span',None);facts[n]=fact
  src=next(r for r in report['models'] if r['asset']=='nature/yamazakura.glb');vr={**src,'asset':model['url'],'authoredInputSHA256':q['transport']['inputSHA'],'modelForNativeCaptureAndGPUCookSHA256':sha(data),'modelBytes':len(data),'triangles':q['transport']['triangles'],'raysPerSample':80,'uniquePositionNormals':q['transport']['uniquePositionsNormals']};prev=[i for i,r in enumerate(report['models'])if r['asset']==vr['asset']]
  if prev:assert len(prev)==1;report['models'][prev[0]]=vr
  else:report['models'].append(vr)
 report['triangles']=sum(z['triangles']for z in report['models']);report['rays']=sum(z['raysPerSample']*z['uniquePositionNormals']for z in report['models']);newfiles[visibility]=dump(report)
 for r in d['rows']:
  prev=r['old'];curr=r['new'];stops=r['newSolids'];old=r['oldSolid'];ix=[i for i,r in enumerate(m['instances'])if r in [prev,curr]];assert len(ix)==1;m['instances'][ix[0]]=curr
  if old in w['solids']:
   assert not any(s in w['solids']for s in stops);w['solids'][w['solids'].index(old):w['solids'].index(old)+1]=stops
  else:assert all(w['solids'].count(s)==1 for s in stops)
 w['district']['onlineModelTypes']=len(m['models']);w['district']['placements']=len(m['instances'])
 newfiles[P]=dump(m);newfiles[W]=dump(w);newfiles[cr]=dump(facts);newfiles[p0]=dump(sources);nm='AVENUE-CLEARANCE.json';newfiles[CR/nm]=dump({'source':{k:up[k] for k in ['name','author','source','file','license','licenseURL','sha256']},'modifications':'Two separate per-lot whole-branch maintenance prunings. All retained source triangle attributes, six source material images and source UVs unchanged; 80-sample local visibility freshly recomputed after pruning. No photo or video texture was substituted.','prunedAssets':proof,'placements':[{k:r[k]for k in ['old','new']}for r in d['rows']]});cred=root/'CREDITS.txt';cs=cred.read_text().splitlines();mark='imports/credits/'+nm
 if mark not in cs:cs.append(mark)
 newfiles[cred]=('\n'.join(cs)+'\n').encode()
 for path,b in newfiles.items():
  before=path.read_bytes()if path.exists()else None
  if b==before:continue
  path.parent.mkdir(parents=True,exist_ok=True);file=tempfile.NamedTemporaryFile(prefix='.avenue-',dir=path.parent,delete=False);file.write(b);file.close();os.chmod(file.name,0o644);os.replace(file.name,path);record[str(path.relative_to(root))]={'before':sha(before)if before is not None else None,'after':sha(b)}
 print(json.dumps(record,indent=1));return record
if __name__=='__main__':apply(Path(sys.argv[1]))
