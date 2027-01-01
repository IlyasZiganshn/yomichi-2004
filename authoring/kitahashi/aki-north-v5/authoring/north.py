"""Northern working neighborhood. Source-building surgery is local to each property. +Z outward."""
from tools import *
GROC='town-produce-flower-shopfront';SHO='room-fusuma-shoji-kit'
def role(s,rule,F,n,pre=None):s.select(rule,F,n,pre)
def bounds_map(s,rule,converter,lo,hi,n):
 qs=[q for name,v in s.parts.items()if re.fullmatch(rule,name) for q in v];assert qs,rule;vals=np.concatenate([converter(q['P'])for q in qs]);F=affine(vals.min(0),vals.max(0),lo,hi)
 for q in qs:s.add(q,n,lambda p:F(converter(p)))
def punched(q,F,holes):
 a=tx(q,F)
 for h in holes:
  if len(a['I']):a=absent(a,h)
 return a
def regional(s,rule,F,n,holes):
 for name,v in s.parts.items():
  if re.fullmatch(rule,name):
   for q in v:
    p=punched(q,F,holes)
    if len(p['I']):s.add(p,n)
def komatsu():
 h=House('komatsu',GROC,'Komatsu: actual neighborhood greengrocer, split shopfront, open stockroom and mechanical scale',[-2.25,0,-64.67],0)
 h.report={'donors':[h.meta],'protected':'Existing floor, native cool stock platform/shelf, actual fruit, crates, price cards, shopkeeper and till actions are untouched. No duplicate produce, touch-screen or electronic point-of-sale from the donor.'}
 ys=[0,2.20,2.65,2.90,3.42,3.57];yt=[.20,2.30,2.72,2.98,3.53,3.68]
 def f(p,wide=False):
  x,y,z=p.T;u=lin(x,-1.80,1.80,-3.17,3.17)if wide else piece(x,[-1.80,-1.54,1.54,1.80],[-.99,-.815,3.01,3.17]);return np.stack([u,piece(y,ys,yt),lin(z,-6,0,-5.96,0)],axis=1)
 wide=lambda p:f(p,True)
 h.select(r'PF_(FrontWall|LiningFront|FrontPlinth|Guide.*|HeadCover|JambCover.*|Shutter.*|FasciaFoot|SignLight.*)',f,'True open shutter with separate head, guides, slats, pin brackets and fascia lighting; nothing spans the opening below the head')
 h.select('PF_(Ceiling|Coping|Parapet|RoofCant|RoofOutlets|RoofSlab|RearWall|LiningRear|PlinthRear|BackVent.*|Service.*)',wide,'Original parapet and rain drainage, roof, stock return with its original physical service door')
 openings=[[[u-.55,1.827,z0],[u+.55,2.582,z1]] for u in [-3.17,3.17] for z0,z1 in [(-5.57,-3.09),(-2.84,-.40)]]
 regional(h,r'PF_((Left|Right)Wall|Lining(Left|Right)|PlinthSides|SidePlinthEnds|Skirting)',wide,'Full original side closures and linings cut through for four true cross-light clerestories',openings)
 # Donor's small back window is on the dusk-side return. Native clerestory openings cover it completely; reinstall an actual casing into each opening with physically separate, transparent leaves.
 for u in [-3.17,3.17]:
  for z0,z1 in [(-5.57,-3.09),(-2.84,-.40)]:
   axis=(lambda p:p)if u>0 else(lambda p:p*np.array([-1,1,-1]))
   bounds_map(h,r'PF_BackWindow(?!Bars).*',axis,[u-.081,1.78,z0-.05],[u+.081,2.63,z1+.05],'Original barred-free sliding clerestory with inner leaf, outer leaf, metal hook and sill')
 # Rotate the complete full-depth, original masonry wall section to form the street stockroom end; cut its actual through-hole (not decals on a blind wall).
 sel=r'PF_LeftWall';conv=lambda p:np.stack([p[:,2],p[:,1],-p[:,0]],axis=1);q=h.parts['PF_LeftWall'][0];t=conv(q['P']);G=affine(t.min(0),t.max(0),[-3.17,.20,-.083],[-.979,3.52,.051]);G0=lambda p:G(conv(p));hole=[[[-2.845,1.236,-.45],[-1.255,2.036,.45]]]
 regional(h,sel,G0,'Street-facing stockroom wall, true 1.59 m punched opening',hole)
 bounds_map(h,r'PF_BackWindow(?!Bars).*',conv,[-2.898,1.18,-.06],[-1.202,2.091,.093],'Service sash at shop-side window with its real two leaves')
 h.select(r'PF_(Awning.*)',lambda p:f(p)*[1,1,.9],'Canvas valance, original articulated sprung arms and carriage; no supports among the fruit crates')
 # One continuous historically plausible working sales counter; kept ahead of original low rear receiving platform.
 def shop(p):
  x,y,z=p.T;return np.stack([lin(x,-1.80,1.80,-1.08,3.02),y+.202,z+.94],axis=1)
 h.select(r'PF_(Counter.*|Scale_.*|CashDrawer.*|CoinDish|Paper_.*)',shop,'Live-sized analogue tabletop scale and pan, cash drawer, wrapping paper and money dish on the actual donor counter')
 h.select(r'PF_Cool.*',lambda p:f(p)+[-.43,0,.15],'Actual glass-front produce refrigerator on the side; shelves and recessed roll grips')
 h.select(r'PF_(Meter.*|ShopLight.*|BackLight.*)',f,'Analogue service meter and separate period fluorescent tubes, not emissive painted walls')
 h.select(r'PF_(Tap.*|Downpipe.*|Sink.*)',wide,'Drainage and working wash sink at rear of the shop, faucets and waste standpipe')
 # The source stored goods in a deep narrow room; remove its inner wall over the existing rear loading shelf / native crates and retain only the side wing of the original partition.
 regional(h,r'PF_(Partition|PartitionCasing)',wide,'Stockroom partition return with an unobstructed view to original crate stock',[[[-4,-1,-5.07],[1.97,2.23,-4.28]]])
 h.select(r'PF_(RackBoards|RackFeet|RackLegs|RackRails|RackStops|RackTies|ShelfBrackets|WallShelves)',lambda p:(p*np.array([1,.75,1]))+[-1.52,.202,.10],'Open shelving over the stockroom service window, no duplicate baskets or fruit')
 release(h);s=use(h,KOBA)
 # This is the physical Japanese machine-shop signboard, with its own galvanized back, separate holding brackets, metal extrusions and bolt heads. Replace only its painted industrial business lettering for the family greengrocer.
 rule='SGN_(Back|BracketBolts|Brackets|Face|Frame|Posts)';qs=[q for name,vs in s.parts.items()if re.fullmatch(rule,name)for q in vs];low,high=bounds(qs);F=affine(low,high,[-.38,2.986,.002],[2.993,3.579,.107])
 for q in qs:
  if not q['name'].endswith('SGN_Face'):s.add(q,'Original three-dimensional commercial sign housing and retaining brackets',F);continue
  em=len(h.w.j['materials']);h.w.j['materials'].append({'name':'Komatsu / warm ivory brush enamel on steel','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.745,.727,.60,1],'metallicFactor':.06,'roughnessFactor':.49}});z=tx(q,F);role='Original signboard enamel face, locally relettered';z['_source']=[s.src,role,'SGN_Face'];h.raws[em].append(z);h.record[(role,'SGN_Face')]+=len(z['I'])
 from signmesh import lettering
 lettering(h);h.report['sign']='小松青果店 / Komatsu greengrocer. Five separately extruded sign letters, 4 mm relief, Noto Serif CJK JP Bold (SIL OFL 1.1) against actual enamel face—not a billboard across the shop opening.';release(s);del s;return h
def moriyama():
 h=House('moriyama',KOBA,'Moriyama: folded-steel cycle works, full open machinery door, daylight lantern and live pump',[-15.56,0,-59.675],np.pi/2)
 h.report={'donors':[h.meta],'protected':'Original physical workshop floor and paved apron, vise, working truing jig, tools, glazed folding entrance doors, family sign, active pump body/shaft/handle/hose, raw skylight glazing and splayed lightwell, worker route and all interaction records.'}
 # Roof donor runs fore-and-aft and the original working lantern runs across the room. Rotate source construction by a quarter-turn, keeping the real floor plan and letting the ridge hit the existing asymmetric local bearing line.
 def roof(p,delta=0.):
  x,y,z=p.T;return np.stack([lin(z,-9.25,.15,-2.93,2.93),piece(y,[0,5.72,6.78,6.89],[.16,3.18,3.705,3.785]),piece(x+delta,[8.35,11.94,15.53],[.035,-3.345,-4.79])],axis=1)
 holes=[[[-2.403,-2,-3.94],[1.746,8,-1.365]]]
 regional(h,r'RTN_(?!Vent).*',roof,'Actual folded industrial roof assembly: returns, ridge cap, seams, flashing and sheet ends accurately cut around the original working daylight lantern',holes)
 regional(h,r'KF_(Purlins|Rafters|RidgePlates|EavePlates)',lambda p:roof(p,8.19),'Original steel purlins and beam bearing sections; no members obscure the glazed lantern',holes)
 # Use unbroken full-height real corrugated sheet between original rear apertures. Functional original room lining is retained behind these physically folded runs. Seams follow each donor trough/crest, not a flat wall with baked bars.
 q=h.parts['CTN_WallRear'][0];plate=cut(q,[[11.80,.423,-9.18],[13.51,5.74,-9.0]])
 pp=plate['P'];a,b=pp.min(0),pp.max(0)
 def field(count,width,total,v0,v1,corner,ay=.24,by=3.18,hole=None):
  for i in range(count):
   u0=width*i/count-total;u1=width*(i+1)/count-total;f=affine(a,b,[u0,ay,0],[u1,by,.030]);F=lambda p:corner(f(p),v0,v1)
   z=punched(plate,F,hole or [])
   if len(z['I']):h.add(z,'Individual full-height corrugated sheets from original machine-shop envelope')
 rear=lambda p,v0,v1:p+np.array([0,0,v0])
 def side(p,v0,v1):return np.stack([v0+p[:,2]*(1 if v0>0 else -1),p[:,1],p[:,0]],axis=1)
 field(4,5.54,2.77,-4.625,0,rear);field(3,4.62,4.59,-2.802,0,side);field(3,4.62,4.59,2.774,0,side,hole=[[[2,1.025,-2.622],[3.2,2.282,-.742]]])
 arm=lambda p:np.stack([p[:,2],p[:,1],-p[:,0]],axis=1)
 bounds_map(h,r'KF_FrontWindow0_.*',arm,[2.686,1.003,-2.671],[2.839,2.304,-.701],'Real right-hand side clerestory window, separate sash rails, outer/inner glass and crescent latches')
 bounds_map(h,r'KF_FrontWindow0_.*',lambda p:p,[-2.599,.678,-.128],[-1.03,2.464,-.018],'Two-part delivery window retained in original aperture with 119 mm actual mounted frame')
 for lo,hi in [(.18,.68),(2.46,2.79)]:
  mult(h,'CTN_WallRear',[-2.612,lo,-.071],[-1.00,hi,.014],'Actual corrugated spandrels on delivery window rather than a closed storefront',lambda q:cut(q,[[11.80,.43,-9.15],[13.51,1.0,-9.0]]))
 mult(h,r'SHO_.*',[-1.004,.154,-.063],[2.665,2.905,.168],'Fully raised original roll-up workshop curtain, guides, bearings, drum, casings and bolt heads at native service entrance')
 mult(h,r'KF_(FrontHood|FrontHoodArms)',[-2.90,2.24,.07],[2.90,2.84,.80],'Actual workyard steel weather hood, folded lip and projecting welded arms; no cover below entrance head')
 # Front structural posts physically flank both service openings, leave exactly unchanged the head and threshold of the pump route. Narrow steel post is extracted from full original column, keeping the flange profile.
 raw=h.parts['KF_Columns'][0];cols=cut(raw,[[.30,-.03,-.45],[.80,5.8,0]])
 for x0,x1 in [(-2.747,-2.609),(-1.031,-.941),(2.653,2.733)]:
  aa,bb=bounds([cols]);h.add(cols,'True workshop I-section jamb',affine(aa,bb,[x0,.159,-.075],[x1,2.895,.042]))
 mult(h,r'KF_Header',[-2.75,2.75,-.166],[2.75,2.944,.022],'Original long steel header over both open bays')
 # Existing furniture and the actual functional pump retain their clearances; add the genuine parts bins and spanners in the farther rear bay, clear of the working pump and bike.
 mult(h,r'KF_(ToolBoard|ToolBoardRails|ToolPins|Spanners|HammerHeads|HammerShafts)',[-2.58,1.36,-4.39],[-.63,2.48,-4.20],'Actual original fitted slotted toolboard against the back wall, wrenches and wooden-handled hand tools')
 mult(h,r'KF_(Meter|MeterBoard|MeterTerminal)',[-2.66,1.13,.048],[-2.52,1.62,.115],'Original electromechanical service meter alongside entrance')
 release(h);return h
def tada():
 h=House('tada',BOX,'Tada: 1979 surveyed two-floor home, working kitchen, private entry and occupied upper veranda',[5.49,0,-58.10],-np.pi/2);h.report={'donors':[h.meta],'protected':'The narrow private door is recessed at the back of the open porch. Native lower and upper family floors and the existing household kitchen cabinet, stainless worktop and both rear shelves remain.'}
 def sf(p):
  x,y,z=p.T;return np.stack([lin(x,-3.657,3.657,-3.17,3.18),piece(y,[0,4.29,5.62,6.515],[.08,4.78,5.43,6.08]),lin(z,-2.752,2.752,-4.78,.81)],axis=1)
 face=survey(h,'kyoh_data_data71__49',sf,4.69,([] ,[[[-6,-2,-6],[6,4.73,2]]]))
 # The original shell had two separate storeys. Set the externally produced lower floor back from the balcony while retaining its separate, intact windowed side interiors.
 def F(p):
  x,y,z=p.T;c=((y-2.74)/.32).clip(0,1);return np.stack([x*3.037/3,piece(y,[0,.36,2.92,3.0,5.64,6.65],[.03,.27,2.51,2.68,4.55,4.78]),lin(z,-3.99,3.99,-4.63,-.009)*(1-c)+lin(z,-3.99,3.99,-4.63,.534)*c],axis=1)
 h.select(r'House((Cladding|Siding|Foundation|Band)(Back|Left|Right).*|Corner(Upper|Lower)(Back|Front)(L|R)|Window_[BLR].*|Windows(Back|Left|Right).*|HouseFoundation(Back|Left|Right).*|Vent(Bath|Toilet|Wash|RearA|RearB|Middle2|Living))|S2_WallRight|S[12]_(WallLeft|WallBack|Skirting|Cornice|WindowReveals)',F,'Full separate donor ground- and upper-storey punched side and rear envelopes, true sash and opening reveals')
 regional(h,r'S1_WallRight',F,'Actual ground-floor inner plaster return cut back by the 0.8 m family porch recess',[[[2.369,.234,-.874],[2.991,2.204,1.2]]])
 # Ground apron deliberately admits a pedestrian right to the original closed private entrance at the inner face of its native jamb.
 mult(h,r'HouseEntry_.*',[2.401,.264,-.868],[2.934,2.181,-.764],'Actual private entry, hinges/letter slit/pull 0.8 m behind the public engawa')
 mult(h,r'HousePorchLamp.*',[2.264,1.932,-.754],[2.395,2.147,-.633],'Dedicated porch lamp at the private door, not a screen')
 # Replace apparently continuous native panes with horizontal divided opening pairs. The selected full two-leaf F2 has its own crescent and seals and matches Japanese domestic window construction.
 def window(q):return cut(q,[[-1.48,.7,3.81],[-.05,2.7,4.16]])
 for a,b in [(-2.882,-.854),(-.812,.790),(.838,2.302)]:
  mult(h,r'(HouseWindowsFront(Frames|Seals|Surrounds)|HouseWindow_F2_.*)',[a,.507,-.037],[b,2.155,.087],'Authentic paired aluminium household ground sash overlooking kitchen',window)
 def upper(q):return cut(q,[[-2.55,3.77,3.8],[-.92,5.44,4.2]])
 for a,b in [(-2.867,-1.111),(-1.077,.86),(.891,2.848)]:
  mult(h,r'HouseWindowsFront(Frames|Seals|Surrounds|PanesGlass)',[a,3.128,.457],[b,4.463,.631],'True upstairs aluminum window assembly over accessible kitchen porch',upper)
 # Keep original window voids clear: only join the two horizontal truncated strips of donor siding to the original openings; side/by-door entrance strip remains recessed.
 board=lambda q:cut(q,[[.62,5.48,3.89],[2.80,6.55,4.03]])
 for a,b,c,d,z in [(-2.94,2.94,.268,.502,0),(-2.94,2.94,2.153,2.472,0),(-3.025,3.025,2.67,3.13,.537),(-3.025,3.025,4.46,4.80,.537)]:
  mult(h,r'HouseSidingFront',[a,c,z-.078],[b,d,z+.016],'Original fiber-cement plank and joints around actual sash openings',board)
 h.select(r'S1_LightDining(Shade)?|S2_LightFront(Shade)?',F,'Domestic pendant fittings in the two separate occupied rooms')
 # Access/occupancy remain as authored. Import only non-commercial domestic kitchenware, positioned on the existing native stainless surface and actual shelves, with the pan handle free of the wall.
 release(h);s=use(h,'room-pot-pan-kit')
 onfloor(s,r'PY_.*',[-1.87,1.141,-1.643],'Actual one-to-one stovetop kettle on surviving stainless worktop',73)
 release(s);del s;s=use(h,'room-dishes-kit')
 for x,z,key,y in [(-.98,-2.96,'DWN',1.236),(-.70,-2.96,'DWN',1.236),(.46,-2.96,'DHC',1.797),(.70,-2.96,'DCW',1.797),(.12,-2.96,'DDB',1.236)]:
  onfloor(s,key+'_Body',[x,y,z],'Period domestic glazed dishes on retained rear cupboard shelves')
 release(s);del s;s=use(h,ROW);tiles(s,face)
 for x0,x1 in zip(np.linspace(-2.95,2.92,4)[:-1],np.linspace(-2.95,2.92,4)[1:]):mult(s,r'OB_Deck',[x0,.20,.02],[x1,.28,.85],'Genuine domestic porch boards and joints at original physical threshold')
 for x0,x1 in [(-2.970,-2.835),(2.850,2.985)]:
  mult(s,r'OW_Posts',[x0,.21,.775],[x1,2.60,.895],'Full original porch posts with true cedar texture, profiled corners and identical bearing extents',lambda q:cut(q,[[4.54,3.69,-.012],[4.68,4.96,.11]]))
 mult(s,r'HK_Plate',[-3.095,2.43,.745],[3.08,2.63,.935],'Real timber spanning beam at the original porch head')
 # Weathering is recorded in the source PBR; fit the actual small steel-front projecting entrance canopy and put its structural arms on the posts, not through the occupied porch.
 mult(s,r'HT_.*',[-3.113,2.432,-.143],[3.124,2.70,1.125],'Actual standing seam roof above the family veranda; natural narrow shadow in front of private room')
 # The original railing is a true steel bar assembly. Three 1.91 m modules retain the source pitch/thickness with separate outer returns; do not stretch a single donor guard across six metres or use the drying poles to normalize its rail height.
 for x0,x1 in zip(np.linspace(-2.87,2.86,4)[:-1],np.linspace(-2.87,2.86,4)[1:]):mult(s,r'OB_Guard',[x0,2.997,1.249],[x1,3.840,1.324],'Actual one-storey family balcony guarding at original 843 mm height',lambda q:cut(q,[[.75,2.90,.754],[2.90,4.20,.888]]))
 for x0,x1,a,b in [(-2.874,-2.805,.77,.865),(2.792,2.861,2.79,2.872)]:
  mult(s,r'OB_Guard',[x0,2.997,.686],[x1,3.839,1.251],'Genuine short steel balustrade returns at outer two ends',lambda q,a=a,b=b:cut(q,[[a,2.90,-.04],[b,4.20,.751]]))
 mult(s,r'OB_PoleUprights',[-2.69,3.815,.78],[2.63,4.33,1.309],'Original raised laundry bar supports separate from the guard')
 release(s);del s;s=use(h,'room-futon-kit');q=s.parts['FTL_Shikibuton'][0]
 # Hand-aired summer bedding on the real rail: cut the original padded 2.10m shikibuton mesh at 53mm station intervals before bending, retaining seams and its cover UVs; unchanged width, thickness and developed length. Inner tail stays clear of the floor, outer tail of the ground floor canopy.
 def fold(p):
  x,y,z=p.T;t=z+.29;r=.095;theta=np.clip(t/r,-np.pi/2,np.pi/2);rad=r+y-.05;crease=.009*np.sin((x+1.35)*np.pi*3)*(1-np.cos(theta))
  return np.stack([x+2.19,3.795+rad*np.cos(theta)-np.maximum(0,np.abs(t)-r*np.pi/2),1.293+rad*np.sin(theta)+crease],axis=1)
 for z0,z1 in zip(np.linspace(-1.051,1.051,42)[:-1],np.linspace(-1.051,1.051,42)[1:]):
  slab=cut(q,[[-1.38,-.01,z0],[-.31,.15,z1]]);s.add(slab,'Actual Japanese shikibuton airing on the physical balcony rail in warm August',fold)
 release(s);del s;s=use(h,'room-table-clock-kit')
 onfloor(s,r'MC_.*',[.06,1.796,-2.962],'Period domestic tambour clock with modeled dial/hands on the real family kitchen shelf',-7)
 release(s);del s;return h
def weaver():
 h=House('weaver',ROW,'Weaver home: 1907 measured compound, open summer screens and an actual timber loom in scanned domestic rooms',[-16.56,0,-51.90],np.pi/2);h.report={'donors':[h.meta],'protected':'The original covered engawa, family entrance threshold, native raised room and gallery levels survive. The private door remains closed. A complete separately sourced loom replaces the four former primitive representations. No claim this machine comes from the Kyoto survey or represents a particular Japanese museum specimen.'}
 def S(p):
  x,y,z=p.T;return np.stack([lin(z,-7.114,7.114,-3.65,3.66),piece(y,[0,3.20,3.82,4.95],[.08,3.17,3.62,4.54]),lin(-x,-5.81,5.81,-4.42,.99)],axis=1)
 faces=survey(h,'kyoh_data_data77__16',S,3.12,([] ,[[[-6,-1,-1.20],[6,3.245,3.0]]]))
 tiles(h,faces)
 for x0,x1 in zip(np.linspace(-3.42,3.45,5)[:-1],np.linspace(-3.42,3.45,5)[1:]):mult(h,r'OB_Deck',[x0,.195,.0],[x1,.28,1.04],'Weathered entire real external Japanese deck board array at original engawa level')
 for x0,x1 in [(-3.485,-3.35),(3.335,3.47)]:
  mult(h,r'OW_Posts',[x0,.21,.97],[x1,2.60,1.09],'Existing engawa-post bearing, genuine grain and corner chamfers',lambda q:cut(q,[[4.54,3.69,-.012],[4.68,4.96,.11]]))
 mult(h,r'HK_Plate',[-3.58,2.432,.94],[3.595,2.630,1.13],'Real cedar beam at the original gallery head')
 # The historic compound changes ridge height and has two linked roof volumes. The open timber gallery and its true shelter remain outside the domestic interior.
 for a,b in [(-3.632,.015),(.015,3.662)]:mult(h,r'HK_(?!GutterFunnel|Spout).*',[a,2.39,-.110],[b,3.02,1.28],'Actual linked Japanese timber gallery eaves with ceramic tile, end trim and pressed-metal gutter')
 mult(h,r'SG_Door(?!Step).*',[-3.427,.266,-.879],[-2.906,2.186,-.784],'Original Japanese domestic timber door leaves retained closed at the recessed private threshold')
 # Side and far wall of the gallery have visible 3D overlapping cedar boards and separately fixed vertical cover battens.
 band=lambda q:cut(q,[[.21,2.205,-.09],[1.96,2.77,.11]])
 for a,b,c,d in [(-2.83,3.37,.277,.492),(-2.84,3.38,2.75,3.244)]:
  for x0,x1 in zip(np.linspace(a,b,5)[:-1],np.linspace(a,b,5)[1:]):mult(h,r'FCLG_Boards(Battens)?',[x0,c,-.002],[x1,d,.052],'Timber spandrel of true cover-jointed cedar courses above and below open summer screens',band)
 release(h);s=use(h,SHO)
 # Three independent 1.8–2.2 m timber openings. The original Japanese shoten-kit leaf includes fine lattice and washi. Move actual leaf geometry along its grooves, leave a clear half-width opening at each bay.
 for i,(a,b,side) in enumerate([(-2.855,-.97,-1),(-.945,1.07,1),(1.10,3.389,1)]):
  sel='SJY_.*';qs=[q for name,ms in s.parts.items()if re.fullmatch(sel,name)for q in ms];ab=bounds(qs);F=affine(*ab,[a,.495,-.063],[b,2.696,.071]);dist=(b-a)*.384
  for q in qs:
   n=q['name'].split('/')[-1];off=(-dist if side<0 and '_LeafR_'in n else dist if side>0 and '_LeafL_'in n else 0)
   if any(v in n for v in ['Kokabe','Crown']):continue
   s.add(q,'Actual tracked yukimi-shoji with a slid-open summer leaf and grooves',lambda p,off=off:F(p)+[off,0,0])
  # Through-carved ranma replaces opaque panel over each light. The paper backing is deliberately excluded in the warm-season workroom.
  mult(s,r'FSR_Ranma(Frame|Kumiko)',[a+.086,2.215,-.036],[b-.085,2.686,.028],'Open ranma transom with actual lattice and separate wood frame')
 release(s);del s;s=use(h,'yashiki')
 # Precisely isolate two non-duplicate cohorts from the actual Ichinoe Nanushi Yashiki interior. Only woodwork/boards representing pre-2004 restored interiors are included; no outdoor roof, modern museum display or text from the survey is used.
 for q in s.ms:
  mid=q['m'];p=q['P'];ix=q['I'];c=p[ix].mean(1)
  if mid==6:
   lo=np.array([-9.17,.60,5.02]);hi=np.array([-5.12,3.02,8.90]);ke=((c>=lo)&(c<=hi)).all(1)&~((c[:,2]>8.03)&(c[:,1]>.85))&~((c[:,0]>-5.59)&(c[:,1]>.87));F=lambda p:np.stack([p[:,0]+5.82,p[:,1]-.67+.293,p[:,2]-9.06],axis=1)
  else:
   lo=np.array([-11.96,.60,1.03]);hi=np.array([-9.31,3.18,4.92]);ke=((c>=lo)&(c<=hi)).all(1)&~((c[:,2]>4.15)&(c[:,1]>.86))&~((c[:,0]<-11.63)&(c[:,1]>.85));F=lambda p:np.stack([p[:,0]+12.67,p[:,1]-.69+.293,p[:,2]-5.09],axis=1)
  if not ke.any():continue
  s.add(take(q,ix[ke]),'Actual recording of raised tatami/woodwork beside the loom, rear of public sightline'if mid==6 else 'Scanned adjoining boarded alcove and real wood interior shadows; not a photograph on the wall',F)
 release(s);del s;s=use(h,'traditional-timber-loom')
 # This museum-style model has a glass showcase, plinth and black pedestal. Take ONLY the modeled timber mechanism and woven cloth, retain exact 10mm source units. The quarter-turn sits it naturally in the previous working footprint. Not presented as a scan of a Japanese museum loom.
 ms=[q for q in s.ms if q['m']in(3,4)];a,b=bounds(ms);c=(a+b)*.5;c[1]=a[1];R=rmat(76.0)
 for q in ms:s.add(q,'Complete actual timber floor loom, operated beam/shaft assembly with cloth; display case and pedestal removed',lambda p:(p-c)*.010@R.T+[.44,.307,-1.73])
 h.report['loom_origin']='Original TRADITIONAL WEAVING MACHINE REPLICA by eeelabvisual, CC BY. Only wood structure and cloth survive; genuine 1.91 m machine, not a new CAD surrogate.';release(s);del s;return h
def manifest():
 keys=['komatsu','moriyama','tada','weaver'];objs={'komatsu':[*range(1070,1083),*range(1084,1094)],'moriyama':[*range(1412,1416),*range(1417,1434),1440,*range(1443,1451),*range(1730,1734)],'tada':[*range(1111,1117),1769,1770,*range(1773,1781),*range(1782,1788),*range(1789,1793),1794,1795],'weaver':[*range(1131,1137),*range(1749,1757),*range(1758,1765),*range(1765,1769)]};n={q['id']:q['name']for v in json.loads((P/'metadata/native-openings.json').read_text()).values()for q in v['objects']}
 docs=[json.loads((O/('aki-'+k+'-provenance.json')).read_text())for k in keys];mods=[{'id':d['id'],'url':'architecture/'+d['id']+'.glb'}for d in docs];ins=[{'model':d['id'],'position':d['position'],'yaw':d['yaw'],'scale':[1,1,1],'label':d['title']}for d in docs];rm=[n[i]for k in keys for i in objs[k]];assert len(rm)==len(set(rm));wr(O/'aki-north-placements.json',{'models':mods,'instances':ins});wr(O/'aki-north-removals.json',{'objectNames':rm,'solids':[],'extraWalk':[],'actions':[]});wr(O/'AKI-NORTH-provenance.json',[{k:v for k,v in d.items()if k not in ['sources_by_node','component_spans_by_material','image_source_sizes']}for d in docs])
if __name__=='__main__':
 if sys.argv[1]=='manifest':manifest()
 else:globals()[sys.argv[1]]().save()
