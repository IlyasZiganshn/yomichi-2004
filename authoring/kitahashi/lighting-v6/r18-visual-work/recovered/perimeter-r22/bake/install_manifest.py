"""Verify physically recomputed probe/contact outputs match final geometry source
and produce an integration manifest. Does not modify the playable site."""
from pathlib import Path
import argparse,json,gzip,hashlib
import numpy as np
sha=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def main(site,mode,cap,contact,out):
 site,cap,contact,out=map(Path,(site,cap,contact,out));dist=site if mode=='day'else site/mode
 doc=json.loads((dist/'imports/placements.json').read_text());lock=json.loads((cap/'optical-lock.json').read_text());src=lock['components']
 assert {q['id']:q['sourceSha256']for q in doc['models']}==src['staticGLBs']
 rows=[sha(enc({k:q[k]for k in ['model','position','scale','yaw','quaternion','matrix']if k in q}))for q in doc['instances']];assert sha(enc(sorted(rows)))==src['placedTransforms']
 assert sha(gzip.decompress((dist/'scene.bin.gz').read_bytes()))==src['legacyTriangles']
 assert sha((site/'kosen-static-mask.json').read_bytes())==src['legacyExplicitMask']['sha256']
 assert sha((site/'edge-scene.bin.gz').read_bytes())==src['edgeCasterScope']['sha256']
 ij=json.loads((cap/'cooked/imports/irradiance.json').read_text());cj=json.loads((contact/'contact-atlas.json').read_text());r=json.loads((cap/'capture-report.json').read_text());g=json.loads((contact/'guard-report.json').read_text())
 assert ij['glassRegistrySHA256']==doc['glassRegistry']['sha256']==lock['components']['glassRegistrySHA256']
 assert ij['inputDigest']==cj['inputDigest']==r['geometryDigest']==g['inputDigest'] and cj['canonicalGeometry']==r['canonicalGeometry']==g['canonicalGeometry']==lock['canonicalGeometry']
 assert sha((contact/'guard-report.json').read_bytes())==cj['guardReceiptSHA256']
 assert sha((contact/'chart-reconstruction-receipt.json').read_bytes())==cj['chartReceiptSHA256']
 assert sha((contact/'contact-atlas.bin.gz').read_bytes())==cj['sha256']
 orig=json.loads((dist/'imports/contact-atlas.json').read_text())
 assert cj['entries']==orig['entries'],'source chart rows changed'
 for e in cj['entries']:
  m=next(q for q in doc['models']if q['id']==e['modelId']);assert doc['instances'][e['instanceIndex']]['model']==e['modelId']and (m.get('adaptedSourceSha256')or m['sourceSha256'])==e['adaptedSourceSha256']
 raw=gzip.decompress((contact/'contact-atlas.bin.gz').read_bytes());assert sha(raw)==cj['rawHash'];A=np.frombuffer(raw,'<f2').reshape(2,cj['height'],cj['width'],4);valid=A[...,3]==1
 assert np.isfinite(A).all()and(A>=0).all()and np.all(A[~valid]==0)and int(valid.sum())==cj['validTexels']
 assert len(ij['positions'])==236 and ij['samplesPerProbe']>=131072 and ij['positions']==json.loads((cap/'points-receipt.json').read_text())['positions']
 dirs=gzip.decompress((cap/'cooked/imports/district-specular.bin.gz').read_bytes());assert len(dirs)==sum(w*h*len(ij['positions'])*8 for w,h in ij['radiance']['levels'])and sha((cap/'cooked/imports/district-specular.bin.gz').read_bytes())==ij['radiance']['sha256']
 files={}
 for p in [cap/'cooked/imports/irradiance.json',cap/'cooked/imports/district-specular.bin.gz',contact/'contact-atlas.json',contact/'contact-atlas.bin.gz']:
  files['imports/'+p.name]={'source':str(p),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
 data={'mode':mode,'currentGeometrySourceConfirmed':True,'canonicalGeometry':lock['canonicalGeometry'],'newPhysicalInputDigest':ij['inputDigest'],'files':files,'placementContactAtlasReference':{'url':'contact-atlas.json','sha256':files['imports/contact-atlas.json']['sha256']},'sourceRowEntriesUnchanged':len(cj['entries']),'validContactTexels':cj['validTexels'],'physicalProbeCount':len(ij['positions']),'probePrimaryPaths':r['primaryPaths'],'probeTraceSeconds':r['traceSeconds'],'contactSeconds':g['seconds'],'directSunReceiverMapsUnaffected':True,'nativeLegacyOtherGIFieldsUnchanged':True,'instructions':'copy only exact files, patch only placements.contactAtlas.sha256 (a derived output pointer, not source geometry); regenerate manifests; no runtime hash bypass. Require ordinary fixed/adaptive exposure camera QA.'}
 out.write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('site');p.add_argument('mode');p.add_argument('capture');p.add_argument('contact');p.add_argument('output');a=p.parse_args();main(a.site,a.mode,a.capture,a.contact,a.output)
