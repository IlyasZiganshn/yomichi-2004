"""Build a four-file exact runtime overlay from independently accepted combined atlas.
No source/runtime mutation; preserve current native receipt chain (including other refinements).
"""
from pathlib import Path
import argparse,hashlib,json,gzip,re,sys
p=argparse.ArgumentParser()
for k in ['runtime','old_receipt','base','combined','proof','out']:p.add_argument(k,type=Path)
a=p.parse_args()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def enc(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
S=a.runtime;O=a.out;assert not O.exists()
b=load(a.base/'contact-atlas.json');m=load(a.combined/'contact-atlas.json');r=load(a.old_receipt);q=load(a.proof)
assert r['kind']=='day' and r['status']=='PASS' and r['contactAtlasAccepted'] and r['nativeInputDigest']==q['inputDigest']==m['inputDigest']==b['inputDigest']
assert q['status']=='PASS' and q['baseRawHash']==b['rawHash'] and q['newRawHash']==m['rawHash'] and q['combinedGuardSHA256']==sha(a.combined/'guard-report.json') and m['guardReceiptSHA256']==q['combinedGuardSHA256'] and m['entries']==b['entries'] and m['chartReceiptSHA256']==b['chartReceiptSHA256']
assert q['eachNewValueActualNativeFP16'] and q['sourceChartEntriesAndLayoutUnchanged'] and q['originalNonTargetPrimaryBitExact'] and q['oldFinalHoldoutBytesPreserved']
assert m['canonicalGeometry']==b['canonicalGeometry']==r['canonicalGeometry'] and sha(S/'lighting-profile.json')==r['profileSHA256']
for rel,h in r['files'].items():assert sha(S/rel)==h,(rel,'existing native receipt mismatch')
files=['imports/contact-atlas.json','imports/contact-atlas.bin.gz','imports/placements.json','lighting-profile.mjs']
assert sha(S/files[0])==sha(a.base/'contact-atlas.json') and sha(S/files[1])==sha(a.base/'contact-atlas.bin.gz')
oldPlacement=(S/files[2]).read_text();doc=json.loads(oldPlacement);oldMetaSHA=sha(a.base/'contact-atlas.json');newMetaSHA=sha(a.combined/'contact-atlas.json')
assert doc['contactAtlas']=={'url':'contact-atlas.json','sha256':oldMetaSHA} and oldPlacement.count(oldMetaSHA)==1
newPlacement=oldPlacement.replace(oldMetaSHA,newMetaSHA,1);newDoc=json.loads(newPlacement);newDoc['contactAtlas']['sha256']=oldMetaSHA;assert newDoc==doc
oldModule=(S/files[3]).read_text();profileMatch=re.search(r'export const PROFILE=Object.freeze\((\{.*\})\);',oldModule);assert profileMatch
profile=json.loads(profileMatch[1]);prior=sha(a.old_receipt);assert profile['nativeOpticalReceiptSHA256']==prior and profile['kind']=='day' and not profile['diagnosticOnly']
new=dict(r);new['files']=dict(r['files']);new['files'][files[0]]=newMetaSHA;new['files'][files[1]]=sha(a.combined/'contact-atlas.bin.gz')
new['contactAtlasKomatsuSupplementSHA256']=q['supplementReceiptSHA256'];new['contactAtlasKomatsuIndependentProofSHA256']=sha(a.proof);new['contactAtlasKomatsuCombinedGuardSHA256']=q['combinedGuardSHA256'];new['contactAtlasKomatsuBaselineReceiptSHA256']=prior;new['contactAtlasKomatsuNewValidTexels']=q['actualNewTexels'];new['contactAtlasKomatsuAcceptedCharts']=[42,45]
O.mkdir();(O/'runtime/imports').mkdir(parents=True)
nr=O/'physical-profile-receipt.json';nr.write_bytes(enc(new));nextsha=sha(nr);needle='"nativeOpticalReceiptSHA256":"'+prior+'"';assert oldModule.count(needle)==1
newModule=oldModule.replace(needle,'"nativeOpticalReceiptSHA256":"'+nextsha+'"',1)
(O/'runtime'/files[0]).write_bytes((a.combined/'contact-atlas.json').read_bytes());(O/'runtime'/files[1]).write_bytes((a.combined/'contact-atlas.bin.gz').read_bytes());(O/'runtime'/files[2]).write_text(newPlacement);(O/'runtime'/files[3]).write_text(newModule)
assert all(sha((O/'runtime'/f) if f in files else S/f)==h for f,h in new['files'].items())
receipt={'status':'PASS','inputDigest':m['inputDigest'],'oldNativeReceiptSHA256':prior,'newNativeReceiptSHA256':nextsha,'oldNativeInputsVerified':len(r['files']),'oldFiles':{f:sha(S/f)for f in files},'newFiles':{f:sha(O/'runtime'/f)for f in files},'unchangedNativeFiles':{k:v for k,v in new['files'].items() if k not in files},'independentProofSHA256':sha(a.proof),'sourceChartLayoutSHA256':m['chartReceiptSHA256'],'scope':'Only two independently accepted imported Komatsu contact chart sides, plus required references. No geometry, direct sun, sky, camera, materials or other optical field changes. Reseal and actual ordinary visual QA required.'}
(O/'overlay-receipt.json').write_bytes(enc(receipt));print('Exact four-file overlay PASS',sha(O/'overlay-receipt.json'),'new physical receipt',nextsha)
