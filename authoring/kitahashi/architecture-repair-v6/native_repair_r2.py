"""Conservative native architecture repair. Transform only explicit hidden structural layers and remove fully covered opposed box-contact faces.
No general mesh offsets/decals. Canonical triangle numbering, UV, color, normals, collisions/actions retained."""
import argparse,gzip,json,hashlib,collections
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parents[1];QA=D/'v6-p0-receipts/overlap-detailed.json';M=D/'manifests'
dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);sha=lambda b:hashlib.sha256(b).hexdigest()
def ld(path):return gzip.decompress(Path(path).read_bytes())
names=json.loads((M/'names.json').read_text());ids=np.frombuffer(ld(M/'ids.u16.gz'),'<u2')
def generate(base,out):
 data=ld(base);A=np.frombuffer(data,dt).reshape(-1,3);assert len(A)==len(ids)==406979
 old=A['p'];p=old.copy();flag=A['flag'][:,0].copy();ops=[];reasons=collections.defaultdict(list)
 def move(i,axis,v0,v1,reason):
  ix=np.where((ids==i)&(flag!=-1))[0];a=p[ix];k=abs(a[:,:,axis]-v0)<.000005
  assert k.any(),(i,names[i],axis,v0,reason)
  before=a.copy();a[:,:,axis][k]=v1;p[ix]=a;reasons[i].append(reason);ops.append(dict(id=i,owner=names[i],axis=axis,from_=v0,to=v1,vertices=int(k.sum()),reason=reason))
 # Nakatani: foundation was physically occupying nearly the entire finish flooring. Convert to actual 23mm wood surface on supporting raised foundation, retaining top level .326.
 move(1214,1,.065,.303,'Nakatani original finished cedar floor now true 23mm finish; top and walk height unchanged')
 move(1219,1,.326,.313,'Nakatani concealed concrete substrate ends 13mm below floor top and intersects only underside')
 for axis,v0,v1 in [(0,8.22,8.211),(2,-2.685,-2.676),(2,1.975,1.966)]:
  move(1219,axis,v0,v1,'Nakatani concrete substrate perimeter recessed nine millimeters from finished edge; no coplanar side skin')
 # Arakawa: analogous distinct finish layer, bottom/base exact overlap removed; independent native concrete plinth retained.
 move(1308,1,.065,.321,'Arakawa original floor top .346 retained; true 25mm timber finish')
 move(1313,1,.345,.332,'Arakawa concrete substrate below finished floor top')
 move(1313,0,-9.69,-9.681,'Arakawa substrate edge recessed nine millimeters beneath finish')
 # Two slab undersides at Imai exactly same plane but separate volumes; place structural apron bottoms below actual interior floor instead of duplicating it.
 move(431,1,.065,.053,'Imai long porch plinth underside below indoor finish underside; external top preserved')
 move(487,1,.065,.054,'Imai adjacent workshop slab underside stepped below indoor slab; workshop walk height unchanged')
 # Original threshold tops are identical to room tops: actual low transition caps need an 8mm step, retaining all player support/collision and aperture width.
 for i,v in [(345,.145),(530,.145),(874,.205),(973,.200)]:
  move(i,1,v,v+.008,'Real raised threshold finishing cap, 8mm relief, original room floor and entrance width unchanged')
 # Only the concealed top of ceiling duplicates timber tie, not the visible underside.
 move(884,1,5.2,5.188,'Morita concealed ceiling top below gable tie, visible underside at 5.1 unchanged')
 # Visible underfloor remains precisely .27; native timber overlaps original external wall faces only at hidden covered perimeter.
 for axis,v0,v1 in [(0,-20.85,-20.842),(2,-55.45,-55.442),(2,-48.35,-48.358)]:
  move(1747,axis,v0,v1,'Weaver interior floor edge moved 8mm inside thick 16–17cm opaque wall; no visible floor opening')
 move(1729,0,-20.14,-20.132,'Moriyama ceiling rear edge behind 140mm lime rear wall; exposed interior soffit untouched')
 # Actual source-backed Hoshino finish is the visible layer, former legacy solid is the substrate. Recess the recorded coincident boundary into its own wall, no removal of wall/collider.
 for i,ax,v0,v1 in [(104,1,.07,.062),(242,2,3.18,3.188),(244,2,3.18,3.188),(245,0,9.44,9.432),(247,0,3.66,3.668),(247,2,11.42,11.412),(248,2,11.42,11.412),(249,2,11.42,11.412),(255,2,11.42,11.412),(1231,2,-2.365,-2.373),(1354,0,-9.18,-9.172),(1729,2,-56.936,-56.944)]:
  move(i,ax,v0,v1,'Existing native core recessed from proved same-winding actual source-facing finish by 8mm; inner door, floor or visible ceiling levels kept')
 move(1219,1,.07,.058,'Concrete foundation bottom physically enters ground below separate source-concrete underside')
 # Native roof's actual decorative rake coating should sit outside the underlying old sugi substrate. Three explicit original fascia planes only.
 move(234,0,4.4,4.392,'R20 actual west rake mounted 8mm outside its overlapping substrate')
 move(235,0,11.33,11.338,'R20 actual east rake mounted 8mm outside its overlapping substrate')
 move(238,2,-50.38,-50.388,'R20 rear fascia mounted 8mm outside its overlapping substrate')
 # Partial underwall footprints were NOT eligible for face deletion: extend the structural support into the adjacent slab instead, without moving any floor top/collision.
 for i in [1407,1408,1409,1410]:
  move(i,1,.147,.137,'Moriyama opaque wall foot penetrates original 85mm slab by 10mm (partial contact), no visible floor-height change')
 for i in [1407,1409]:
  move(i,0,-20.14,-20.132,'Moriyama concealed native side edge recessed under actual outside sheet metal, preventing new slab side duplication')
 move(1259,1,.332,.322,'Nakatani partial casement wall foot embedded in original kitchen floor')
 for v0,v1 in [(-.005,.003),(1.965,1.957)]:
  move(1259,2,v0,v1,'Nakatani wall toe recessed from coincident slab side; covered by adjacent full-height wall return')
 move(1195,1,.24,.230,'Imai exposed low sill support embeds in original solid floor, top unchanged')
 move(907,0,-6.35,-6.342,'Morita joinery backing recessed 8mm behind actual preserved timber post')
 move(1256,2,1.825,1.833,'Nakatani native lime corner backing recessed from actual exposed timber post')
 # Identify actual closed axis-aligned opaque 12-triangle boxes. Grouping observed from original owner order, but validated in geometry, not guessed.
 def boxes(n):
  out=[];ix=np.flatnonzero((ids==n)&(flag!=-1))
  if len(ix)%12:return out
  for z in ix.reshape(-1,12):
   q=p[z].astype('f8');lo=q.min((0,1));hi=q.max((0,1))
   if (hi-lo<.003).any() or not ((abs(q-lo)<1e-5)|(abs(q-hi)<1e-5)).all():continue
   cross=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);ll=np.linalg.norm(cross,axis=1);N=cross/np.maximum(1e-12,ll[:,None]);fac={}
   if (ll<1e-9).any():continue
   for axis in range(3):
    for s in [-1,1]:
     v=lo[axis]if s<0 else hi[axis];sel=(abs(q[:,:,axis]-v)<1e-5).all(1)&(N[:,axis]*s>.9999)
     if sel.sum()!=2:break
     fp=np.delete(hi-lo,axis);area=float(np.prod(fp));covered=float(ll[sel].sum()*.5)
     if abs(covered-area)>max(1e-7,area*1e-5):break
     fac[axis,s]=z[sel].tolist()
   if len(fac)==6 and len(set(sum(fac.values(),[])))==12:out.append({'owner':n,'lo':lo,'hi':hi,'faces':fac,'all':z.tolist()})
  return out
 G=[r for r in json.loads(QA.read_text()) if r['priority']=='P0_VALIDATE_VISUAL'and r['sourceA']['kind']=='legacy'and r['sourceB']['kind']=='legacy'and r['opposedWinding']]
 # All contacts are original static architectural boxes, excluding explicitly dynamic objects or special effects.
 pairs=set((r['ownerA']-1,r['ownerB']-1)for r in G if not any(k in (r['sourceA']['label']+' '+r['sourceB']['label']).lower()for k in ('pump','train','lever','bell','signal','shutter','wheel','rail crossing','motor','bicycle')))
 cache={n:boxes(n)for ab in pairs for n in ab};removed={};contacts=[]
 for na,nb in sorted(pairs):
  for A0 in cache[na]:
   for B0 in cache[nb]:
    for ax in range(3):
     oth=[i for i in range(3)if i!=ax]
     for s in [-1,1]:
      a0=a1=A0;b0=b1=B0
      plane=a0['hi'][ax]if s>0 else a0['lo'][ax];plane2=b0['lo'][ax]if s>0 else b0['hi'][ax]
      if abs(plane-plane2)>0.00001:continue
      coverA=(a0['lo'][oth]>=b0['lo'][oth]-1e-5).all()and(a0['hi'][oth]<=b0['hi'][oth]+1e-5).all()
      coverB=(b0['lo'][oth]>=a0['lo'][oth]-1e-5).all()and(b0['hi'][oth]<=a0['hi'][oth]+1e-5).all()
      if not (coverA or coverB):continue
      # Both outward surfaces meet opposite directions, complete contact footprint contained in other closed solid; removing one fully internal face cannot change the union's visible boundary.
      if coverA and coverB:
       # If same footprint prefer preserve upward floor or outward stable face, remove downward opposing contact.
       choiceA=(ax==1 and s<0)or(ax!=1 and na>nb)
      else:choiceA=coverA
      small,large,ss=(a0,b0,s)if choiceA else(b0,a0,-s);faces=small['faces'][ax,ss];otherfaces=large['faces'][ax,-ss]
      if any(i in removed for i in faces):continue
      # Keep actual other opaque contact surface. If already selected for removal by another contact, avoid compounding an unproven hole (normally not encountered).
      if any(i in removed for i in otherfaces):continue
      rec=dict(owner=small['owner'],owner_name=names[small['owner']],covered_by=large['owner'],covered_name=names[large['owner']],faces=faces,other_faces=otherfaces,axis=ax,sign=ss,plane=float(plane),contact_area_m2=float(np.prod((small['hi']-small['lo'])[oth])),proof='two complete outward-facing 12-triangle closed boxes, opposite normals at exact common boundary; full smaller face rectangular footprint contained inside opaque other face, union exterior unchanged')
      for ix in faces:removed[ix]=rec
      contacts.append(rec)
 # For each modified native index, store exact geometry fingerprint plus canonical old semantic label. Applying to any rebuilt V5-compatible scene refuses unrelated changes.
 change=np.where(((p!=old).any((1,2))))[0];allids=sorted(set(change.tolist())|set(removed));result=[]
 for i in allids:
  result.append({'face':i,'semantic_id':int(ids[i]),'semantic':names[int(ids[i])],'before':old[i].tolist(),'after':p[i].tolist()if i not in removed else None,'before_flag':int(flag[i]),'reason':'Hidden exact closed-box contact'if i in removed else ' / '.join(reasons[int(ids[i])])})
 r=dict(source_scene_sha256=sha(data),canonical_face_count=len(A),faces_changed=len(change),strictly_covered_faces_removed=len(removed),manual_operations=ops,opposite_hidden_contacts=contacts,changes=result)
 Path(out).write_text(json.dumps(r,ensure_ascii=False,indent=2));print('legacy repairs',len(change),'modified faces;',len(removed),'strictly hidden contact faces in',len(contacts),'proof pairs')
