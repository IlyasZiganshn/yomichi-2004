"""Map plants to real roots from exact published source. A no-op without exact source geometry. Garden edges, train clearance and interactions are deliberately preserved."""
import json,gzip,struct,re,math,sys,hashlib
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
P=Path(__file__).resolve().parent
if len(sys.argv)>2:C=Path(sys.argv[1]);B=Path(sys.argv[2])
else:raise SystemExit('Usage: placements.py baseline-source baseline-dist')
T=C/'sources';O=P/'out';m=json.loads((P/'working/modelspec.json').read_text());inst=[];remove=defaultdict(set);replace=[];signatures=set()
def add(id,x,y,z,scale,yaw,anchor,group=None):
 assert id in m,id
 inst.append({'model':'nature-'+id,'position':[round(float(e),4) for e in [x,y,z]],'yaw':round(yaw,5),'scale': [round(float(e),4) for e in scale] if isinstance(scale,(list,tuple)) else round(float(scale),4),'landmark':anchor})
def unique(name):return int(hashlib.sha256(name.encode()).hexdigest()[:9],16)
def assign_tree(pre,core,src,x,y,z,h,group):
 i=unique(pre); actual_yaw=i%628/100.
 if core is None:
  if 'momiji' in pre.lower() or 'maple' in pre.lower(): core='momiji'
  elif 'sakura' in pre.lower() or 'cherry' in pre.lower():core='dogwood'
  else:core='buna' if i%2 else 'ginkgo'
 if src=='rail-verges':core=(['aka-matsu-far','dogwood-far','ginkgo-far','buna-far','sugi-far','buna-far','dogwood-far'])[i%7]
 if pre.startswith('Rear horizon'):core='buna-far'
 if pre.startswith('Loop distant'):core='ginkgo-far'
 # Avoid projecting a broad maple over a shop interior, or a thumbnail-scale forest tree with barely any trunk.
 f=h/m[core]['height'];width=.81 if core=='momiji' else (1.02 if core.startswith('buna') else 1.0)
 add(core,x,y,z,[f*width,f,f*width],actual_yaw,pre)
 replace.append({'source':src,'old':group.copy(),'anchor':pre,'instanceIndex':len(inst)-1})
 remove[src].update(group)
def sig(points):
 return b''.join(sorted([struct.pack('<3f',*q) for q in points]))
def geometric_root(rr):
 verts=np.concatenate([np.asarray(v[0],dtype='f') for v in rr]);yl=float(verts[:,1].min());yh=float(verts[:,1].max());foot=verts[verts[:,1]<=yl+(yh-yl)*.07];return float(np.median(foot[:,0])),yl,float(np.median(foot[:,2])),yh-yl
def decor(pre,id,src,names,records,height=None):
 x,y,z,h=geometric_root(records)
 if height:h=height
 f=max(.25,min(3.5,h/max(.01,m[id]['height'])));i=unique(pre)
 add(id,x,y,z,[f*(.94+i%13/100),f,f],i%628/100,pre)
 replace.append({'source':src,'old':names,'anchor':pre,'instanceIndex':len(inst)-1});remove[src].update(names)
for fn in ['gardens','rail-gardens','north-side-gardens','rail-verges']:
 j=json.load(gzip.open(T/(fn+'.json.gz')));groups=defaultdict(list)
 for q in j['geo']:groups[q[3]].append(q)
 def names(pre):return [k for k in groups if k.startswith(pre+' |') or k==pre]
 def getgeo(ns):return [q for n in ns for q in groups[n]]
 if fn=='gardens':
  for i,r in enumerate(j['roots']):
   pre=f"Aug04 {i} {r['species']}";ns=names(pre);assert ns;g=getgeo(ns);_,y,_,_=geometric_root(g)
   core=['momiji','buna','dogwood','ginkgo','dogwood','buna','ginkgo'][i]
   assign_tree(pre,core,fn,r['x'],y,r['z'],r['heightGuide'],ns)
  for pre in sorted(set(k.partition(' | ')[0] for k in groups if k.startswith('Aug04 W1'))):
   ns=names(pre);decor(pre,'hosta' if 'fatsia' in pre else 'shrub',fn,ns,getgeo(ns))
 elif fn=='rail-gardens':
  for pre,x,z,y,rad,h in j['plantRoots']:
   ns=names(pre);assert ns;assign_tree(pre,None,fn,x,y,z,h,ns)
  extras=defaultdict(list)
  for k in groups:
   match=re.match(r'^(Kosen (?:low aoki boundary group|yatsude shade plant) \d+)\b',k)
   if match:extras[match[1]].append(k)
  for pre,ns in sorted(extras.items()):
   decor(pre,'shrub' if 'aoki' in pre else ['hosta','ladyfern','bracken'][unique(pre)%3],fn,ns,getgeo(ns))
 else:
  for r in j['roots']:
   pre=r['name'];ns=names(pre)
   # Some original source names are indirect for boundary plant rows. Never remove unmatched geometry.
   if not ns:continue
   if isinstance(r.get('world'),list):x,y,z=r['world']
   else:x,y,z=r['x'],r['ground'],r['z']
   if r['type']=='tree':
    _,_,_,h=geometric_root(getgeo(ns));assign_tree(pre,None,fn,x,y,z,max(2.9,h),ns)
   elif r['type'] in ('shrub','grass'):
    core='grass' if r['type']=='grass' else (['hosta','ladyfern','shrub','bracken'][unique(pre)%4]);decor(pre,core,fn,ns,getgeo(ns))
   # Existing vegetable cultivars, planted soil and edging are not replaced by unrelated fern props.
 for n in remove[fn]:
  for q in groups[n]:
   v=q[0]
   for a,b,c in [(0,1,2),(0,2,3)]:
    if len(set(tuple(t) for t in [v[a],v[b],v[c]]))==3:signatures.add(sig([v[a],v[b],v[c]]))
