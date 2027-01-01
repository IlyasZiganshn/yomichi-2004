"""Reversible exact-geometry contact fixes for R2 non-architecture props.
No renderer/depth bias, all retained material/texture bindings / binary prefixes.
"""
from pathlib import Path
import numpy as np,json,struct,hashlib,math,copy,argparse
from scipy.spatial import ConvexHull
from mesh_doc import read,acc,prims,cross,inst,mat
P=Path(__file__).resolve().parent
SHA=lambda x:hashlib.sha256(x).hexdigest()
def pack(j,b):
 j['buffers'][0]['byteLength']=len(b)
 raw=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();raw+=b' '*((-len(raw))%4);bb=bytes(b)+b'\0'*((-len(b))%4)
 return struct.pack('<4sIIII',b'glTF',2,28+len(raw)+len(bb),len(raw),0x4e4f534a)+raw+struct.pack('<II',len(bb),0x004e4942)+bb
def app(j,b,A,atype,component,target=None,extents=False):
 a=np.asarray(A);b.extend(b'\0'*((-len(b))%4));off=len(b);raw=a.tobytes();b.extend(raw)
 vi=len(j['bufferViews']);bv={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
 if target:bv['target']=target
 j['bufferViews'].append(bv);n=a.shape[0];ac={'bufferView':vi,'componentType':component,'count':n,'type':atype}
 if extents:
  q=a.reshape(n,-1);ac['min']=q.min(0).astype(float).tolist();ac['max']=q.max(0).astype(float).tolist()
 i=len(j['accessors']);j['accessors'].append(ac);return i
def float_attr(j,b,k):
 a=acc(j,b,k);q=j['accessors'][k];dt=a.dtype;a=a.astype('f8')
 if q.get('normalized') and np.issubdtype(dt,np.integer):a=np.clip(a/np.iinfo(dt).max,-1,1)
 return a
def replace_indices(j,b,q,I,removed):
 kept=I[~removed]
 assert len(kept)>0
 dt=np.dtype('<u2' if kept.max()<65536 else '<u4');q['indices']=app(j,b,kept.astype(dt).ravel(),'SCALAR',5123 if dt.itemsize==2 else 5125,34963)
 return len(kept)
def merge_fragments(j,b,q,I,removed,fragments,original):
 if not fragments:return replace_indices(j,b,q,I,removed),0
 # Our three clipped source primitives already use FLOAT attributes. Preserve
 # them byte-for-byte as the prefix of combined arrays; append only interpolated
 # fragment vertices and keep the same original draw/material primitive.
 assert all(j['accessors'][k]['componentType']==5126 and not j['accessors'][k].get('normalized') for k in q['attributes'].values())
 face_ids=np.array([f for f,w in fragments]);weights=np.array([w for f,w in fragments])
 assert np.isfinite(weights).all() and abs(weights.sum(2)-1).max()<1e-8 and weights.min()>-1e-7
 attrs={};vertex_count=None
 for name,k in q['attributes'].items():
  a=acc(j,original,k);vertex_count=len(a) if vertex_count is None else vertex_count;assert len(a)==vertex_count
  data=np.einsum('nij,njk->nik',weights,a.astype('f8')[I[face_ids]])
  if name=='NORMAL':data/=np.maximum(np.linalg.norm(data,axis=2,keepdims=True),1e-15)
  if name=='TANGENT':
   data[:,:,:3]/=np.maximum(np.linalg.norm(data[:,:,:3],axis=2,keepdims=True),1e-15);data[:,:,3]=np.sign(data[:,:,3])
  data=data.reshape(-1,data.shape[2]).astype('<f4');combined=np.concatenate([a.astype('<f4',copy=False),data])
  assert combined[:len(a)].tobytes()==a.astype('<f4',copy=False).tobytes()
  attrs[name]=app(j,b,combined,j['accessors'][k]['type'],5126,34962,name=='POSITION')
 tail=(np.arange(len(fragments)*3)+vertex_count).reshape(-1,3)
 indices=np.concatenate([I[~removed],tail]);dt=np.dtype('<u2' if indices.max()<65536 else '<u4')
 q['attributes']=attrs;q['indices']=app(j,b,indices.astype(dt).ravel(),'SCALAR',5123 if dt.itemsize==2 else 5125,34963)
 return len(I[~removed]),len(fragments)
def area2(x):return abs(float(np.dot(x[:,0],np.roll(x[:,1],-1))-np.dot(x[:,1],np.roll(x[:,0],-1))))*.5 if len(x)>=3 else 0.
def hull(v):
 x=np.unique(np.round(v,10),axis=0);return x[ConvexHull(x).vertices]
def clip_half(poly,T,a,b,inside=True):
 if len(poly)==0:return poly
 e=b-a;xy=poly@T;d=e[0]*(xy[:,1]-a[1])-e[1]*(xy[:,0]-a[0]);d=d if inside else -d
 out=[]
 for i in range(len(poly)):
  j=(i+1)%len(poly);x,y=poly[i],poly[j];u,v=d[i],d[j];aok=u>=-1e-11;bok=v>=-1e-11
  if aok:out.append(x)
  if aok!=bok:
   t=u/(u-v);out.append(x+(y-x)*t)
 if not out:return np.empty((0,3))
 r=np.array(out);keep=np.linalg.norm(r-np.roll(r,1,axis=0),axis=1)>1e-10
 return r[keep]
def cut_poly(poly,T,cutter):
 # Confirm positive intersection before partitioning: unaffected tris remain exact.
 inter=poly
 for a,b in zip(cutter,np.roll(cutter,-1,axis=0)):
  inter=clip_half(inter,T,a,b)
  if len(inter)<3:return [poly],0.
 removed=area2(inter@T)
 if removed<1e-10:return [poly],0.
 remain=poly;pieces=[]
 for a,b in zip(cutter,np.roll(cutter,-1,axis=0)):
  outside=clip_half(remain,T,a,b,False)
  if len(outside)>=3 and area2(outside@T)>1e-10:pieces.append(outside)
  remain=clip_half(remain,T,a,b,True)
  if len(remain)<3:break
 assert abs(area2(poly@T)-removed-sum(area2(x@T) for x in pieces))<1e-8
 return pieces,removed
def tri_fragments(T,cutters):
 XY=T[:,[0,2]];pieces=[np.eye(3)];areas={}
 for name,C in cutters:
  if np.any(XY.max(0)<C.min(0)-1e-10) or np.any(C.max(0)<XY.min(0)-1e-10):continue
  pp=[];ar=0.
  for x in pieces:
   v,d=cut_poly(x,XY,C);ar+=d;pp.extend(v)
  pieces=pp
  if ar>1e-10:areas[name]=areas.get(name,0)+ar
  if not pieces:break
 if not areas:return None,{}
 ws=[]
 for x in pieces:
  for i in range(1,len(x)-1):
   a=x[[0,i,i+1]]
   if area2(a@XY)>1e-10:ws.append(a)
 assert abs(area2(XY)-sum(areas.values())-sum(area2(w@XY) for w in ws))<1e-8
 return ws,areas
def edit(model,raw,output,choose):
 j,b=read(raw);original=bytes(b);oldmats=copy.deepcopy(j.get('materials'));oldimg=copy.deepcopy(j.get('images'));details=[]
 pp=list(prims(j,b))
 for n,me,pi,q,Ps,I,T,M in pp:
  result=choose(n,me,pi,q,Ps,I,T,M,j,b)
  if result is None:continue
  removed,fragments,more=result
  if not removed.any():continue
  kept,added=merge_fragments(j,b,q,I,removed,fragments,original)
  details.append({'node':n,'primitive':pi,'before':len(I),'removed':int(removed.sum()),'addedFragments':added,'after':kept+added,**more})
 assert details and j.get('materials')==oldmats and j.get('images')==oldimg and bytes(b[:len(original)])==original
 data=pack(j,b);output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(data)
 return {'model':model,'input':str(raw.name),'sourceSHA256':SHA(raw.read_bytes()),'outputSHA256':SHA(data),'bytes':len(data),'parts':details,'retainedOriginalBinaryPrefix':True,'materialsImagesIdentical':True}
def remove_caps(model,raw,output,fn):
 def select(n,me,pi,q,P,I,T,M,j,b):
  N,A=cross(T);sel=fn(pi,q,T,N)
  return (sel,[],{'removedAreaM2':float(A[sel].sum()),'removedFaces':np.flatnonzero(sel).tolist()})
 return edit(model,raw,output,select)
def get(j,b,matid=None):
 return np.concatenate([q[6] for q in prims(j,b) if matid is None or q[3].get('material')==matid])
def build(root,out):
 R=root/'imports';pl=json.load(open(R/'placements.json'));mods={q['id']:q['url'] for q in pl['models']};qinst=pl['instances']
 def model(mid):return R/mods[mid]
 def dst(mid):return out/mods[mid]
 results=[]
 pole=model('municipal-pole');j,b=read(pole);T=get(j,b);N,A=cross(T);top=(abs(T[:,:,1]).max(1)<1e-7)&(N[:,1]>.99995);bottom=(abs(T[:,:,1]).max(1)<1e-7)&(N[:,1]<-.99995)
 outer=hull(T[top].reshape(-1,3)[:,[0,2]]);inner=hull(T[bottom].reshape(-1,3)[:,[0,2]])
 assert top.sum()==bottom.sum()==14 and abs(area2(outer)-A[top].sum())<1e-7 and abs(area2(inner)-A[bottom].sum())<1e-7
 def poleselect(n,me,pi,q,P,I,T,M,j,b):
  assert pi==0 and len(T)==1216;N,A=cross(T);gone=bottom.copy();fragments=[];removedArea=0.
  for i in np.flatnonzero(top):
   ws,ar=tri_fragments(T[i],[('shaft contact',inner)])
   if ws is not None:gone[i]=True;fragments.extend((i,w) for w in ws);removedArea+=sum(ar.values())
  assert abs(removedArea-area2(inner))<1e-7
  return gone,fragments,{'foundationFootprintAreaM2':area2(outer),'shaftInteriorRemovedAreaM2':removedArea,'shaftBottomRemoved':int(bottom.sum()),'outerVertices':outer.tolist(),'innerVertices':inner.tolist()}
 results.append(edit('municipal-pole',pole,dst('municipal-pole'),poleselect))
 booth=model('green-booth');jb,bb=read(booth);TB=get(jb,bb,0);NB,AB=cross(TB);floor=(abs(TB[:,:,1]-.05).max(1)<1e-7)&(NB[:,1]>.99995);assert floor.sum()==2
 boothFloor=hull(TB[floor].reshape(-1,3)[:,[0,2]])
 assert abs(area2(boothFloor)-AB[floor].sum())<1e-7
 Rroad=model('district-road');jr,br=read(Rroad);foot=get(jr,br,3);gully=get(jr,br,1)
 cutSpecs=[]
 for i,v in enumerate(qinst):
  if v['model'] not in ('municipal-pole','green-booth'):continue
  X=inst(v)
  flat=outer if v['model']=='municipal-pole' else boothFloor;y0=0 if v['model']=='municipal-pole' else .05
  W=np.c_[flat[:,0],np.full(len(flat),y0),flat[:,1]]@X[:3,:3].T+X[:3,3]
  cutSpecs.append((f"{v['model']}/{i}",hull(W[:,[0,2]]),float(W[0,1])))
 roadArea={};roadAdded=[]
 def roadselect(n,me,pi,q,P,I,T,M,j,b):
  if q.get('material')!=3:return None
  N,A=cross(T);gone=np.zeros(len(T),bool);frags=[];oldArea=0.;newArea=0.
  for i in range(len(T)):
   if N[i,1]<.99995:continue
   cs=[(name,C) for name,C,y in cutSpecs if abs(T[i,:,1]-y).max()<.00002]
   ws,ar=tri_fragments(T[i],cs)
   if ws is None:continue
   gone[i]=True;oldArea+=A[i];newArea+=sum(area2(w@T[i][:,[0,2]]) for w in ws);frags.extend((i,w) for w in ws)
   for k,a in ar.items():roadArea[k]=roadArea.get(k,0.)+a
  assert abs(oldArea-newArea-sum(roadArea.values()))<1e-6
  return gone,frags,{'cutAreasM2':roadArea,'oldAffectedAreaM2':oldArea,'newAffectedAreaM2':newArea,'areaConservedWithoutOverlap':True}
 results.append(edit('district-road',Rroad,dst('district-road'),roadselect))
 # Remove only lower booth flange fragments actually covered by the measured
 # .084m gully lip, retaining the entire flush .085m upward booth floor.
 bi=next(i for i,v in enumerate(qinst) if v['model']=='green-booth');BX=inst(qinst[bi]);gbound=np.array([25.45,21.9]);gg=gully[(abs(gully[:,:,1]-.084).max(1)<.00002)&(gully[:,:,0].max(1)>24.95)&(gully[:,:,0].min(1)<25.95)&(gully[:,:,2].max(1)>21.4)&(gully[:,:,2].min(1)<22.98)]
 cs=[('actual gully',hull(t[:,[0,2]])) for t in gg if area2(t[:,[0,2]])>1e-10]
 def boothselect(n,me,pi,q,P,I,T,M,j,b):
  if pi!=0:return None
  W=T@BX[:3,:3].T+BX[:3,3];N,A=cross(W);sel=(N[:,1]<-.99995)&(abs(W[:,:,1]-.084).max(1)<.00002);gone=np.zeros(len(T),bool);frags=[];removed=0
  for i in np.flatnonzero(sel):
   ws,ar=tri_fragments(W[i],cs)
   if ws is None:continue
   gone[i]=True;frags.extend((i,w) for w in ws);removed+=sum(ar.values())
  return gone,frags,{'gullyCoveredFlangeAreaM2':removed,'floorTopRetained':True}
 results.append(edit('green-booth',booth,dst('green-booth'),boothselect))
 # Two original plant models remain untouched for the other instances.
 for mid,variant,matid in [('nature-planter','nature/planter-ground-contact.glb',1),('nature-potted-broadleaf','nature/potted-broadleaf-ground-contact.glb',1)]:
  results.append(remove_caps(mid,model(mid),out/variant,lambda pi,q,T,N:(q.get('material')==matid)&(N[:,1]<-.99995)&(abs(T[:,:,1]).max(1)<1e-7)))
 # Exact exposed bottoms: contact interface is supplied by the original table/shelf.
 for mid in ('hoshino-crt','camera-asahi-h2','camera-olympus-film','hoshino-parcel'):
  results.append(remove_caps(mid,model(mid),dst(mid),lambda pi,q,T,N:(N[:,1]<-.99995)&(T[:,:,1].min(1)<.00021)&(T[:,:,1].max(1)<.002)))
 # Scanned shop ground fragments duplicate the measured lower footway. Clip
 # only overlap in XZ on the floor interface, not any merchant's wall/geometry.
 sx=inst(next(x for x in qinst if x['model']=='ky-shop'));low=foot[(abs(foot[:,:,1]-.025).max(1)<.00002)&(foot[:,:,0].max(1)>29.8)&(foot[:,:,0].min(1)<33.1)&(foot[:,:,2].max(1)>19)&(foot[:,:,2].min(1)<22)]
 cc=[('exact footway',hull(x[:,[0,2]])) for x in low if area2(x[:,[0,2]])>1e-9]
 def shopselect(n,me,pi,q,P,I,T,M,j,b):
  W=T@sx[:3,:3].T+sx[:3,3];N,A=cross(W);v=W[:,:,1]-.025;sel=(N[:,1]>.99995)&(v.min(1)<=.00025)&(v.max(1)>=-.00025)&(abs(v).max(1)<.002);gone=np.zeros(len(T),bool);frags=[];removed=0.
  for i in np.flatnonzero(sel):
   ws,ar=tri_fragments(W[i],cc)
   if ws is None:continue
   gone[i]=True;frags.extend((i,w) for w in ws);removed+=sum(ar.values())
  return gone,frags,{'duplicateScannedFloorAreaM2':removed,'retainedPublicFootway':True}
 results.append(edit('ky-shop',model('ky-shop'),dst('ky-shop'),shopselect))
 # Physically anchor actual fence supports: post bottom .085m longer; bamboo
 # slat lower ends .020m longer, beyond maximum surveyed +.006331m cap gap.
 bp=model('garden-bamboo-screen');j,b=read(bp);n,me,pi,q,P0,I,T,M=list(prims(j,b))[0];assert np.max(abs(M-np.eye(4)))<1e-10
 N,A=cross(T);low=(N[:,1]<-.9999)&(T[:,:,1].max(1)<.04);keys={tuple(np.round(p.astype('f8'),7)) for p in P0[I[low]].reshape(-1,3)}
 mask=np.array([tuple(np.round(p.astype('f8'),7)) in keys for p in P0]);new=P0.copy();post=mask&(P0[:,1]<1e-5);slat=mask&~post;new[post,1]-=.085;new[slat,1]-=.020
 NN,AA=cross(new[I]);aff=np.any(mask[I],axis=1);angles=np.degrees(np.arccos(np.clip((N[aff]*NN[aff]).sum(1),-1,1)));assert angles.max()<.1 and AA.min()>1e-10
 q['attributes']['POSITION']=app(j,b,new.astype('<f4'),'VEC3',5126,34962,True);raw=pack(j,b);dst('garden-bamboo-screen').parent.mkdir(parents=True,exist_ok=True);dst('garden-bamboo-screen').write_bytes(raw)
 results.append({'model':'garden-bamboo-screen','sourceSHA256':SHA(bp.read_bytes()),'outputSHA256':SHA(raw),'bytes':len(raw),'postVerticesExtended':int(post.sum()),'slatVerticesExtended':int(slat.sum()),'postExtensionM':.085,'slatExtensionM':.020,'affectedFaces':int(aff.sum()),'maxFaceNormalChangeDegrees':float(angles.max()),'topologyAndMaterialsUnchanged':True})
 # Store exact old/new instance records and collider. Source row model change
 # uses new variant; no unrelated reused model placement is mutated.
 oldP=copy.deepcopy(qinst[266]);oldH=copy.deepcopy(qinst[267]);assert oldP['model']=='nature-planter' and oldH['model']=='nature-potted-broadleaf'
 newP={**oldP,'model':'nature-planter-ground-contact','position':[37.725,.085,26.555]};newH={**oldH,'model':'nature-potted-broadleaf-ground-contact'}
 bbox0=np.array([37.35729763,26.38898288]);bbox1=np.array([38.09270236,26.72101705]);center=(bbox0+bbox1)/2;size=bbox1-bbox0
 collider=[float(center[0]),float(center[1]),float(size[0]),float(size[1]),.294,.085,'Trading alley | actual planted trough']
 w=json.load(open(root/'world.json'));assert not any(s[-1]==collider[-1] for s in w['solids'])
 # Longitudinal corridor on ordinary street side, no capsule occlusion.
 def clearance(x,z,solids):
  d=[]
  for s in solids:
   if s[4]<=.24 or s[5]>=1.6:continue
   dx=max(0,abs(x-s[0])-s[2]/2);dz=max(0,abs(z-s[1])-s[3]/2);d.append(math.hypot(dx,dz))
  return min(d)
 corridor=[clearance(x,25.30,w['solids']+[collider]) for x in np.linspace(36.5,40.2,149)]
 assert min(corridor)>.21
 for a in results:
  mid=a['model'];a['sourceRel']=mods[mid];a['outputRel']={'nature-planter':'nature/planter-ground-contact.glb','nature-potted-broadleaf':'nature/potted-broadleaf-ground-contact.glb'}.get(mid,mods[mid])
 proof={'baseRoot':str(root),'sourcePlacementSHA256':SHA((R/'placements.json').read_bytes()),'assets':results,'variantModels':[{'id':'nature-planter-ground-contact','url':'nature/planter-ground-contact.glb'},{'id':'nature-potted-broadleaf-ground-contact','url':'nature/potted-broadleaf-ground-contact.glb'}],'instanceChanges':[{'old':oldP,'new':newP},{'old':oldH,'new':newH}],'newCollider':collider,'planterMeasuredDisplacementM':float(np.linalg.norm(np.array(newP['position'])-np.array(oldP['position']))),'actualPlanterCollarMinDistanceM':.02502761584883663,'playerCapsuleRadiusM':.21,'corridorSampleCount':len(corridor),'corridorMinClearanceM':min(corridor),'noPositionChangesOtherThanPlanterAndPhysicalBambooAnchoring':True}
 return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);r=build(a.root.resolve(),a.out.resolve());(P/'contact-proof.json').write_text(json.dumps(r,indent=2)+'\n')
 for x in r['assets']:print(x['model'],x['outputSHA256'],[(p['removed'],p['addedFragments']) for p in x.get('parts',[])])
 print('relocated planter',r['instanceChanges'][0]['new']['position'],'corridor',r['corridorMinClearanceM'])
