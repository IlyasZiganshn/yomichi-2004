#!/usr/bin/env python3
"""Actual R8→R9 ordinary Komatsu ceiling correction evidence.
No synthetic camera; positions are recorded ordinary P poses. Reproject exact
old source hit points to new actual photo and verify same opaque source face.
Exposure naturally adapts; relative paired luma is diagnostic, not lighting
calibration or proof of global visual parity.
"""
from pathlib import Path
import argparse,hashlib,subprocess,json,math,gzip
import numpy as np
from PIL import Image,ImageDraw
P=argparse.ArgumentParser();P.add_argument('previous',type=Path);P.add_argument('current',type=Path);P.add_argument('out',type=Path);a=P.parse_args();Q=Path(__file__).resolve().parent;O=a.out.resolve();O.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();raw0=a.previous.read_bytes();raw1=a.current.read_bytes();r0=json.loads(raw0);r1=json.loads(raw1);sha0=hashlib.sha256(raw0).hexdigest();sha1=hashlib.sha256(raw1).hexdigest();(O/'current-report-at-review.json.gz').write_bytes(gzip.compress(raw1,compresslevel=6,mtime=0));assert all(r0['files'][k]==r1['files'][k]for k in ('world.json','scene.bin.gz','crossing.js'));f0=next(x for x in r0['cases']['desktop']['matchedVisualViews']if x['label']=='Komatsu open shop');f1=next(x for x in r1['cases']['desktop']['matchedVisualViews']if x['label']=='Komatsu open shop');assert f0['approxMatchedFramingPassed'] and f1['approxMatchedFramingPassed'];photo0=f0['highNativeP'];photo1=f1['highNativeP'];p0=a.previous.parent/photo0['file'];p1=a.current.parent/photo1['file'];assert sha(p0)==photo0['sha256']and sha(p1)==photo1['sha256'];i0=Image.open(p0).convert('RGB');i1=Image.open(p1).convert('RGB');assert i0.size==i1.size==(720,480);W,H=i1.size
old=json.load(open(Q/'r8-komatsu-ceiling-actual-probe/proof.json'));assert old['photoSHA256']==photo0['sha256'];st=photo1['actualBefore'];eye=np.array(st['eye']);fw=np.array(st['fw']);fw/=np.linalg.norm(fw);right=np.cross(fw,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,fw);tan=math.tan(math.radians(33));im=np.asarray(i1,'f8');luma=np.array([.2126,.7152,.0722]);rows=[]
for p in old['samples']:
 h=p['nearestOpaqueSource'][0];n=h.get('geometryNormal',[0,0,0]);
 if h.get('model')!='aki-komatsu'or h.get('material')!='MAT_PF_Final_building_white'or n[1]>-.99:continue
 x=np.array(h['hitXYZ']);v=x-eye;depth=float(v@fw);px=(float(v@right)/depth/(tan*W/H)+1)*W/2-.5;py=(1-float(v@up)/depth/tan)*H/2-.5
 if depth<=0 or not(1<=px<W-2 and 1<=py<H-2):continue
 u,z=int(math.floor(px)),int(math.floor(py));dx=px-u;dy=py-z;rgb=(im[z,u]*(1-dx)+im[z,u+1]*dx)*(1-dy)+(im[z+1,u]*(1-dx)+im[z+1,u+1]*dx)*dy
 rows.append({'previousPixel':p['pixel'],'priorSourceFace':h['sourceFace'],'sourceXYZ':h['hitXYZ'],'priorRGB':p['actualRGB'],'priorLuma':float(np.array(p['actualRGB'])@luma),'newProjectedXY':[px,py],'newProbePixel':[round(px),round(py)],'newActualLuma':float(rgb@luma),'newActualRGB':rgb.tolist()})
assert rows;rayOut=O/'current-exact-receiver-proof';subprocess.run(['nice','-n','12','python',str(Q/'r7-visual-diagnostic/ordinary_photo_probe.py'),str(a.current),photo1['file'],str(rayOut),'--points',json.dumps([x['newProbePixel']for x in rows])],check=True,stdout=subprocess.DEVNULL);rr=json.load(open(rayOut/'proof.json'));assert rr['photoSHA256']==photo1['sha256']and len(rr['samples'])==len(rows)
for x,y in zip(rows,rr['samples']):
 hits=y['nearestOpaqueSource'];same=sum(z.get('sourceFace')==x['priorSourceFace']and z.get('model')=='aki-komatsu'and z.get('material')=='MAT_PF_Final_building_white'for z in hits);x['sameExactSourceFaceRays']=same;x['sameReceiverConfirmed']=same>=3
pd={tuple(x['previousPixel']):x for x in rows};pairs=[]
for A,B in [((240,10),(280,10)),((180,40),(220,40)),((165,70),(185,70))]:
 if A in pd and B in pd:
  a0,b0=pd[A],pd[B];pairs.append({'priorBrightWedgePixel':list(A),'priorDarkAdjacentPixel':list(B),'priorSourceFaces':[a0['priorSourceFace'],b0['priorSourceFace']],'bothActualNewSourceFacesConfirmed':a0['sameReceiverConfirmed']and b0['sameReceiverConfirmed'],'priorBrightDarkLumaRatio':a0['priorLuma']/max(1e-6,b0['priorLuma']),'newSameWorldPointsLumaRatio':a0['newActualLuma']/max(1e-6,b0['newActualLuma'])})
sheet=Image.new('RGB',(1460,740),(30,30,30));d=ImageDraw.Draw(sheet)
for i,(p,im0,name)in enumerate([(photo0,i0,'R8 actual prior native P720'),(photo1,i1,'R9 actual new native P720')]):
 x=10+i*730;d.text((x,5),name,fill=(255,255,255));sheet.paste(im0,(x,25));d.text((x,516),'Ceiling detail, enlarged crop below (not full scene)',fill=(245,245,245));crop=im0.crop((0,0,400,115));crop=crop.resize((720,207),Image.Resampling.NEAREST);sheet.paste(crop,(x,532))
sheet.save(O/'actual-komatsu-r8-r9-ordinary-comparison.jpg',quality=96)
rep={'scope':'R8 and R9 actual ordinary native P720, observed camera positions, same exact world/scene geometry. Old actual source ceiling points projected into new actual image and same source face identity verified by subpixel source rays. Relative luma is diagnostic under natural separately settled exposure. Manual visual review still required. Not universal absence of defects.','previousManifest':r0['manifestExpected'],'currentManifest':r1['manifestExpected'],'previousRawReportSHA256':sha0,'currentRawReportSHA256AtReview':sha1,'previousPhotoSHA256':photo0['sha256'],'currentPhotoSHA256':photo1['sha256'],'priorFraming':f0['highNativePFraming'],'newFraming':f1['highNativePFraming'],'currentRealMeterWitness':f1['highMeterAdaptationWitness'],'projectedPoints':rows,'sameReceiverConfirmedCount':sum(x['sameReceiverConfirmed']for x in rows),'diagnosticPairedLumaRatios':pairs,'requiresManualVisualJudgment':True};(O/'actual-komatsu-r8-r9-source-review.json').write_text(json.dumps(rep,indent=2));print(json.dumps({'sameSource':rep['sameReceiverConfirmedCount'],'sampleCount':len(rows),'pairs':pairs,'eyeDelta':f1['highNativePFraming']['eyeDistanceM'],'angle':f1['highNativePFraming']['cameraAngleRad']},indent=1))