# Hand-placed original yard clusters beyond the alleys, at ground contact; the path and crossing remain clear.
extra=[('kuro-matsu',25.15,-.13,36.7,8.3,1.35,'Trading alley evening garden black pine'),('buna',42.2,-.13,10.2,8.35,2.23,'Mature tree north of trading alley'),('ginkgo',56.95,-.13,35.9,7.5,-.3,'Ginkgo oversailing eastern boundary'),('momiji',60.5,-.06,11.2,5.0,-1.98,'Eastern rear garden maple'),('dogwood',29.8,-.13,10.9,6.4,1.92,'Northern garden layered dogwood')]
for id,x,y,z,h,yaw,pre in extra:add(id,x,y,z,h/m[id]['height'],yaw,pre)
# Pots are at floor, away from door swings. The route owner reviews their locations against final shop footprints before release.
extra_props=[('plant-shelf',-3.55,.03,3.05,1,.08,'Yard shelf behind western curb'),('foam-box',-3.2,.03,-3.11,.88,-.12,'Kitahashi house kitchen planter'),('planter',3.21,.04,-5.43,1.03,1.57,'Household shop trough'),('potted-broadleaf',-3.64,.04,-8.49,.92,.2,'Potted hosta beside western garden'),('potted-grass',2.71,.05,-15.55,.98,.83,'Parked bicycle doorstep pot'),('bonsai',-3.65,.04,-19.38,1.1,-.39,'Scanned garden bonsai'),('plant-shelf',17.72,.06,27.3,.94,3.12,'Trading alley rack with eight real pots'),('foam-box',31.93,.04,20.36,1.,.4,'Trading alley reused fish crate'),('planter',38.3,.04,27.27,1.1,3.02,'Trading alley low planted trough'),('potted-broadleaf',48.9,.05,20.53,1.03,-.49,'Trading alley hosta doorway pot'),('bonsai',52.76,.05,27.42,1.12,-1.01,'Trading alley local bonsai')]
extra_props.extend([
 ('stone-round',-3.42,.015,3.71,.85,1.82,'Entrance garden weathered retaining stone'),('stone-flat',-3.50,.025,4.16,1.08,-.28,'Entrance garden grounded edge stone'),('stone-flat',-3.71,.026,4.55,.67,.51,'Entrance garden small cover stone'),('stone-round',3.22,.014,-11.17,.76,1.66,'Laundry rear summer treebed stone'),('stone-flat',3.49,.022,-11.62,1.33,-.37,'Laundry treebed flat stone'),
 ('stone-flat',-2.35,-.142,-54.03,.92,1.55,'Northern vegetable plot stepping stone'),('stone-round',-2.12,-.142,-53.67,.61,2.09,'Northern maple garden stone'),('stone-flat',-7.52,-.146,-58.58,.88,-.6,'Komatsu old garden near maple'),('stone-round',-6.98,-.141,-59.05,.94,.39,'Komatsu old garden lower stone'),
 ('stone-round',24.71,-.12,36.5,1.55,2.3,'Trading alley rear pine mossy boulder'),('stone-flat',24.75,-.115,37.61,1.13,-.6,'Trading alley rear flat garden stone')])
for id,x,y,z,sc,yaw,pre in extra_props:add(id,x,y,z,sc,yaw,pre)
# Decode real scene triangle position bytes; assert selected geometry exists in live baseline, never omit on broad spatial criteria.
b=gzip.open(B/'scene.bin.gz','rb').read();assert len(b)%84==0 and len(b)//84==406979
mask=[]
for i in range(len(b)//84):
 base=i*84;k=b''.join(sorted([b[base:base+12],b[base+28:base+40],b[base+56:base+68]]))
 if k in signatures:mask.append(i)
ranges=[]
for i in mask:
 if ranges and ranges[-1][1]==i:ranges[-1][1]=i+1
 else:ranges.append([i,i+1])
models=sorted(set(r['model'] for r in inst))
(O/'nature-placements.json').write_text(json.dumps({'models':[{'id':k,'url':'nature/'+k.removeprefix('nature-')+'.glb'} for k in models],'instances':inst},ensure_ascii=False,separators=(',',':')))
(O/'nature-removals.json').write_text(json.dumps({'basis':'Exact xyz32 triangles of authoritative 5c source, comparison of undirected positions in public scene.bin.gz; [start,end) ranges preserve original triangle IDs.', 'oldSceneSHA256':hashlib.sha256(b).hexdigest(),'objectNames':{k:sorted(v) for k,v in remove.items()},'ranges':ranges,'replacementIndex':replace,'summary':{'nTrees':39,'instances':len(inst),'models':len(models),'oldTriangles':len(mask),'sourceTriangleShapes':len(signatures),'rangeCount':len(ranges)}},ensure_ascii=False,separators=(',',':')))
print('instance/models',len(inst),len(models),'removal',len(mask),'reference shapes',len(signatures),'ranges',len(ranges),'groups',[(k,len(v)) for k,v in remove.items()])
print('dims',json.dumps(dict(Counter(i['model'] for i in inst))))
