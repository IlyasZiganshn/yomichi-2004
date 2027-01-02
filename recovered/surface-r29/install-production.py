from pathlib import Path
import json,gzip,hashlib,numpy as np,shutil,re,sys
D=Path('surface-r29');R=Path('r29-equivalence-source');mode=sys.argv[1];assert mode in ('day','evening','night');rd=R/(''if mode=='day' else mode)
P=Path(sys.argv[2]) if len(sys.argv)>2 else D/('production-'+mode);h=lambda b:hashlib.sha256(b).hexdigest()
old=json.load(open(rd/'imports/contact-atlas.json'));i=json.load(open(rd/'imports/irradiance.json'));assert old['inputDigest']==i['inputDigest'] and [old['width'],old['height']]==[512,214]
new=json.load(open(P/'new-front-atlas.json'));assert new['acceptedCharts']==new['totalCharts']==31 and all(q['accepted']for q in new['rows']) and new['validTexels']==new['allReceivers']==136239
assert new['sourceCanonicalGeometry']==old['canonicalGeometry'];eq=json.load(open(D/('R29-PHYSICAL-EQUIVALENCE.json' if mode=='day' else 'R29-OTHER-MODES-PHYSICAL-EQUIVALENCE.json')))
if mode!='day':eq=eq[mode]
parentPack=eq['R28PhysicalInput'] if mode=='day' else eq['parentInputDigest'];adaptPack=eq['R29MetadataInput'] if mode=='day' else eq['adaptedMetadataInputDigest']
assert new['sourceInputDigest'] in (parentPack,old['inputDigest']) and all(x['exact'] for x in eq['physicalArrays'].values())
nz=(P/'new-front-atlas.bin.gz').read_bytes();assert h(nz)==new['sha256'];nr=gzip.decompress(nz);assert h(nr)==new['rawHash'];A=np.frombuffer(nr,'<f2').reshape(2,1024,1024,4).copy();assert np.count_nonzero(A[...,3])==136239 and not A[:,:214,:512].any()
oz=(rd/'imports/contact-atlas.bin.gz').read_bytes();assert h(oz)==old['sha256'];oraw=gzip.decompress(oz);assert h(oraw)==old['rawHash'];A[:,:214,:512]=np.frombuffer(oraw,'<f2').reshape(2,214,512,4);assert A[:,:214,:512].tobytes()==oraw and np.isfinite(A).all() and np.all(A[A[...,3]==0]==0)
uv=json.load(open(D/'R29-UV-SOURCE-STATE.json'));doc=json.load(open(rd/'imports/placements.json'))
for m in uv['models']:
 x=next(q for q in doc['models']if q['id']==m['model']);assert x['sourceSha256']==m['adaptedSourceSHA256'] and m['originalGeometryAndMaterialImageBuffersByteExact'];x['url']=x['url'].split('?')[0]+'?v=r29production'
raw=A.tobytes();z=gzip.compress(raw,6,mtime=0);(rd/'imports/contact-atlas.bin.gz').write_bytes(z)
out={'mode':mode,'parentLegacyPhysicsInputDigest':old['inputDigest'],'physicalCanonicalGeometry':old['canonicalGeometry'],'modeReceiverPhysicalInputDigest':new['sourceInputDigest'],'publicParentRepackInputDigest':parentPack,'metadataAdaptedInputDigest':adaptPack,'sourcePhysicalArraysExact':True,'legacyAtlasRawSHA256':old['rawHash'],'legacyAtlasSize':[512,214],'legacyBytesRetainedExact':True,'physicalNewReceivers':136239,'newSourceAtlasSHA256':new['sha256'],'newSourceAtlasRawSHA256':new['rawHash'],'acceptedCharts':new['acceptedCharts'],'independentChartWitnesses':sum(q['samples']for q in new['rows']),'totalNewPhysicalRays':sum(q['rays']for q in new['evidence']),'combinedSHA256':h(z),'combinedRawHash':h(raw),'combinedValidTexels':int(np.count_nonzero(A[...,3])),'scope':'Exact mode-specific physical irradiance on unchanged packed triangles/materials, then UV-only adaptation. Existing legacy atlas coordinates/bytes exactly preserved. New exterior front-side only; unmeasured sides remain invalid and use existing physical SH. No global exposure change.'}
p=D/('R29-'+mode.upper()+'-INSTALL-PROOF.json');p.write_text(json.dumps(out,indent=2));old.update(width=1024,height=1024,legacyAtlasSize=[512,214],entries=old['entries']+uv['entries'],sha256=h(z),rawHash=h(raw),validTexels=int(np.count_nonzero(A[...,3])),chartReceiptSHA256=h(p.read_bytes()),physicalParentInputDigest=i['inputDigest'],physicalNewReceiverInputDigest=new['sourceInputDigest'],physicalNewReceiverAtlasSHA256=new['sha256'])
(rd/'imports/contact-atlas.json').write_text(json.dumps(old,separators=(',',':'))+'\n');doc['contactAtlas']['sha256']=h((rd/'imports/contact-atlas.json').read_bytes());(rd/'imports/placements.json').write_text(json.dumps(doc,separators=(',',':'),ensure_ascii=False)+'\n')
shutil.copyfile(D/'runtime-draft/contact-atlas.mjs',rd/'contact-atlas.mjs')
# Preserve the original mode-specific renderer import path, sunset aerial perspective, and night unlit luminance.
f=Path('r28-architecture')/(''if mode=='day' else mode)/'imports-render.mjs';s=f.read_text()
needle='uniform highp sampler2DArray iContactAtlas;';assert s.count(needle)==1;s=s.replace(needle,needle+'uniform vec2 iChartLegacyScale,iChartLegacyClamp;')
needle='baked=textureLod(iContactAtlas,vec3(iChartUV,gl_FrontFacing?0.:1.),0.);';assert s.count(needle)==1;s=s.replace(needle,'{vec2 chartCoord=iChartEnabled>1.5?iChartUV:clamp(iChartUV,iChartLegacyClamp,vec2(1.)-iChartLegacyClamp)*iChartLegacyScale;baked=textureLod(iContactAtlas,vec3(chartCoord,gl_FrontFacing?0.:1.),0.);}')
if mode=='evening':assert 'aerialPerspectiveGLSL' in s and 'yLocalAir' in s
if mode=='night':assert 'C.rgb*256.000000000000' in s
if mode!='day':assert "from '../edge-light-coeff.mjs'" in s
(rd/'imports-render.mjs').write_text(s)
for f in ['index.html','main.js','render.js','imports-render.mjs','contact-atlas.mjs']:
 p=rd/f;s=p.read_text()
 for name in ['main.js','render.js','imports-render.mjs','contact-atlas.mjs','placements.json']:s=re.sub(re.escape(name)+r'\?v=[\w-]+',name+'?v=r29production',s)
 if f=='contact-atlas.mjs':s=s.replace('?v=r24phys','?v=r29production')
 p.write_text(s)
print(out)
