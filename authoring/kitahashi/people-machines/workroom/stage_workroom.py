"""Stage only Hoshino interior furnishings, BEFORE assemble/native bake/cook.
Counter, room floor/ceiling, camera displays, floor plan, actor, door and E unaffected.
"""
from pathlib import Path
import sys,json,shutil,hashlib,math
R=Path(__file__).resolve().parent;E=R/'export';K=Path(sys.argv[1]).resolve();M=K/'manifests';A=K/'assets/district';C=K/'credits';A.mkdir(parents=True,exist_ok=True);C.mkdir(exist_ok=True)
pr=json.loads((E/'provenance.json').read_text());IDs=set(pr);P=M/'prop-placements.json';d=json.loads(P.read_text());d['models']=[q for q in d['models']if q['id']not in IDs];d['instances']=[q for q in d['instances']if q['model']not in IDs]
for id,m in pr.items():
 f=E/(id+'.glb');assert hashlib.sha256(f.read_bytes()).hexdigest()==m['sha256'];shutil.copyfile(f,A/f.name);d['models'].append({'id':id,'url':'district/'+f.name})
rows=[];supports=[]
def add(k,p,s=1,yaw=-math.pi/2,label=''):
 q=dict(model=k,position=[round(a,6)for a in p],yaw=round(yaw,6),scale=round(s,6),label='Hoshino photo lab | '+label);rows.append(q);return q
add('hoshino-crt',[5.210,1.06,4.12],1.,math.pi/4,'CRT facing clerk and angled away from envelope pickup')
if 'hoshino-nec-keyboard'in IDs:add('hoshino-nec-keyboard',[5.275,1.06,4.75],1.,-math.pi/2,'Japanese NEC PC-8801 keyboard for retained older terminal')
boards=sorted([c for c in pr['hoshino-stock-rack']['components']if c['name'].startswith('ShelvingUnitShelf_')],key=lambda q:q['bounds'][1][1]);assert len(boards)==4
zpos=[4.105,5.165,6.225]
names=['hoshino-shipping-carton','hoshino-parcel','hoshino-archive-carton']
for i,z in enumerate(zpos):
 add('hoshino-stock-rack',[7.285,.145,z],1.,label='four-level modular steel stock rack '+str(i+1));supports.append([7.285,z,.37,1.,2.095,.145,'Hoshino physical stock rack '+str(i+1)])
 for j,b in enumerate(boards):
  y=.145+b['bounds'][1][1]
  offsets=[-.30,.0,.30] if j<3 else [-.25,.24]
  for k,dz in enumerate(offsets):
   if (i,j,k) in [(0,1,1),(1,2,0),(2,0,2),(2,3,1)]:continue
   name=names[(i+j+k)%3];s=[.89,.97,.91,1.02,.94][(i*3+j+k)%5]
   add(name,[7.285+(k%2-.5)*.012,y,z+dz],s,label='stock carton '+str(i+1)+'/'+str(j+1)+'/'+str(k+1))
# Actual generic carton geometry replaces the old completely featureless
# upper cubby blocks. Preserve original lower three camera exhibits.
for j,z in enumerate([9.77,10.04,10.29,10.55,10.82]):
 name=['hoshino-archive-carton','hoshino-shipping-carton'][j%2];add(name,[4.79,1.764,z],.48 if j%2 else .55,label='upper display stock carton '+str(j+1))
# Physical source luminaire; mount flush into corrected 3.14m ceiling by 4mm,
# transparent/opaque material not emissive (original fixtures were unlit).
h=pr['hoshino-twin-fluorescent']['metricSize'][1]
for j,z in enumerate([4.605,7.005,9.405]):add('hoshino-twin-fluorescent',[5.895,3.144-h,z],1.,0,'unlit twin fluorescent housing '+str(j+1))
d['instances']+=rows;P.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
n=json.loads((M/'names.json').read_text());names=[n[i]for i in [315,316,317,321,322,323,324,325,615]]
assert all(q.startswith('E1 Hoshino Shashinkan | ')for q in names)
r=M/'architecture-removals.json';old=json.loads(r.read_text())
if isinstance(old.get('objectNames'),dict):old['objectNames']['hoshino-workroom']=names
else:old['objectNames']=list(dict.fromkeys(old.get('objectNames',[])+names))
r.write_text(json.dumps(old,ensure_ascii=False,indent=2)+'\n')
s=M/'prop-solids.json';q=json.loads(s.read_text());q=[x for x in q if not str(x[-1]).startswith('Hoshino physical stock rack ')]+supports;s.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
(C/'HOSHINO-WORKROOM-provenance.json').write_text(json.dumps(pr,ensure_ascii=False,indent=2)+'\n')
(C/'CREDITS-HOSHINO-WORKROOM.txt').write_text('\n'.join([m['source']['title']+' by '+m['source']['creator']+' | '+m['source']['license']+' '+m['source']['licenseURL']+'\n'+m['source']['sourcePage']+'\nAdapted: '+m['notes']+'\n' for m in pr.values()]))
(E/'placement-reference.json').write_text(json.dumps({'modelIDs':sorted(IDs),'placements':rows,'newSolids':supports,'removedNames':names,'rackTopY':[.145+b['bounds'][1][1]for b in boards]},ensure_ascii=False,indent=2)+'\n')
print('Hoshino workroom',len(IDs),'source model types,',len(rows),'actual placements, 3 shelf colliders. Unmodified camera, counter, actor, doorway and E.')
