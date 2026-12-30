"""Exact 5c root/soil anchors from placements.py; set composition by district/real street use, not noise scatter.
Road and arcade footprint from street.py: keep the 4.3m roadway and door approach clear.
"""
from pathlib import Path
import json,math,hashlib,collections,struct,random
P=Path(__file__).resolve().parent;O=P/'out'
j=json.loads((O/'nature-placements.json').read_text());spec=json.loads((P/'working/modelspec.json').read_text());orig=[dict(z) for z in j['instances']]; add=[];solids=[];props=[]
def key(m):return m.removeprefix('nature-')
def place(m,x,y,z,scale,yaw,mark):
 add.append({'model':'nature-'+m,'position':[round(v,4) for v in (x,y,z)],'yaw':round(yaw,5),'scale':[round(v,5) for v in scale] if isinstance(scale,list) else round(scale,5),'landmark':mark})
def tree(m,x,y,z,h,yaw,title,width=1):
 sc=h/spec[m]['height'];place(m,x,y,z,[sc*width,sc,sc*width],yaw,title)
 # root radius is derived from actual source bottom 7%, no spherical canopy proxy.
 dia=.26 if h>5.5 else .17;solids.append([x,z,dia,dia,y+min(h,2.2),y,title+' | trunk only'])
def bed(x,z,sx,sz,mark,m='earth-bed',y=-.023):
 place(m,x,y,z,[sx,1.,sz],0,mark+' | source soil and granite edging')
 return y+.011
def hashid(a):return int.from_bytes(hashlib.sha256(a.encode()).digest()[:4],'little')
def change(row,new,shape=1.):
 old=key(row['model']);sc=row.get('scale',1.);ss=sc if isinstance(sc,list) else [sc]*3; f=spec[old]['height']/spec[new]['height']; row['model']='nature-'+new;row['scale']=[round(ss[1]*f*w,5) for w in [shape,1,shape]]
for q in j['instances']:
 m=key(q['model']);n=q['landmark'];x,y,z=q['position'];i=hashid(n)
 if n in ['Aug04 0 sakura','Aug04 2 sakura']:change(q,'yamazakura',.72 if ' 0 ' in n else .64)
 elif n=='Aug04 6 sakura':change(q,'yamazakura-far',.70)
 elif m=='momiji' and not any(k in n for k in ['mature angled','North east-lane']):change(q,'momiji-court',.91)
 elif n.startswith('West approach'):change(q,'yamazakura-far',.85)
 elif n.startswith('Rear horizon west') or n.startswith('Loop old bungalow'):change(q,'temple-oak',.90)
 elif n.startswith('Loop distant home'):change(q,'yamazakura-far',.82)
 elif n.startswith('Rail east planted') or n.startswith('Rail west planted'):
  if 'sakura' in n:change(q,'yamazakura-far',.74)
  elif 'momiji' in n:change(q,'momiji-court',.91)
  elif 'keyaki' in n:change(q,'temple-oak',.78)
 if m=='grass':
  # True rosette/spike morphology at the actual verge nodes; prior potted grass was used wholesale even in field rows.
  if i%8 in [1,2,3]:change(q,'foxtail',.88)
  elif i%8 in [0,6]:change(q,'seedgrass',.82)
  elif i%8==4:change(q,'turf',1.0)
 if x>15 and z>=9 and z<40 and any(w in n.lower() for w in ('trading alley','eastern boundary','eastern rear','northern garden layered')):
  q['position'][1]=-.023 if (z<21.13 or z>26.77) else .085
 # Original crate was halfway inside the existing tobacco shop. Move it to the building's outer ledge.
 if n=='Trading alley reused fish crate':q['position']=[29.48,-.023,20.76];q['yaw']=-1.1
 if n=='Trading alley low planted trough':q['position']=[38.32,.085,26.65];q['yaw']=0.12
 if n=='Trading alley local bonsai':q['position']=[52.20,-.023,27.30]
 if n=='Trading alley rack with eight real pots':q['position']=[17.03,-.023,27.66]
 if n=='Trading alley hosta doorway pot':q['position']=[47.48,.085,21.25]
