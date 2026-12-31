"""Exact four-file R8 ceiling continuity overlay; does not mutate any runtime."""
from pathlib import Path
import argparse,hashlib,json,re
p=argparse.ArgumentParser()
for k in ['runtime','old_receipt','base','stitched','proof','out']:p.add_argument(k,type=Path)
a=p.parse_args()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def enc(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
S=a.runtime;O=a.out;assert not O.exists();b=load(a.base/'contact-atlas.json');m=load(a.stitched/'contact-atlas.json');r=load(a.old_receipt);q=load(a.proof);g=load(a.stitched/'seam-report.json')
assert r['kind']=='day' and r['status']=='PASS' and r['contactAtlasAccepted'] and r['nativeInputDigest']==q['inputDigest']==m['inputDigest']==b['inputDigest']==g['inputDigest']
assert q['status']==g['status']=='PASS' and q['newRawHash']==m['rawHash'] and g['originalR8RawHash']==b['rawHash'] and g['originalR8MetaSHA256']==sha(a.base/'contact-atlas.json')
assert q['seamReportSHA256']==sha(a.stitched/'seam-report.json')==m['guardReceiptSHA256']==m['coplanarSeamReceiptSHA256'] and m['entries']==b['entries'] and m['chartReceiptSHA256']==b['chartReceiptSHA256']
assert q['maxSeamRGBAError']<1e-7 and q['partialEdgeChecks']==219 and q['exactPhysicalAliases']==2866 and q['originalR8ValidTexelsBitExact']==4863 and q['allNonTargetAtlasTexelsBitExact']==211817
assert all(k['median']<=.18 and k['p90']<=.45 and k['n']>=12 for k in q['boundaryHoldouts'].values()) and m['canonicalGeometry']==b['canonicalGeometry']==r['canonicalGeometry']
assert sha(S/'lighting-profile.json')==r['profileSHA256']
for rel,h in r['files'].items():assert sha(S/rel)==h,(rel,'existing native receipt mismatch')
files=['imports/contact-atlas.json','imports/contact-atlas.bin.gz','imports/placements.json','lighting-profile.mjs']
assert sha(S/files[0])==sha(a.base/'contact-atlas.json') and sha(S/files[1])==sha(a.base/'contact-atlas.bin.gz')
oldPlacement=(S/files[2]).read_text();doc=json.loads(oldPlacement);oldMetaSHA=sha(a.base/'contact-atlas.json');newMetaSHA=sha(a.stitched/'contact-atlas.json')
assert doc['contactAtlas']=={'url':'contact-atlas.json','sha256':oldMetaSHA} and oldPlacement.count(oldMetaSHA)==1
newPlacement=oldPlacement.replace(oldMetaSHA,newMetaSHA,1);newDoc=json.loads(newPlacement);newDoc['contactAtlas']['sha256']=oldMetaSHA;assert newDoc==doc
oldModule=(S/files[3]).read_text();profileMatch=re.search(r'export const PROFILE=Object.freeze\((\{.*\})\);',oldModule);assert profileMatch
profile=json.loads(profileMatch[1]);prior=sha(a.old_receipt);assert profile['nativeOpticalReceiptSHA256']==prior and profile['kind']=='day' and not profile['diagnosticOnly']
new=dict(r);new['files']=dict(r['files']);new['files'][files[0]]=newMetaSHA;new['files'][files[1]]=sha(a.stitched/'contact-atlas.bin.gz')
new['contactAtlasKomatsuCeilingContinuityBaselineReceiptSHA256']=prior;new['contactAtlasKomatsuCeilingContinuityReportSHA256']=q['seamReportSHA256'];new['contactAtlasKomatsuCeilingContinuityIndependentProofSHA256']=sha(a.proof);new['contactAtlasKomatsuCeilingContinuityCharts']=[42,43,44,45];new['contactAtlasKomatsuCeilingContinuityPhysicalAliasCopies']=q['exactPhysicalAliases'];new['contactAtlasKomatsuCeilingContinuityExtraUniqueAcceptedCenters']=q['strictIntermediate']['validTexels']-q['originalR8ValidTexelsBitExact'];new['contactAtlasKomatsuCeilingContinuityMaxSeamRGBAError']=q['maxSeamRGBAError']
O.mkdir();(O/'runtime/imports').mkdir(parents=True)
nr=O/'physical-profile-receipt.json';nr.write_bytes(enc(new));nextsha=sha(nr);needle='"nativeOpticalReceiptSHA256":"'+prior+'"';assert oldModule.count(needle)==1
newModule=oldModule.replace(needle,'"nativeOpticalReceiptSHA256":"'+nextsha+'"',1)
for f in [files[0],files[1]]:(O/'runtime'/f).write_bytes((a.stitched/Path(f).name).read_bytes())
(O/'runtime'/files[2]).write_text(newPlacement);(O/'runtime'/files[3]).write_text(newModule)
assert all(sha((O/'runtime'/f) if f in files else S/f)==h for f,h in new['files'].items())
receipt={'status':'PASS','inputDigest':m['inputDigest'],'oldNativeReceiptSHA256':prior,'newNativeReceiptSHA256':nextsha,'oldNativeInputsVerified':len(r['files']),'oldFiles':{f:sha(S/f)for f in files},'newFiles':{f:sha(O/'runtime'/f)for f in files},'unchangedNativeFiles':{k:v for k,v in new['files'].items()if k not in files},'independentProofSHA256':sha(a.proof),'sourceChartLayoutSHA256':m['chartReceiptSHA256'],'scope':'Independent actual new ceiling physical receivers charts43/44 plus exact same-world-grid raw FP16 donor support across original 42/43/44/45 coplanar partial edges. Only four atlas rectangles and required hash/receipt references; all other optical bits/geometry/UV untouched. Reseal and actual ordinary matched visual QA required.'}
(O/'overlay-receipt.json').write_bytes(enc(receipt));print('Exact four-file overlay PASS',sha(O/'overlay-receipt.json'),'new physical receipt',nextsha)
