#!/usr/bin/env python3
"""Generate a tiny availability registry strictly from completed profile receipts.

Each --mode takes four paths:
  staged playable root, native seal receipt (engine seal_profile_receipt.py),
  PRE-SELECTOR optical asset manifest, and a verified ordinary QA receipt.

Ordinary QA receipt must bind the exact profile SHA, optical manifest SHA,
native receipt SHA, and raw real-browser report SHA. Root produces that receipt
ONLY after the actual ordinary gameplay/profile gate has passed. No raw shader
EGL check, source-patched receipt, or speculative date row is accepted.

The manifest hashes are pre-selector to avoid a circular self-hash.
Final merged playable pages must receive newly generated deployment manifests
and an actual combined UI/optical browser gate after registry insertion.
"""
import argparse,json,hashlib,re
from pathlib import Path
from install_lighting_ui import IDS,parse_time,sha,SHA
def load(p):return json.loads(Path(p).read_text())
def generate(modes,out):
 rows=[];geometry=None
 for runtime,native,manifest,qa in modes:
  runtime,native,manifest,qa=map(Path,(runtime,native,manifest,qa))
  profile_file=runtime/'lighting-profile.json';p=load(profile_file);kind=p.get('kind');assert kind in IDS;parse_time(p.get('localTime'))
  n=load(native);q=load(qa);m=load(manifest);profile=sha(profile_file);mh=sha(manifest);nh=sha(native)
  assert n.get('status')=='PASS' and n.get('kind')==kind and n.get('profileSHA256')==profile and not n.get('diagnosticOnly'),'not a native physical seal'
  canonical=n.get('canonicalGeometry');assert isinstance(canonical,str) and SHA.fullmatch(canonical),'canonical geometry digest required'
  static=n.get('staticGeometrySHA256');assert isinstance(static,str) and SHA.fullmatch(static),'independent static geometry digest required'
  if geometry is None:geometry=static
  else:assert geometry==static,'different static geometry across modes; each profile canonical digest is intentionally different'
  assert isinstance(n.get('nativeReports'),dict) and len(n['nativeReports'])>=6,'native bake report links required'
  assert isinstance(n.get('files'),dict) and {'light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz','probe.json','probe.bin.gz','rough-ibl.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz','imports/ground-receivers.bin.gz','imports/irradiance.json','imports/district-specular.bin.gz'}<=n['files'].keys(),'complete optical fields required'
  mf=m.get('files');assert isinstance(mf,dict),'asset manifest must bind files'
  for rel,h in {'lighting-profile.json':profile,'sky-angular.bin.gz':p['skyAngularSHA256'],'sky-display.bin.gz':p['skyDisplaySHA256'],**n['files']}.items():
   f=runtime/rel;assert f.is_file() and f.resolve().is_relative_to(runtime.resolve()) and sha(f)==h==mf[rel]['sha256'] and f.stat().st_size==mf[rel]['bytes'],(kind,rel)
  assert q.get('status')=='PASS' and q.get('ordinaryGameplay') is True and q.get('kind')==kind and q.get('profileSHA256')==profile and q.get('opticalManifestSHA256')==mh and q.get('nativeReceiptSHA256')==nh and isinstance(q.get('rawBrowserReportSHA256'),str) and SHA.fullmatch(q['rawBrowserReportSHA256']),'QA must bind real ordinary run and exact native+asset receipts'
  raw=qa.parent/q['rawBrowserReportFile'];assert raw.is_file() and raw.resolve().is_relative_to(qa.parent.resolve()) and sha(raw)==q['rawBrowserReportSHA256'],'raw browser evidence missing'
  actual=load(raw);assert actual.get('passed') is True or actual.get('status')=='PASS','raw ordinary browser report did not pass'
  rows.append({'id':kind,'href':IDS[kind],'status':'PASS','localTime':p['localTime'],'profileSHA256':profile,'nativeReceiptSHA256':nh,'opticalManifestSHA256':mh,'qaReportSHA256':sha(qa)})
 assert len({r['id'] for r in rows})==len(rows) and any(r['id']=='day' for r in rows),'one verified day root required; no duplicate modes'
 rows.sort(key=lambda r:list(IDS).index(r['id']));result={'version':1,'default':'day','profiles':rows}
 out=Path(out);assert not out.exists(),'refuse overwrite existing availability receipt';out.write_text(json.dumps(result,indent=2)+'\n');print('Verified mode registry:',[r['id'] for r in rows],sha(out))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',nargs=4,action='append',required=True,metavar=('RUNTIME','NATIVE_RECEIPT','OPTICAL_MANIFEST','QA_RECEIPT'));p.add_argument('--out',required=True);a=p.parse_args();generate(a.mode,a.out)
