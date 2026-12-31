"""Matched real browser screenshot ROI checks, no hidden exposure adjustment.
Raw pixels, physical profile unchanged. Report quantitative comparisons; final
visual judgement is separate; do not infer exact same-pixel for moving viewpoints."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent;R=D.parents[2]
wide=R/'qa-v6/evening-aerial-wide-r7'; ordinary=R/'qa-v6/evening-aerial-ordinary-r7'
oldwide=R/'qa-v6/evening-open-sky-r7';old=R/'qa-v6/evening-live-r7'
# These deliberately interior ROIs identify ground/walls obscured by the old
# orange infinite-sky veil separately from actual sky and emitting lamp panels.
spec=[
 ('wide','01-actual-west-horizon.png','west shadow façade interior',[337,343,455,408],'shadow'),
 ('wide','01-actual-west-horizon.png','west shaded road foreground',[244,459,416,538],'shadow'),
 ('wide','01-actual-west-horizon.png','west horizon actual open sky',[246,238,286,275],'warmSky'),
 ('wide','01-actual-west-horizon.png','upper blue sky',[235,50,495,190],'sky'),
 ('wide','02-actual-west-open-sky.png','western high open sky',[260,80,510,470],'sky'),
 ('wide','03-gate-approach-wide.png','gate shaded road',[235,409,489,500],'shadow'),
 ('wide','03-gate-approach-wide.png','gate shaded right building',[565,306,665,391],'shadow'),
 ('wide','03-gate-approach-wide.png','gate visible open far sky',[334,270,384,315],'warmSky'),
 ('ordinary','06-alley-reverse.png','reverse shaded asphalt',[80,544,320,690],'shadow'),
 ('ordinary','06-alley-reverse.png','reverse green booth lower glazing',[242,480,317,555],'shadow'),
 ('ordinary','06-alley-reverse.png','reverse visible sunset sky',[163,348,201,396],'warmSky'),
 ('ordinary','04-physical-suzuran-lamp.png','nearest actual warm luminaire globe',[94,220,123,254],'emitter'),
 ('ordinary','04-physical-suzuran-lamp.png','lamp surrounding cool sky',[177,165,216,219],'sky'),
]
rd=lambda p:json.loads((p/'report.json').read_text())
rw,ro=rd(wide),rd(ordinary);derived=json.load(open(D/'ordinary-independent-receipt.json'));assert rw['passed'] and derived['status']=='TECHNICAL_PASS_WITH_REDUNDANT_HARNESS_CHECK_EXPLAINED' and derived['rawBrowserReportSHA256']==hashlib.sha256((ordinary/'report.json').read_bytes()).hexdigest();assert rw['profileSHA256']==ro['profileSHA256']=='42f4b040aab6ffb125fbcafba2f50e54dd32bcad717988eb2f908294c0b0fae0';assert rw['opticalManifestSHA256']==ro['opticalManifestSHA256']=='b9f269be284039596aaa112638da1177b93c9fb4d486b03968586bb492573327'
def metric(a):
 a=np.asarray(a,dtype='f8').reshape(-1,3);Y=a@np.array([.2126,.7152,.0722]);sm=a.sum(1);orange=(a[:,0]-a[:,1]>18)&(a[:,1]-a[:,2]>14);ch=(a[:,0]-a[:,2])/np.maximum(sm,1)
 return dict(rgbMedian=np.median(a,axis=0).tolist(),lumaMedian=float(np.median(Y)),lumaP10P90=np.quantile(Y,[.1,.9]).tolist(),warmChromaMedian=float(np.median(ch)),orangePixelFraction=float(orange.mean()),nearWhiteFraction=float(np.mean((a>248).all(1))))
rows=[]
for g,file,label,box,kind in spec:
 b,a=(oldwide,wide)if g=='wide'else(old,ordinary)
 x=Image.open(b/file).convert('RGB');y=Image.open(a/file).convert('RGB');assert x.size==y.size
 before=metric(x.crop(box));after=metric(y.crop(box));row=dict(group=g,file=file,region=label,kind=kind,xyxy=box,before=before,after=after,deltaWarmChroma=after['warmChromaMedian']-before['warmChromaMedian'],deltaOrangeFraction=after['orangePixelFraction']-before['orangePixelFraction'],lumaRatio=after['lumaMedian']/max(before['lumaMedian'],1));rows.append(row);print(label,'warm',round(before['warmChromaMedian'],3),'->',round(after['warmChromaMedian'],3),'orange',round(before['orangePixelFraction'],3),'->',round(after['orangePixelFraction'],3),'luma',round(before['lumaMedian'],1),'->',round(after['lumaMedian'],1))
out=dict(scope='Actual no-query matched ordinary captures; no hidden pose/time or forced EV. Wide old and new both >5.6s meter settling; old portrait technical run had shorter settle and pose may differ within audited tolerance, so portrait ROI changes informative not pure renderer delta.',profileSHA256=rw['profileSHA256'],manifestSHA256=rw['opticalManifestSHA256'],wideRawReportSHA256=hashlib.sha256((wide/'report.json').read_bytes()).hexdigest(),ordinaryRawReportSHA256=hashlib.sha256((ordinary/'report.json').read_bytes()).hexdigest(),metrics=rows,visualManualReviewRequired=True)
(D/'actual-visual-metrics.json').write_text(json.dumps(out,indent=2)+'\n')
