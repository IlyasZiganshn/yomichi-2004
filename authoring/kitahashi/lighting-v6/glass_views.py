#!/usr/bin/env python3
"""Generate matched normal vs grazing camera poses for actual approved open glass source panes.
No synthetic geometry/painted reflection. Source exterior point must be on the existing walk
collision geometry. Optional source tags mandatory for actual final proof; preflight can inspect exact source names.
"""
from pathlib import Path
import argparse,json,math,hashlib,gzip,struct
import numpy as np
from audit_emitters import decode,av,mat,placement
REG={'aki-hoshino':('Hoshino fixed display / single actual dielectric surface',4),'arch-kyoto-gate':('Recess glass',48)}
def rt(c,ior,tau):
 c=abs(c);ct=math.sqrt(1-(1-c*c)/(ior*ior));F=.5*((c-ior*ct)/(c+ior*ct))**2+.5*((ior*c-ct)/(ior*c+ct))**2;A=math.exp(-tau/ct);dd=1-F*F*A*A;return [F+(1-F)**2*F*A*A/dd,(1-F)**2*A/dd]
def iswalk(w,x,z):
 if x<-16 or x>16 or z<-44 or z>25.75:
  ok=False
  for a,b in zip(w['walkLoop'][:-1],w['walkLoop'][1:]):
   p=np.array(a);q=np.array(b)-p;t=np.clip((np.array([x,z])-p)@q/max(1e-8,q@q),0,1);ok|=np.linalg.norm(np.array([x,z])-(p+t*q))<3.65
  if not ok:ok=any(math.hypot(x-a,z-b)<r for a,b,r in w['extraWalk'])
  if not ok:return False
 return not any(q[5]<1.6 and q[4]>.24 and abs(x-q[0])<q[2]/2+.21 and abs(z-q[1])<q[3]/2+.21 for q in w['solids'])
def mixed_ranges(raw,doc):
 # Same children-first model-instance primitive order as pack_mixed, exact original legacy prefix.
 old=np.frombuffer(gzip.decompress((raw/'scene.bin.gz').read_bytes()),dtype=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('rest','u1',12)])).reshape(-1,3)
 # The old scene stride is 28 bytes, this restricted read uses all exact triangle flags.
 start=int((old['flag'][:,0]!=-1).sum());ranges={}
 for row in doc['models']:
  j,_=decode(raw/'imports'/row['url']);chunks=[]
  def walk(i):
   n=j['nodes'][i]
   for c in n.get('children',[]):walk(c)
   if 'mesh'in n:
    for pi,p in enumerate(j['meshes'][n['mesh']]['primitives']):
     count=j['accessors'][p.get('indices',p['attributes']['POSITION'])]['count'];m=p.get('mode',4);count=count//3 if m==4 else count-2;chunks.append((i,n['mesh'],pi,count))
  for i in j['scenes'][j.get('scene',0)]['nodes']:walk(i)
  for idx,o in enumerate(doc['instances']):
   if o['model']!=row['id']:continue
   for i,mi,pi,count in chunks:ranges[(idx,row['id'],i,mi,pi)]=start;start+=count
 return ranges,start

