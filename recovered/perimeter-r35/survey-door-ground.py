from pathlib import Path
import json,numpy as np,math
from shapely.geometry import LineString
from collections import Counter
D=Path('perimeter-r35');P=Path('r34-bake/day');cap=json.load(open(P/'capture-input.json'));T=np.memmap(P/'mixed.f32',dtype='<f4',mode='r').reshape(-1,12)[:,:9].reshape(-1,3,3);F=np.memmap(P/'face-info.bin',dtype=np.dtype([('mi','<i4'),('uv','<f4',(2,3,2)),('col','u1',(3,4)),('norm','i1',(3,4))]),mode='r');names=list(cap['byModel']);ends=np.cumsum(list(cap['byModel'].values()));assert ends[-1]==len(T)
# Interpret actual grass replacement material by exact GLB primitive face ordering.
k=names.index('r24-native-soil-replacement');start=0 if k==0 else int(ends[k-1]);stop=int(ends[k]);soilIDs=Counter(int(i)for i in F['mi'][start:stop]);grass=int(F['mi'][start]);print('soil material IDs',soilIDs,'grass',grass)
survey=json.load(open('facade-r31/horizon-receipt.json'))
roads=json.load(open('r28-architecture/edge-layout.json'))['roads'];lines=[(r,LineString(r['points']))for r in roads]
rows=[]
for block in survey:
 mid=block['modelId'];a=np.asarray(block['placement']['position']);houses=block['houses'];lo=np.min([np.asarray(h['centerLocal'])+a[[0,2]]-[h['width'],h['depth']]for h in houses],axis=0)-8;hi=np.max([np.asarray(h['centerLocal'])+a[[0,2]]+[h['width'],h['depth']]for h in houses],axis=0)+8
 ids=[]
 for st in range(0,len(T),250000):
  t=T[st:st+250000];m=(t[:,:,0].max(1)>=lo[0])&(t[:,:,0].min(1)<=hi[0])&(t[:,:,2].max(1)>=lo[1])&(t[:,:,2].min(1)<=hi[1]);ids.extend((st+np.flatnonzero(m)).tolist())
 I=np.array(ids);tri=T[I];A=tri[:,0];u=tri[:,1]-A;v=tri[:,2]-A;den=u[:,0]*v[:,2]-u[:,2]*v[:,0]
 def sample(x,z,base):
  dx=x-A[:,0];dz=z-A[:,2];ok=abs(den)>1e-8
  b=np.divide(dx*v[:,2]-dz*v[:,0],den,out=np.zeros(len(den)),where=ok);c=np.divide(u[:,0]*dz-u[:,2]*dx,den,out=np.zeros(len(den)),where=ok)
  Y=A[:,1]+b*u[:,1]+c*v[:,1];hit=ok&(b>=-1e-6)&(c>=-1e-6)&(b+c<=1+1e-6)&(Y<=base+.8)
  if not hit.any():return {'model':None}
  j=np.argmax(np.where(hit,Y,-1e6));i=int(I[j]);mid=names[int(np.searchsorted(ends,i,side='right'))];mi=int(F['mi'][i]);return {'model':mid,'materialIndex':mi,'y':float(Y[j]),'sourceGrass':mid=='r24-native-soil-replacement' and mi==grass,'relativeGroundY':float(Y[j]-base)}
 for h in houses:
  ang=math.radians(h['yaw']);M=np.array([[math.cos(ang),math.sin(ang)],[-math.sin(ang),math.cos(ang)]]);C=np.array(h['centerLocal'])+a[[0,2]];out=M@np.array([0.,1.]);right=M@np.array([1.,0.]);base=h['elevation']+a[1]
  for x0,x1,y0,y1,t in next(q['openings']for q in h['frontAndReturnOpenings']if q['side']==0 and q['story']==0):
   if t not in ('door','garage','shop'):continue
   E=C+M@np.array([(x0+x1)/2,h['bodyDepth']/2]);sampled=[]
   for m in [.35,.8,1.5,2.5,4.0]:
    for u0 in [-.25,0,.25]:
     q=sample(*(E+out*m+right*u0),base);sampled.append({'distanceM':m,'lateralM':u0,**q})
   near=[]
   for r,line in lines:
    pt=line.interpolate(line.project(__import__('shapely').geometry.Point(E)));n=np.array(pt.coords[0]);d0=np.linalg.norm(n-E);align=float(np.dot((n-E)/max(1e-6,d0),out));near.append((d0,r['name'],align,n.tolist(),r['width']))
   d0,road,alignment,nearest,width=min(near,key=lambda x:x[0]);rows.append({'block':mid,'house':h['name'],'constructionYear':h['constructionYear'],'style':h['brief'][0],'openingType':t,'entranceWorld':E.tolist(),'outward':out.tolist(),'baseY':base,'thresholdY':base+y0,'nearestKnownRoad':road,'roadDistanceM':float(d0),'roadAlignment':alignment,'nearestRoadPoint':nearest,'roadWidth':width,'sourceGrassHits':sum(q.get('sourceGrass',False)for q in sampled),'samples':sampled})
counts=Counter(r['block']for r in rows);print('doors',len(rows),counts)
for mid in counts:
 rr=[r for r in rows if r['block']==mid];print(mid,'grass>=8',sum(r['sourceGrassHits']>=8 for r in rr),'near aligned road',sum(r['roadDistanceM']<9 and r['roadAlignment']>.55 for r in rr))
q={'scope':'Survey-wide actual source R34 physical ground first-hit diagnosis outward from real front opening of each original surveyed horizon home; not a new layout. Source geometry includes draft paths/new vegetation but old physical light; use to target more coherent residential streets, avoiding imaginary entrances.','sourceInputDigest':cap['inputDigest'],'sourceGrassMaterialIndex':grass,'doors':rows}
(D/'R35-ENTRANCE-SURVEY.json').write_text(json.dumps(q,indent=2));print('total grass coverage >=8/15',sum(r['sourceGrassHits']>=8 for r in rows))
