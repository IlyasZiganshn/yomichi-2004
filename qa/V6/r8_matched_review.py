"""R8 ordinary matched-camera post-run visual review.
Only real screenshots and recorded camera poses. World-anchored Hoshino actual
prior source receiver pixels reprojected to actual new camera (not guessed
pixel correspondence); confirm first opaque receiver on unchanged source.
Visual judgment remains manual, not automatic release acceptance.
"""
from pathlib import Path
import argparse,json,hashlib,math,subprocess
import numpy as np
from PIL import Image,ImageDraw
P=argparse.ArgumentParser();P.add_argument('r8_report',type=Path);P.add_argument('r7_report',type=Path);P.add_argument('out',type=Path);a=P.parse_args();O=a.out.resolve();O.mkdir(exist_ok=True,parents=True);R=json.load(open(a.r8_report));old=json.load(open(a.r7_report));Q=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();q=R['cases']['desktop'];assert R['files']['world.json']==old['files']['world.json']and R['files']['scene.bin.gz']==old['files']['scene.bin.gz'];V=q['matchedVisualViews'];assert len(V)==3;assert {x['label']for x in V}=={'Komatsu open shop','Moriyama service room','Hoshino actual public counter'}
# Actual original low frame, improved actual ordinary low and two enlarged
# normal browser photographs; no crop is represented as the whole image.
sheet=Image.new('RGB',(1920,3*530),(30,30,30));d=ImageDraw.Draw(sheet);entries=[]
for i,x in enumerate(V):
 y=i*530;ref=x['reference'];a0=a.r7_report.parent/ref['previousFile'];a1=a.r8_report.parent/x['low']['file'];a2=a.r8_report.parent/x['highLive']['file'];a3=a.r8_report.parent/x['highNativeP']['file'];assert sha(a0)==ref['previousPhotoSHA256'];assert all(sha(path)==rec['sha256']for path,rec in ((a1,x['low']),(a2,x['highLive']),(a3,x['highNativeP'])));d.text((10,y+5),x['label']+' / actual ordinary views, previous and new',fill=(245,245,245))
 for j,(p,n)in enumerate([(a0,'R7 actual prior 480'),(a1,'R8 actual matched 480'),(a2,'R8 actual live resized720'),(a3,'R8 actual native P720')]):
  im=Image.open(p).convert('RGB');im.thumbnail((475,470));c=j*480;d.text((c+8,y+25),n,fill=(240,240,240));sheet.paste(im,(c+(480-im.width)//2,y+45))
 entries.append({'label':x['label'],'actualFramingPassed':x['approxMatchedFramingPassed'],'lowFraming':x['lowFraming'],'highLiveFraming':x['highLiveFraming'],'highNativePFraming':x['highNativePFraming'],'actualHighMeterAdaptation':x['highMeterAdaptationWitness'],'actualOldSHA':sha(a0),'actualLowSHA':sha(a1),'actualHighLiveSHA':sha(a2),'actualHighNativePSHA':sha(a3)})
sheet.save(O/'actual-matched-view-contact-sheet.jpg',quality=96)
# Previously physically blocked actual native Hoshino wall face13691: project
# world receiver points into *actual* new native P camera, then check that the
# new exact static source ray sees same receiver. Relative paired luma avoids
# comparing independent real meter adaptation as if exposure identical.
x=next(x for x in V if x['label']=='Hoshino actual public counter');F=x['highNativeP'];s=F['actualBefore'];im=np.asarray(Image.open(a.r8_report.parent/F['file']).convert('RGB'),'f8');H,W=im.shape[:2];eye=np.array(s['eye']);fw=np.array(s['fw']);fw/=np.linalg.norm(fw);right=np.cross(fw,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,fw);tan=math.tan(math.radians(33));luma=np.array([.2126,.7152,.0722]);r0=json.load(open(Q/'r7-visual-diagnostic/hoshino-inside-ordinary-probe/field-source-diagnosis.json'));projected=[]
for p in r0['samples']:
 t=np.array(p['hitXYZ'])-eye;depth=float(t@fw);px=(float(t@right)/depth/(tan*W/H)+1)*W/2-.5;py=(1-float(t@up)/depth/tan)*H/2-.5
 if depth<=0 or not(1<=px<W-2 and 1<=py<H-2):continue
 i,j=int(math.floor(px)),int(math.floor(py));dx=px-i;dy=py-j;sample=(im[j,i]*(1-dx)+im[j,i+1]*dx)*(1-dy)+(im[j+1,i]*(1-dx)+im[j+1,i+1]*dx)*dy
 projected.append({'priorPixel':p['pixel'],'sourceXYZ':p['hitXYZ'],'priorLuma':p['luma'],'newProjectedXY':[px,py],'newProbePixel':[round(px),round(py)],'newSampleLuma':float(sample@luma),'newSampleRGB':sample.tolist(),'priorFineEpi':p['fieldLuma']})
rayOut=O/'hoshino-new-actual-receiver-proof';probes=[[int(z)for z in p['newProbePixel']]for p in projected]
if projected:
 subprocess.run(['nice','-n','12','python',str(Q/'r7-visual-diagnostic/ordinary_photo_probe.py'),str(a.r8_report),F['file'],str(rayOut),'--points',json.dumps(probes)],check=True,stdout=subprocess.DEVNULL)
 rays=json.load(open(rayOut/'proof.json'));assert len(rays['samples'])==len(projected)
 for p,z in zip(projected,rays['samples']):p['newPhysicalReceiverFace13691RayCount']=sum(v.get('sourceFace')==13691 and v.get('owner')=='E1 Hoshino Shashinkan | west end party wall'for v in z['nearestOpaqueSource']);p['sameReceiverConfirmed']=p['newPhysicalReceiverFace13691RayCount']>=3
pd={tuple(p['priorPixel']):p for p in projected};pairs=[]
for A,B in [((162,70),(167,70)),((162,91),(166,91)),((162,111),(167,111)),((160,145),(165,145))]:
 if A in pd and B in pd:
  p,q0=pd[A],pd[B];valid=p.get('sameReceiverConfirmed',False)and q0.get('sameReceiverConfirmed',False);pairs.append({'priorNear':list(A),'priorAdjacent':list(B),'actualNewRayReceiverBothConfirmed':valid,'priorNearToAdjacentLumaRatio':p['priorLuma']/max(1e-6,q0['priorLuma']),'newNearToAdjacentLumaRatio':p['newSampleLuma']/max(1e-6,q0['newSampleLuma'])})
rep={'scope':'Actual ordinary approximate pose matched review, R7 prior actual frame vs R8 real low and resized high live/native P, physical field geometry unchanged. Source-anchored Hoshino receiver luma ratios only where exact new rays verify same native face; natural meter/exposure not locked, relative ratios diagnostic. No universal visual accept claim.','r8Manifest':R['manifestExpected'],'r7Manifest':old['manifestExpected'],'r8RawReportSHA':sha(a.r8_report),'previousRawReportSHA':sha(a.r7_report),'frames':entries,'hoshinoSourceProjection':projected,'hoshinoPairedLumaRatios':pairs,'sameReceiverVerifiedPairCount':sum(x['actualNewRayReceiverBothConfirmed']for x in pairs),'visualNeedsActualManualReview':True};(O/'actual-matched-visual-review.json').write_text(json.dumps(rep,indent=2));print(json.dumps({'frames':[(e['label'],e['actualFramingPassed'],e['highNativePFraming']['eyeDistanceM'],e['highNativePFraming']['cameraAngleRad'])for e in entries],'hoshinoRatios':pairs},indent=1))
