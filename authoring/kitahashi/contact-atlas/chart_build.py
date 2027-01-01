"""Metric world-planar chart builder. No ray bake, no source geometry changes.
Output only derived GLB overlays and exact physical texel jobs for next freeze."""
import argparse,math,json
from pathlib import Path
from collections import defaultdict
import numpy as np
import chart_common as C
MATERIALS={
'aki-hoshino':['Scanned plaster','Scanned timber','MAT_KK_Final_facade-copper-ground_granite','MAT_KK_Final_facade-copper-ground_slat','MAT_KK_Final_structure-upper_timber_in'],
'aki-komatsu':['Scanned stucco','Scanned plaster','MAT_PF_Final_building_mortar','MAT_PF_Final_building_wood','MAT_PF_Final_building_paper','MAT_PF_Final_building_green','MAT_PF_Final_building_white','MAT_PF_Final_building_painted'],
'aki-moriyama':['MAT_KB_T_structure-frame_wood','MAT_KB_T_structure-frame_plywood','MAT_KB_T_structure-frame_white_metal','MAT_KB_T_structure-frame_primer','MAT_KB_T_structure-frame_galv','MAT_KB_T_shutter-open_shutter','MAT_KB_T_roof-tin_roof_tin'],
'aki-weaver':['Scanned timber','Scanned stucco','MAT_HSR_T_structure-ground_door','MAT_HSR_T_facade-clapboard-ground_clap','MAT_RoomFusuma_yukimi-shoji-closed','MAT_RoomFusuma_fusuma-ranma-closed'],
'aki-tada':['MAT_HTB_T_storey-1_white','MAT_HTB_T_storey-1_oak','MAT_HTB_T_storey-1_wall','Scanned stucco','Scanned timber']}
PREFIX=dict(zip(MATERIALS,['Hoshino','Komatsu','Moriyama','Weaver','Tada']))
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def cr(a,b):return a[0]*b[1]-a[1]*b[0]
def cliparea(A,B):
 if cr(B[1]-B[0],B[2]-B[0])<0:B=B[::-1]
 poly=list(A)
 for a,b in zip(B,np.roll(B,-1,axis=0)):
  if not poly:return 0.
  edge=b-a;new=[]
  for p,q in zip(poly,poly[1:]+poly[:1]):
   u=cr(edge,p-a);v=cr(edge,q-a);ip=u>=-1e-12;iq=v>=-1e-12
   if ip:new.append(p)
   if ip!=iq:new.append(p+(q-p)*(u/(u-v)))
  poly=new
 return abs(sum(cr(p,q)for p,q in zip(poly,poly[1:]+poly[:1])))*.5 if len(poly)>2 else 0.
def no_overlaps(X):
 buckets=defaultdict(list);checked=set()
 for i,T in enumerate(X):
  a=np.floor(T.min(0)/.25).astype(int);b=np.floor(T.max(0)/.25).astype(int)
  for y in range(a[1],b[1]+1):
   for x in range(a[0],b[0]+1):
    for j in buckets[x,y]:
     k=(i,j)
     if k in checked:continue
     checked.add(k)
     if cliparea(T,X[j])>1e-8:return False
    buckets[x,y].append(i)
 return True
def candidate_groups(T):
 par=list(range(len(T)));seen={}
 def root(i):
  while par[i]!=i:par[i]=par[par[i]];i=par[i]
  return i
 for i,t in enumerate(T):
  g=t['G'];P=t['P'];N=t['N'];k=tuple(np.rint(g/.0005).astype('i8'))+(int(round(float(g@P[0])/.0005)),t['rear'])
  v=[tuple(np.r_[np.rint(p/5e-5),np.rint(n/1e-4)].astype('i8'))for p,n in zip(P,N)]
  for a,b in [(0,1),(1,2),(2,0)]:
   q=(k,tuple(sorted([v[a],v[b]])))
   if q in seen:par[root(i)]=root(seen[q])
   else:seen[q]=i
 groups=defaultdict(list)
 for i in range(len(T)):groups[root(i)].append(T[i])
 return list(groups.values())