def run(raw,out,preflight,jobsPath=None):
 d=json.loads((raw/'imports/placements.json').read_text());w=json.loads((raw/'world.json').read_text());res=[];ranges,total=mixed_ranges(raw,d)
 for name,(label,count) in REG.items():
  row=next(q for q in d['models'] if q['id']==name);j,b=decode(raw/'imports'/row['url']);mi,m=next((i,m)for i,m in enumerate(j['materials']) if m.get('name')==label);tag=m.get('extras',{}).get('yomichiDielectric')
  if not tag:
   assert preflight,'real source tags required';alpha=m['pbrMetallicRoughness']['baseColorFactor'][3];ior=1.5;f=((ior-1)/(ior+1))**2;T=min((1-f)/(1+f),1-alpha);D=(1-f)**2;tau=-math.log(min(1,2*T/(D+math.sqrt(D*D+4*T*T*f*f))))
  else:ior=tag['ior'];tau=tag['opticalDepth'][0]
  candidates=[]
  for idx,inst in enumerate(d['instances']):
   if inst['model']!=name:continue
   def walk(i,M):
    n=j['nodes'][i];X=M@mat(n)
    if 'mesh'in n:
     for pi,p in enumerate(j['meshes'][n['mesh']]['primitives']):
      if p.get('material')!=mi:continue
      P=av(j,b,p['attributes']['POSITION']);I=av(j,b,p['indices']).reshape(-1,3);T=P[I]@X[:3,:3].T+X[:3,3];assert len(T)==count*2
      for k in range(0,len(T),2):
       c=T[k:k+2].mean(axis=(0,1));N=np.cross(T[k,1]-T[k,0],T[k,2]-T[k,0]);N/=np.linalg.norm(N)
       if abs(N[1])>.2 or not (.8<c[1]<2.3):continue
       tangent=np.array([N[2],0,-N[0]]);pairs={}
       for case,dists,slides in [('normal',[1.6,2.0,2.5],[0]),('grazing',[.55,.7,.85],[2.6,-2.6,3.2,-3.2,3.8,-3.8])]:
        pset=[]
        for dist in dists:
         for slide in slides:
          P=c+N*dist+tangent*slide;P[1]=1.605
          if not iswalk(w,P[0],P[2]):continue
          v=P-c;dd=np.linalg.norm(v);cos=abs(v@N/dd);angle=math.degrees(math.acos(min(1,cos)))
          if (case=='normal' and angle>12)or(case=='grazing' and not(68<angle<83)):continue
          look=c-P;yaw=math.atan2(look[0],-look[2]);pitch=math.atan2(look[1],math.hypot(look[0],look[2]));pset.append({'pose':[float(P[0]),float(P[2]),yaw,pitch],'eye':P.tolist(),'target':c.tolist(),'incidenceDegrees':angle,'distanceM':dd,'macroRT':rt(cos,ior,tau)})
        if pset:pairs[case]=pset[0]
       if len(pairs)==2:candidates.append({'modelId':name,'materialName':label,'instanceIndex':idx,'nodeIndex':i,'meshIndex':n['mesh'],'primitiveIndex':pi,'sheetOrdinal':k//2,'worldNormal':N.tolist(),'worldCenter':c.tolist(),'sourceTagPresent':bool(tag),'mixedFaceIds':[ranges[(idx,name,i,n['mesh'],pi)]+k,ranges[(idx,name,i,n['mesh'],pi)]+k+1],'views':pairs})
    for ch in n.get('children',[]):walk(ch,X)
   for i in j['scenes'][j.get('scene',0)]['nodes']:walk(i,placement(inst))
  # Choose 3 candidate pairs per actual source model, distinct real panes.
  res.extend(candidates[:3]);print(name,'matched valid-pose pairs',len(candidates))
 q={'status':'POSE_PREFLIGHT' if preflight else 'SOURCE_POSES_READY','placementsSHA256':hashlib.sha256((raw/'imports/placements.json').read_bytes()).hexdigest(),'expectedMixedFaces':total,'pairs':res};
 if jobsPath:
  assert not preflight,'native ray jobs require actual tagged geometry';records=[]
  for z in res:
   for case in ['normal','grazing']:
    a=z['views'][case];records.append((a['eye'],a['target'],*z['mixedFaceIds']));a['jobIndex']=len(records)-1
  dtype=np.dtype([('eye','<f4',3),('target','<f4',3),('f0','<i4'),('f1','<i4')]);assert dtype.itemsize==32;np.array(records,dtype=dtype).tofile(jobsPath);q['jobsSHA256']=hashlib.sha256(jobsPath.read_bytes()).hexdigest()
 out.write_text(json.dumps(q,indent=2));return q
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('out',type=Path);p.add_argument('--preflight',action='store_true');p.add_argument('--native-jobs',type=Path);q=p.parse_args();run(q.raw,q.out,q.preflight,q.native_jobs)