# Organic skyline: taller leaves behind the opening, shallow first street tree at property line, not specimens planted in the middle of the road.
# These coordinates are measured gaps between the footprints; the centreline and all entrances remain free.
tree('kuro-matsu',14.85,-.041,29.85,5.6,-1.12,'Aki south house trained black pine',.82)
tree('yamazakura',20.72,-.023,17.8,7.54,2.54,'Pocket orchard by the lane entrance, old cherry',.76)
tree('yanagi',62.48,-.023,29.4,6.82,1.97,'Old inn side court, drooping willow',.78)
tree('momiji-court',30.84,-.023,29.10,4.68,-.31,'Dojo exchange garden maple',.81)
tree('dogwood-far',35.57,-.023,19.51,4.11,1.51,'Setback tree between Hoshikawa and restaurant',.87)
tree('ginkgo-far',51.39,-.023,21.02,3.20,2.03,'Young ginkgo by north pavement',.86)
tree('yamazakura-far',62.47,-.023,18.80,5.58,-.61,'Merchant garden cherry east end',.77)
# The cast-iron grating kit is for the street tree only. The other plots have soil surfaces, granite edging and distinct underplanting.
bed(51.39,21.02,.83,.62,'Young ginkgo square','pit')
for x,z,width,depth,name in [(20.72,17.8,1.94,1.67,'Orchard'),(30.84,29.10,1.23,1.9,'Dojo'),(35.57,19.51,.93,1.42,'Shop side'),(61.55,21.03,1.47,.68,'Eastern inn garden'),(17.95,21.12,1.55,.56,'Florist terrace'),(41.74,27.0,1.12,.50,'Shophouse doorstep')]:
 y=bed(x,z,width,depth,name); sx=width*.49;sz=depth*.49
 for k in range(8 if name in ['Orchard','Dojo'] else 5):
  rng=random.Random(hashid(name+str(k)));dx=rng.uniform(-sx,sx);dz=rng.uniform(-sz,sz)
  if abs(dx)+abs(dz)<.28: continue
  typ=(['foxtail','bracken','turf','broadplantain','hosta','fern','broadplantain','seedgrass'][k%8] if name in ['Orchard','Dojo','Shop side'] else ['turf','broadplantain','echinacea','foxtail','echinacea'][k%5]);typ='ladyfern' if typ=='fern' else typ
  place(typ,x+dx,y-.006,z+dz,rng.uniform(.40,.77),rng.uniform(-math.pi,math.pi),name+' planted border '+str(k))
# A modest late-summer sunflower group where families tend a real soil bed. No petals hidden in the street.
for x,z,y,h,spin in [(17.50,20.95,-.014,1.18,.9),(18.24,20.99,-.014,1.41,1.63),(18.57,20.94,-.014,.98,-.60),(30.56,29.62,-.014,1.06,2.71),(-2.24,-53.15,-.13,1.42,1.72)]:
 place('sunflower',x,y,z,h/spec['sunflower']['height'],spin,'Late August sunflowers')
# Three edible cabbage heads, not generic leaf billboards, in the north residential garden.
for k,(x,z) in enumerate([(-9.65,-53.7),(-9.78,-54.15),(-9.66,-54.71)]):place('street-cabbage',x,-.133,z,1.28-k*.13,k*1.87,'Tended vegetable bed, cabbage head '+str(k))
# Individually composed rooted weed seams: strongest at the corner end of drains/walls, sparse at swept doorways. Positions come from road-design joints.
for i,(x,z) in enumerate([(17.89,26.67),(18.12,26.65),(26.59,21.38),(26.72,21.35),(35.69,26.64),(35.77,26.70),(36.18,26.69),(43.75,21.23),(50.48,26.61),(52.05,26.64),(54.21,21.34),(60.72,26.72),(61.10,26.73),(61.39,26.72)]):
 for k in range([1,2,3,1][i%4]):
  place(['broadplantain','turf','foxtail','seedgrass'][(i+3*k)%4],x+.08*k,.083,z, .31+.04*((i+k)%7),1.21*i-1.49*k,'Old drainage joint volunteer '+str(i)+'-'+str(k))
# Real flower shop threshold: a reused planter group; omit signs/modern plastics not present in the licensed model.
place('box-garden',13.86,-.046,20.78,[.86,.94,.83],-1.43,'Hana-no-ie family doorstep, recycled planter stand')
j['instances']+=add;j['solids']=solids
used=sorted({q['model'] for q in j['instances']});j['models']=[{'id':m,'url':'nature/'+key(m)+'.glb'} for m in used]
(O/'nature-placements.json').write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')))
rem=json.loads((O/'nature-removals.json').read_text());rem['summary']['instances']=len(j['instances']);rem['summary']['models']=len(used);(O/'nature-removals.json').write_text(json.dumps(rem,ensure_ascii=False,separators=(',',':')))
def tris(id):
 p=O/'imports/nature'/(key(id)+'.glb');f=p.open('rb');f.read(12);a,t=struct.unpack('<II',f.read(8));g=json.loads(f.read(a));return sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
origN=sum(tris(q['model']) for q in orig);newN=sum(tris(q['model']) for q in j['instances'])
print('v2 / v3 submitted triangles if all visible:',origN,newN,'types:',len(used),'instances:',len(j['instances']),'new rooted colliders',len(solids))