def make_chart(T,obs,h):
 P=np.array([t['P']for t in T]);G=np.array([t['G']for t in T]);g=norm(G.mean(0));p=P.reshape(-1,3);area=sum(t['area']for t in T)
 if area<.35 or np.max(abs((p-p[0])@g))>.0005 or np.min(G@g)<math.cos(math.radians(.1)):return None
 u=norm(np.cross(np.eye(3)[np.argmin(abs(g))],g));v=np.cross(g,u);basis=np.array([u,v]);X=P@basis.T;lo=X.reshape(-1,2).min(0);hi=X.reshape(-1,2).max(0)
 if min(hi-lo)<.1 or not no_overlaps(X):return None
 e=obs@basis.T;dn=(obs-p[0])@g;dist=np.sqrt(dn*dn+(np.maximum(np.maximum(lo-e,e-hi),0)**2).sum(1))
 eyes={0:obs[(dn>.08)&(dist<4.5)].tolist(),1:obs[(dn<-.08)&(dist<4.5)].tolist() if all(t['rear']for t in T) else []};sides=[z for z in (0,1)if eyes[z]]
 if not sides:return None
 origin=np.floor(lo/h).astype(int)-2;end=np.ceil(hi/h).astype(int)+2;size=end-origin;cells={}
 for i,t in enumerate(T):
  Q=X[i]/h;low=np.ceil(Q.min(0)-.5).astype(int);high=np.floor(Q.max(0)-.5).astype(int);A=(Q[1:]-Q[0]).T;det=np.linalg.det(A)
  if abs(det)<1e-14:continue
  inv=np.linalg.inv(A)
  for yy in range(low[1],high[1]+1):
   for xx in range(low[0],high[0]+1):
    a=inv@(np.array([xx+.5,yy+.5])-Q[0]);w=np.r_[1-a.sum(),a]
    if w.min()<-1e-8 or w.max()>1+1e-8:continue
    k=(xx-origin[0],yy-origin[1]);assert 0<=k[0]<size[0] and 0<=k[1]<size[1]
    assert k not in cells or w.min()<=1e-8 or cells[k][1].min()<=1e-8,'interior texel overlap'
    if k not in cells:cells[k]=(i,w)
 if not cells:return None
 return {'basis':basis.tolist(),'origin':origin.tolist(),'size':size.tolist(),'pitch':h,'area':area,'sides':sides,'eyes':{str(s):eyes[s]for s in sides},'triangles':T,'cells':cells}
def pack(charts):
 area=sum(np.prod(q['size'])for q in charts);maxw=max(q['size'][0]for q in charts)
 W=2**math.ceil(math.log2(max(256,maxw,math.sqrt(area))));assert W<=2048;x=y=height=0
 for q in sorted(charts,key=lambda q:(-q['size'][1],-q['size'][0],q['id'])):
  w,h=q['size']
  if x+w>W:x=0;y+=height;height=0
  q['offset']=[x,y];x+=w;height=max(height,h)
 H=y+height;assert W*H*16<=32*1024*1024;return W,H