def patch(scene,recipe,dest):
 r=json.loads(Path(recipe).read_text());b=bytearray(ld(scene));v=np.frombuffer(b,dt).reshape(-1,3);assert len(v)==r['canonical_face_count']==len(ids)
 applied=skipped=0
 for item in r['changes']:
  i=item['face'];assert ids[i]==item['semantic_id'] and names[ids[i]]==item['semantic']
  if v['flag'][i,0]==-1:skipped+=1;continue
  assert int(v['flag'][i,0])==item['before_flag'] and np.array_equal(v['p'][i],np.asarray(item['before'],'f4')),(i,item['semantic'],'unexpected original geometry')
  if item['after'] is None:v['flag'][i]=-1;v['p'][i]=[0,-12,0]
  else:v['p'][i]=np.asarray(item['after'],'f4')
  applied+=1
 with Path(dest).open('wb') as f:
  with gzip.GzipFile(fileobj=f,mode='wb',compresslevel=6,mtime=0,filename='')as z:z.write(b)
 print('Applied',applied,'safe known original faces; skipped already retired',skipped,'scene SHA',sha(b))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('operation',choices=['generate','apply']);p.add_argument('scene');p.add_argument('recipe');p.add_argument('--out');a=p.parse_args()
 if a.operation=='generate':generate(a.scene,a.recipe)
 else:assert a.out;patch(a.scene,a.recipe,a.out)
