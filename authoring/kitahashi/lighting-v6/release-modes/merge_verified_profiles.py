#!/usr/bin/env python3
"""Exact multi-profile Pages merger. Default duplicate complete verified mode roots.
No render/scene edits; selector registry is produced ONLY by existing native+real
ordinary QA proof generator. Explicit --share-exact-textures reduces repeated downloads
by moving only a byte-identical
whole texture-pages tree into the already present day URL, via an explicit local
relative textureStorage mapping. No symlinks, hard links, CDN, or unverified modes.
Output is private candidate; actual combined desktop/touch/portable QA mandatory.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,shutil,subprocess,sys,tempfile,os
LIMIT=1_000_000_000
D=Path(__file__).resolve().parent
IDS={'day':'','evening':'evening','night':'night'}
def load(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def enc(x):return (json.dumps(x,indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode()
def safe(n):
 x=PurePosixPath(n);assert n==x.as_posix() and not x.is_absolute() and '..'not in x.parts and '\\'not in n and x.parts and not any(z.startswith('.') and z!='.nojekyll'for z in x.parts) and x.parts[0] not in ['downloads','evening','night','.git'],('unsafe individual mode file',n)
 return x
def stat_verify(root,manifest,hash_all):
 mf=load(manifest);files=mf['files'];assert mf.get('entry')=='index.html' and {'index.html','main.js','render.js','lighting-profile.json','imports/placements.json','imports/irradiance.json'}.issubset(files)
 assert len(files)==len(set(n.casefold()for n in files));total=0
 for n,m in files.items():
  x=safe(n);p=root/x
  assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()) and p.stat().st_size==m['bytes'],('manifest size/path mismatch',root,n)
  if hash_all:assert sha(p)==m['sha256'],('manifest hash mismatch',root,n)
  total+=m['bytes']
 # A sealed root may contain optional downloads helpers/static zip, and a preselector
 # manifest file. Neither may silently leak into combined Pages.
 extras=[]
 for p in root.rglob('*'):
  if not p.is_file():continue
  n=p.relative_to(root).as_posix();x=PurePosixPath(n)
  if x.parts[0] in ['downloads','.git'] or n=='manifest.sha256.json':continue
  if n not in files:extras.append(n)
 assert not extras,('unmanifested individual runtime files',root,extras[:10])
 return mf,total

def plan(modes,hash_all=False):
 rows={};total=0
 for root,manifest in modes:
  root,manifest=Path(root).resolve(),Path(manifest).resolve();p=load(root/'lighting-profile.json');kind=p['kind'];assert kind in IDS and kind not in rows
  mf,size=stat_verify(root,manifest,hash_all);textures=sum(v['bytes']for n,v in mf['files'].items()if n.startswith('imports/texture-pages/'))
  rows[kind]={'root':str(root),'manifestSHA256':sha(manifest),'bytes':size,'texturePageBytes':textures,'files':len(mf['files']),'profileSHA256':sha(root/'lighting-profile.json')};total+=size
 assert 'day'in rows
 # Actual combined manifests/selector/launcher add small overhead, counted exactly
 # during merge. Plan makes no admission/exposure from size alone.
 return {'publishedLimitBytes':LIMIT,'inputModeRuntimeBytes':total,'modeBytes':rows,'headroomBeforeManifestsAndLauncher':LIMIT-total,'strategy':'duplicate-first; optionally share exact whole texture page trees to reuse cache across modes'}

def manifest_for(root,files,metadata):
 return {**metadata,'files':{n:{'bytes':(root/n).stat().st_size,'sha256':sha(root/n)}for n in sorted(files)}}
def mode_metadata(m):return {k:v for k,v in m.items() if k not in ['files','sharedAssets','modes']}

def all_runtime_paths(root):
 paths=[]
 for p in root.rglob('*'):
  if p.is_symlink():raise ValueError('symlinks prohibited in Pages '+str(p))
  if p.is_file():
   n=p.relative_to(root).as_posix()
   if n=='manifest.sha256.json' or PurePosixPath(n).parts[0]=='downloads':continue
   paths.append(n)
 assert len(paths)==len(set(n.casefold()for n in paths));return sorted(paths)
def size_total(root):return sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
def run(*cmd):subprocess.run([sys.executable,*map(str,cmd)],check=True)

def merge(source,modes,out,permit_share=False):
 source,out=Path(source).resolve(),Path(out).resolve();assert not out.exists();ui=source/'authoring/kitahashi/ui-v6';portable=source/'authoring/kitahashi/portable-web';assert (ui/'make_lighting_availability.py').is_file() and (ui/'update_lighting_registry.py').is_file()
 # Validate exact independent manifests + actual native/ordinary browser receipts.
 # Existing availability generator verifies static geometry across modes and binds
 # pre-selector manifest/actual native and raw ordinary browser report hashes.
 parsed={};mode_rows=[]
 for runtime,native,manifest,qa in modes:
  r,n,m,q=map(lambda z:Path(z).resolve(),[runtime,native,manifest,qa]);profile=load(r/'lighting-profile.json');kind=profile['kind'];assert kind in IDS and kind not in parsed
  mf,size=stat_verify(r,m,True);parsed[kind]={'root':r,'manifest':m,'mf':mf,'native':n,'qa':q,'bytes':size};mode_rows.append((r,n,m,q))
 assert 'day'in parsed and len(parsed)>=2
 if sum(x['bytes']for x in parsed.values())>LIMIT and not permit_share:raise RuntimeError('Input runtime path bytes exceed official Pages limit; choose explicit exact-share mode or fewer verified modes before copying')
 # All work on brand new output; no input root modified or exposed automatically.
 out.mkdir(parents=True);registry=out/'available-lighting-profiles.json';args=[]
 for row in mode_rows:args+=['--mode',*row]
 run(ui/'make_lighting_availability.py',*args,'--out',registry)
 registry_doc=load(registry);assert {r['id']for r in registry_doc['profiles']}==set(parsed)
 for kind,data in parsed.items():
  dst=out/IDS[kind];dst.mkdir(exist_ok=True,parents=True);data['target']=dst;files=data['mf']['files'];data['copied']=set(files)
  for name,v in files.items():
   f=dst/safe(name);f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(data['root']/name,f);assert f.stat().st_size==v['bytes']
  # Do not copy old pre-selector manifest after editing index. Existing trusted
  # installer inserts only receipt-backed local availability, preserving runtime.
  run(ui/'update_lighting_registry.py',dst,registry)
  # Verify registry insertion touched only index.html; actual native/GPU/static
  # bytes unchanged before an optional explicitly enumerated sharing adaptation.
  for name,v in files.items():
   if name!='index.html':assert sha(dst/name)==v['sha256'],('unexpected selector edit',kind,name)
  if kind!='day':(dst/'manifest.sha256.json').write_bytes(enc(manifest_for(dst,data['copied'],mode_metadata(data['mf']))))
 # Single root portable download page. Never copy static 300MB ZIP from an input
 # mode onto Pages. The runtime-byte global manifest below drives existing zip-store.
 run(portable/'stage.py',out)
 start=out/'downloads/portable-kit/start_yomichi.py';run(D/'patch_portable_multimode.py',source/'portable/start_yomichi.py',start)
 launch=out/'downloads/launcher-manifest.json';lm=load(launch);lm['files']['start_yomichi.py']={'bytes':start.stat().st_size,'sha256':sha(start)};launch.write_bytes(enc(lm))
 # Validate exact receipt-ready paths and write one combined global manifest.
 # This includes nested mode manifests/files and shared day texture assets once;
 # excludes only the existing separate downloader and its tiny launcher files.
 def rebuild_global():
  allpaths=all_runtime_paths(out);meta=mode_metadata(parsed['day']['mf']);meta['modes']=[{'id':kind,'entry':('index.html'if kind=='day'else kind+'/index.html'),'profileSHA256':sha(data['target']/'lighting-profile.json'),'localManifestSHA256':sha(data['target']/'manifest.sha256.json') if kind!='day'else None}for kind,data in parsed.items()];(out/'manifest.sha256.json').write_bytes(enc(manifest_for(out,allpaths,meta)))
 rebuild_global();before=size_total(out);shared=[]
 # Share only when explicitly enabled (mandatory if above the site cap).
 # Same-name whole index and all page bytes must match exactly. This allows
 # reuse of the large identical texture page URLs across mode reloads, without
 # changing model GLBs, fallback group URLs, geometry, or optics.
 if before>LIMIT or permit_share:
  if not permit_share:raise RuntimeError(f'Candidate {before} bytes exceeds GitHub Pages cap; choose explicit --share-exact-textures, no publication')
  day=parsed['day'];ref={n:v for n,v in day['mf']['files'].items()if n.startswith('imports/texture-pages/')};assert 'imports/texture-pages/index.json'in ref
  for kind,data in parsed.items():
   if kind=='day':continue
   other={n:v for n,v in data['mf']['files'].items()if n.startswith('imports/texture-pages/')};assert ref==other,'Cannot share differing texture pages or index; retain mode or reduce assets'
   for n,v in ref.items():assert sha(day['target']/n)==sha(data['target']/n)==v['sha256']
   p=data['target']/'imports/placements.json';doc=load(p);assert doc.get('textureStorage')=='texture-pages/index.json','Unexpected prior texture root';before_doc=doc.copy();doc['textureStorage']='../../imports/texture-pages/index.json';assert {k:v for k,v in doc.items()if k!='textureStorage'}=={k:v for k,v in before_doc.items()if k!='textureStorage'}
   # Explicit exact fixed same-site relative target; never map to other root/external URLs.
   target=(p.parent/doc['textureStorage']).resolve();assert target==(out/'imports/texture-pages/index.json').resolve() and target.is_file()
   p.write_text(json.dumps(doc,separators=(',',':'),ensure_ascii=False)+'\n');shutil.rmtree(data['target']/'imports/texture-pages');data['copied']-=set(ref)
   meta=mode_metadata(data['mf']);meta['sharedAssets']={'textureStorage':doc['textureStorage'],'canonicalSitePaths':ref};(data['target']/'manifest.sha256.json').write_bytes(enc(manifest_for(data['target'],data['copied'],meta)))
   shared.append({'kind':kind,'bytes':sum(v['bytes']for v in ref.values()),'mapping':doc['textureStorage'],'indexSHA256':ref['imports/texture-pages/index.json']['sha256'],'actualPageFiles':len(ref)})
  rebuild_global()
 final=size_total(out);assert final<=LIMIT,('Even exact shared pages exceed published limit',final)
 mf=load(out/'manifest.sha256.json');assert mf['files']==manifest_for(out,all_runtime_paths(out),{})['files'];
 for kind,data in parsed.items():
  if kind=='day':continue
  local=load(data['target']/'manifest.sha256.json');assert all(sha(data['target']/n)==v['sha256'] for n,v in local['files'].items());
  for n,v in local.get('sharedAssets',{}).get('canonicalSitePaths',{}).items():assert sha(out/n)==v['sha256']
 receipt={'status':'PRIVATE_MERGED_READY_FOR_COMBINED_QA','modes':list(parsed),'publishedBytesBeforeSharing':before,'publishedBytesFinal':final,'publishedLimitBytes':LIMIT,'manifestSHA256':sha(out/'manifest.sha256.json'),'availabilitySHA256':sha(registry),'sharedTextureDirectories':shared,'ordinaryModeNavigationAndPortableQARequired':True};print(json.dumps(receipt,indent=2,ensure_ascii=False));return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True);q=sp.add_parser('plan');q.add_argument('--mode',nargs=2,action='append',required=True,metavar=('RUNTIME','MANIFEST'));q.add_argument('--hash-all',action='store_true');q=sp.add_parser('merge');q.add_argument('source',type=Path);q.add_argument('out',type=Path);q.add_argument('--mode',nargs=4,action='append',required=True,metavar=('RUNTIME','NATIVE_RECEIPT','OPTICAL_MANIFEST','QA_RECEIPT'));q.add_argument('--share-exact-textures',action='store_true');a=p.parse_args()
 if a.cmd=='plan':print(json.dumps(plan(a.mode,a.hash_all),indent=2))
 else:merge(a.source,a.mode,a.out,a.share_exact_textures)