def main():
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 D=a.raw.resolve();O=a.out.resolve();assert D!=O and not O.exists();O.mkdir(parents=True)
 doc=json.loads((D/'imports/placements.json').read_text());world=json.loads((D/'world.json').read_text());models={m['id']:m for m in doc['models']}
 assert all('adaptedSourceSha256'not in m for m in models.values()),'source authored GLBs required, not cooked runtime'
 legacy,total,rr=C.ranges(D,doc);allDraws={};charts=[];rejectedGroups=0
 for model,labels in MATERIALS.items():
  obs=np.array([q['position']for q in world['captureSites']if q['label'].startswith(PREFIX[model]) and (model!='aki-tada'or 'upper family' not in q['label'])],float);assert len(obs)
  if model=='aki-hoshino':obs=np.r_[obs,[[4.47,1.605,6.32],[5.0,1.605,6.2],[6.3,1.58,5.2]]]
  chosen=[(i,o)for i,o in enumerate(doc['instances'])if o['model']==model];assert len(chosen)==1;(idx,ob),=chosen
  source=D/'imports'/models[model]['url'];j,b=C.S.decode(source);draws={};T=[]
  for ni,mi,pi,pr,X in C.chunks(j,C.S.trs(ob)):
   mat=j['materials'][pr['material']]if 'material'in pr else {};label=mat.get('name','')
   if label not in labels:continue
   assert 'skin'not in j['nodes'][ni] and mat.get('alphaMode','OPAQUE')=='OPAQUE' and 'KHR_materials_unlit' not in mat.get('extensions',{}) and pr.get('mode',4)==4 and 'targets'not in pr
   key=(idx,model,ni,mi,pi);I=C.S.triangle_indices(j,b,pr).astype('i8')
   P0=C.S.av(j,b,pr['attributes']['POSITION']).astype(float);N0=C.S.av(j,b,pr['attributes']['NORMAL']).astype(float)
   A=X[:3,:3];det=np.linalg.det(A);assert abs(det)>1e-12;W=P0@A.T+X[:3,3];N=norm(N0@np.linalg.inv(A));J=I if det>0 else I[:,[0,2,1]]
   P=W[J];NS=N[J];cross=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);area=np.linalg.norm(cross,axis=1)*.5;G=norm(cross)
   eligible=(area>1e-9)&(np.min(np.sum(NS*G[:,None],axis=-1),axis=1)>math.cos(math.radians(5)))
   if model=='aki-hoshino':eligible&=P[...,1].max(1)<=3.155
   base,count=rr[key];assert count==len(I);draws[key]={'I':I,'W':W,'chart':np.full(len(I),-1,'i4')}
   for k in np.flatnonzero(eligible):T.append({'draw':list(key),'ordinal':int(k),'face':base+int(k),'P':P[k],'N':NS[k],'G':G[k],'area':float(area[k]),'material':label,'rear':bool(mat.get('doubleSided',False) and label.startswith('MAT_RoomFusuma'))})
  for group in candidate_groups(T):
   q=make_chart(group,obs,.075 if model=='aki-hoshino' else .10)
   if q is None:rejectedGroups+=1;continue
   q['id']=len(charts);q['modelId']=model
   for t in group:draws[tuple(t['draw'])]['chart'][t['ordinal']]=q['id']
   charts.append(q)
  allDraws[model]=draws
 assert charts and any(q['modelId']=='aki-hoshino' and q['area']>40 and q['sides']==[0] for q in charts),'actual public Hoshino ceiling not selected'
 W,H=pack(charts);texmap=np.full((2,H,W),-1,'<i4');jobs=[];weld={};vis=[];visGroups=[]
 for q in charts:
  cells=sorted(q['cells'].items());offset=q['offset'];sides=q['sides'];T=q['triangles']
  for side in sides:
   sign=1 if side==0 else -1;start=len(vis)
   for n in np.unique(np.linspace(0,len(cells)-1,min(12,len(cells))).astype(int)):
    (_, (i,bary))=cells[n];tri=T[i];pos=bary@tri['P']
    for eye in q['eyes'][str(side)]:vis.append((eye,pos,tri['face']))
   visGroups.append({'chart':q['id'],'side':side,'offset':start,'count':len(vis)-start});assert len(vis)>start
   for (x,y),(i,bary) in cells:
    t=T[i];P=bary@t['P'];Ng=sign*t['G'];Ns=sign*norm(bary@t['N'])
    key=tuple(np.r_[np.rint(P/5e-5),np.rint(Ng/1e-4),np.rint(Ns/1e-4)].astype('i8'))
    if key not in weld:weld[key]=len(jobs);jobs.append((P,Ng,Ns,t['face']))
    yy=offset[1]+y;xx=offset[0]+x;assert texmap[side,yy,xx]<0;texmap[side,yy,xx]=weld[key]
  del q['cells']
  for t in T:
   for k in ('P','N','G'):t[k]=t[k].tolist()
 assert 0<len(jobs)<=160000,'bounded P0 pilot receiver count changed';assert len(vis)<=200000
 np.array(jobs,dtype=C.JOB).tofile(O/'texel-jobs.bin');np.array(vis,dtype=C.VIS).tofile(O/'visibility-jobs.bin');texmap.tofile(O/'texel-map.bin')
 placementsHash=C.SHA((D/'imports/placements.json').read_bytes());layoutKey=C.SHA(C.enc({'width':W,'height':H,'charts':charts,'placementsSHA256':placementsHash}));entries=[];lineage={}
 for model,draws in allDraws.items():
  if not any(np.any(d['chart']>=0)for d in draws.values()):continue
  row=models[model];es,receipt=C.derive(D/'imports'/row['url'],O/'imports'/row['url'],draws,charts,W,H,layoutKey);entries.extend(es);lineage[model]=dict(receipt,url=row['url'])
 result={'version':1,'width':W,'height':H,'layers':2,'layoutKey':layoutKey,'placementSHA256':placementsHash,'legacyFaces':legacy,'expectedMixedFaces':total,'charts':charts,'entries':entries,'sourceLineage':lineage,'jobs':len(jobs),'visibilityGroups':visGroups,'rejectedGroups':rejectedGroups,'nativeInputSHA256':{k:C.SHA((O/k).read_bytes())for k in ['texel-jobs.bin','visibility-jobs.bin','texel-map.bin']},'status':'Candidate actual source charts; independent current BVH visibility and physical heldouts required'}
 (O/'chart-layout.json').write_bytes(C.enc(result));print('Candidate chart source',len(charts),'charts',len(jobs),'unique physical sides',W,H,'two-layer texels',W*H*2,'exact source triangle count',total)
if __name__=='__main__':main()
