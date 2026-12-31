"""Source-measured 1938 and 1949 shells and original Japanese family-house assets, in three old Aki parcels.
All meshes are extracted from the recorded third-party originals; no template building generator.
"""
from fabricator import *
from PIL import ImageFile
ImageFile.MAXBLOCK=max(ImageFile.MAXBLOCK,8388608)
from model_parts import rmat
D=P;SUR=P/'survey-meshes';ROW='house-shitamachi-rowhouse-kit';BOX='house-tokyo-box-b-kit';SUB='house-suburban-a-kit';KOBA='tokyo-machi-koba-workshop-kit';NAR='house-tokyo-narrow-c-kit'
def cut(q,box):return clip(q,box,False)
def absent(q,box):return clip(q,box,True)
def take(q,ix):
 ids,i=np.unique(ix,return_inverse=True);return {**q,'P':q['P'][ids],'N':q['N'][ids],'uv':q['uv'][ids],'I':i.reshape(-1,3).astype('i4'),'col':None}
def affine(a,b,c,d):
 a,b,c,d=map(np.array,(a,b,c,d));return lambda p:(p-a)*(d-c)/np.maximum(1e-6,b-a)+c
def mult(s,rule,c,d,role,pre=None):
 qs=[pre(q) if pre else q for n,ms in s.parts.items()if re.fullmatch(rule,n)for q in ms];qs=[q for q in qs if len(q['I'])];assert qs,rule
 a,b=bounds(qs);F=affine(a,b,c,d)
 for q in qs:s.add(q,role,F)
 return F
def onfloor(s,rule,xyz,role,yaw=0):
 qs=[q for n,ms in s.parts.items()if re.fullmatch(rule,n)for q in ms];assert qs,rule
 a,b=bounds(qs);c=(a+b)*.5;c[1]=a[1];R=rmat(yaw);s.select(rule,lambda p:(p-c)@R.T+xyz,role)
def use(primary,source):
 if primary.src==source:return primary
 a=House(primary.k,source,primary.name,primary.world,primary.rot)
 for v in ['w','raws','record','scanm','scanlock','texSizes','mh','report']:setattr(a,v,getattr(primary,v))
 primary.report['donors'].append(a.meta)
 if a.lodmeta:primary.report.setdefault('offline_decorative_mesh_budget',{})[source]=a.lodmeta
 return a
def release(a):a.g.mm.madvise(mmap.MADV_DONTNEED)
def survey(s,k,F,profile,protect):
 meta=json.loads((SUR/(k+'.json')).read_text());f=SUR/(k+'.glb');assert sh(f)==meta['normalized_sha256'];s.report['survey']=meta
 rl=[];roof=s.measured('kawara');walls=s.measured('stucco')
 for i,m in enumerate(G(f).meshes()):
  t=m['P'][m['I']];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);y=t.mean(1)[:,1]
  for role,sel,mat in [('Roof/eaves',(n[:,1]>.33)&(y>1.7),roof),('Surveyed upper and side fabric',(n[:,1]<=.33)&(y>.7),walls)]:
   if not sel.any():continue
   q=take(m,m['I'][sel]);q=tx(q,F)
   for a in (protect[0]if mat==roof else protect[1]):
    if len(q['I']):q=absent(q,a)
   if not len(q['I']):continue
   p=q['P'];n=q['N'];q['uv']=(np.stack([np.where(np.abs(n[:,0])>np.abs(n[:,2]),p[:,2],p[:,0]),-p[:,1]],axis=1)/1.75).astype('f4')if mat==walls else np.stack([p[:,0]/.154,p[:,2]/.154],axis=1).astype('f4')
   q['_source']=[k,role,'Official measured surface '+str(i)];s.raws[mat].append(q);s.record[(role,k+':'+str(i))]+=len(q['I'])
   if mat==roof:
    t=q['P'][q['I']];n2=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(n2,axis=1);n2/=np.maximum(area[:,None],1e-8)
    for face,nm,a in zip(t,n2,area):
     if a>.22 and .64<nm[1]<.994 and face.mean(0)[1]>profile:rl.append(face)
 return rl
def edgecut(q,a,b,sign):
 p=q['P'];I=q['I']
 if not len(I):return q
 e=b-a;d=sign*(e[0]*(p[:,2]-a[1])-e[1]*(p[:,0]-a[0]));di=d[I];good=(di>=-1e-6).all(1);bad=(di< -1e-6).all(1)
 if good.all():return q
 if bad.all():return take(q,I[:0])
 vv=np.concatenate([p,q['N'],q['uv']],axis=1);new=[];added=0
 base=vv[I[good]].reshape(-1,8)
 for ix in I[~(good|bad)]:
  out=[]
  for j in range(3):
   l=ix[j];r=ix[(j+1)%3];dl=d[l];dr=d[r]
   if dl>=-1e-6:out.append(vv[l])
   if (dl< -1e-6 and dr>1e-6)or(dl>1e-6 and dr< -1e-6):out.append(vv[l]+(vv[r]-vv[l])*(dl/(dl-dr)))
  for j in range(1,len(out)-1):new.extend([out[0],out[j],out[j+1]])
 if new:base=np.concatenate([base,np.asarray(new,'f4')])
 return {**q,'P':base[:,:3].copy(),'N':base[:,3:6].copy(),'uv':base[:,6:8].copy(),'I':np.arange(len(base),dtype='i4').reshape(-1,3),'col':None}
def tiles(s,faces):
 """Refit actual RCK kawara moulding to each irregular surveyed gable, preserving donor 260-mm gauge.
 U/steep pitch coordinates globally aligned; never scale pitch waves to fit roofs. Real UV+normals maintained."""
 q=s.parts['RCK_TilesFront'][0];m=s.measured('kawara');coverage=0;tr=0
 for tri in faces:
  a,b,c=tri;n=np.cross(b-a,c-a);n/=np.linalg.norm(n);rise=-n[[0,2]]/n[1];rr=np.linalg.norm(rise);ev=rise/rr
  # Ridge usually runs along our local X or Z. Snap only texture/grain axes within 2 degrees, not the actual measured plane.
  if min(abs(ev))<.036:ev=(np.array([np.sign(ev[0]),0]) if abs(ev[0])>.5 else np.array([0,np.sign(ev[1])]))
  eu=np.array([ev[1],-ev[0]]);sl=np.sqrt(1+rr*rr);t=tri[:,[0,2]];uu=t@eu;vv=(t@ev)*sl;wu=3.640;wv=4.095*np.sqrt(1+.499326**2);sign=np.sign((t[1,0]-t[0,0])*(t[2,1]-t[0,1])-(t[1,1]-t[0,1])*(t[2,0]-t[0,0]))
  for i in range(int(np.floor(uu.min()/wu)),int(np.floor(uu.max()/wu))+1):
   for j in range(int(np.floor(vv.min()/wv)),int(np.floor(vv.max()/wv))+1):
    def trf(p):
     x,y,z=p.T;u=x+i*wu;v=((.525-z)*np.sqrt(1+.499326**2)+j*wv)/sl;pad=np.stack([u,u],axis=1)*eu+np.stack([v,v],axis=1)*ev;height=a[1]+(pad-a[[0,2]])@rise+(y+.499326*z-5.608952)*.87+.042
     return np.stack([pad[:,0],height,pad[:,1]],axis=1)
    # only original tri positions relevant to this roof triangle before numerical normal/UV transform.
    orig=q['P'];coords=(orig[:,[0,2]]);cmin,cmax=uu.min()-i*wu,uu.max()-i*wu;vcoord=(.525-orig[:,2])*np.sqrt(1+.499326**2)+j*wv;ix=q['I'];ok=(orig[ix,0].max(1)>=cmin-.001)&(orig[ix,0].min(1)<=cmax+.001)&(vcoord[ix].max(1)>=vv.min()-.001)&(vcoord[ix].min(1)<=vv.max()+.001)
    if not ok.any():continue
    z=tx(take(q,ix[ok]),trf)
    for k in range(3):z=edgecut(z,t[k],t[(k+1)%3],sign)
    if not len(z['I']):continue
    z['uv']=z['uv']*5.5;z['_source']=[s.src,'Real kawara on surveyed plane','RCK_TilesFront'];s.raws[m].append(z);tr+=len(z['I'])
  coverage+=.5*np.linalg.norm(np.cross(b-a,c-a))
 s.record[('Actual ceramic wave tiles; clipped to measured roof planes','RCK_TilesFront')]+=tr;s.report['tiled_survey']={'measured_surface_triangles':len(faces),'fitted_surface_area_m2':round(float(coverage),3),'separate_imported_kawara_triangles':tr,'tile_gauge_m':.260}
def imai():
 h=House('imai',ROW,'Imai: 1938 measured machiya, projecting domestic oriel and working joinery bay',[-5.45,0,7.135],np.pi/2);h.report={'donors':[h.meta],'working_shop':'Native E and access remain at x=-3.79 z=10.915; real workbench, mounted tools and vise visible behind actual window.'}
 def f(p):
  x,y,z=p.T;return np.stack([-z*.687,piece(y,[0,2.5,3.1,4.98,7.312],[.09,2.82,3.04,4.99,5.93]),piece(x,[-2.573,-.9,1.14,2.573],[-3.62,-2.55,-.75,.78])],axis=1)
 lo=[[-8,-1,-2.2],[8,3.13,3.0]];upper=[[-2.99,3.54,-1.38],[1.76,4.66,2.8]]
 faces=survey(h,'kyoh_data_data79__103',f,4.38,([lo],[lo,upper]))
 tiles(h,faces)
 # Actual Edo merchant rowhouse two-leaf domestic joinery, intentionally closed, at native private entrance (not a public route).
 mult(h,r'SG_Door(?!Step).*',[2.105,.235,-.253],[3.175,2.475,-.052],'Private street-side dual cedar leaf, actual recessed track and lock')
 def pre(q):return cut(q,[[-10,-10,-.18],[9,9,.2]])
 for i,(a,b) in enumerate([(-2.805,-1.36),(-1.36,.085)]):
  mult(h,r'SG_(WindowFrames|WindowPanes|Window_Front_.*)',[a,.845,-.165],[b,2.54,-.058],'Two actual domestic glazed sash units',pre)
 # A pair of shallow oriels fitted to the same upper window aperture: their timber cheek and bottom shelf make their depth visible from the street at eye height.
 for i,(a,b)in enumerate([(-2.99,-.60),(-.60,1.76)]):
  mult(h,r'OW_(?!Infill|WindowScreens).*',[a,3.16,-.795],[b,4.88,-.405],'Street-facing real timber oriel, internally open')
 # Two separately placed full real tile-eave units, with preserved actual supporting arms, runner, gauge and cast gutter clips.
 for i,(a,b)in enumerate([(-4.57,-.02),(-.02,4.51)]):
  mult(h,'HK_(?!Spout|GutterFunnel).*',[a,2.64,-.76],[b,3.36,1.15],'Modular physical tiled engawa canopy, timber supports and metal half-round')
 mult(h,'SG_(Meter|MeterBoard|MeterDisplay|MeterMount|MeterPipe|MeterTerminal)',[.52,.55,-.049],[.83,1.57,.110],'Domestic analog service meter fixed to street-side pier')
 # Real overlapping clapboards and joint battens belong in the measured blank spandrels. Use a complete 1.75 m-wide uninterrupted strip over the original donor door; repeat the actual board course by height.
 band=lambda q:cut(q,[[.24,2.205,-.1],[1.96,2.775,.12]])
 for a,b,lo,hi in [(0.105,2.085,.29,2.72),(3.19,4.35,.29,2.72),(-2.79,.065,.29,.807)]:
  nr=round((hi-lo)/.570)
  for j in range(max(1,nr)):
   l=lo+(hi-lo)*j/max(1,nr);u=lo+(hi-lo)*(j+1)/max(1,nr)
   mult(h,r'FCLG_Boards(Battens)?',[a,l,-.025],[b,u,.030],'Actual overlapping cedar course and battens fitted around the recessed entrance',band)
 # Through the opened domestic screen the genuine living-ceiling lamp and upstairs hanging lantern are visible instead of the previous pair of white flat curtains.
 mult(h,r'S1_LightLiving(Shade)?',[-1.62,2.03,-1.57],[-1.19,2.68,-1.15],'Ground-floor room: real suspended domestic lamp')
 mult(h,r'S2_LightFront(Shade)?',[-.92,4.16,-2.02],[-.59,4.72,-1.65],'Upstairs room: real domestic lamp/shade')
 release(h);s=use(h,KOBA)
 ms=[q for q in s.ms if re.fullmatch('KF_FrontWindow0_.*',q['name'].split('/')[-1])];a,b=bounds(ms);F=affine(a,b,[-4.385,1.074,1.255],[-3.005,2.35,1.366])
 for q in ms:
  name=q['name'].split('/')[-1];off=.43 if any(v in name for v in ['InnerGlass','InnerSash','Crescent'])else 0;s.add(q,'Original metalworker window, street-side leaf drawn open 430 mm to reveal handtool board',lambda p,off=off:F(p)+[off,0,0])
 mult(s,'KF_(FrontHood|FrontHoodArms)',[-4.59,2.39,.03],[-2.99,2.77,1.62],'Separate folded steel hood and welded stays over work bay')
 def bench(p):
  x,y,z=p.T
  return np.stack([-3.065-(z+6.30)*.87, .183+(y-.10)*.99, .115+(x-.43)*1.04],axis=1)
 s.select(r'KF_(Bench(?!Socket).*|Vice.*|ToolBoard.*|ToolPins|Spanners|Saw.*|Hammer.*)',bench,'Real handtool pegboard, small vice and wooden-topped workbench in the original joinery bay')
 mult(s,r'KF_ShopLamp0.*',[-4.23,2.27,.10],[-3.18,2.49,.51],'Original period fluorescent twin-tube workshop fitting')
 release(s);del s;g=use(h,'town-shitamachi-diner-shopfront')
 for a,b,c,d in [(-2.77,-2.30,.88,2.51),(-.25,.02,.88,2.51),(-2.91,-2.57,3.58,4.61),(1.25,1.66,3.58,4.61)]:
  z=-.34 if c<2 else -.95;mult(g,r'DN_UpperCurtain0',[a,c,z-.032],[b,d,z+.032],'Real pleated domestic curtain, folded to jamb; room behind remains visible')
 # Strip commercial condiments from the donor dining suite and fit just its small, fully modeled family supper table and seats to the bottom room.
 mult(g,r'DN_Table0(Top|Feet|Legs|Edge)',[-2.18,.24,-1.92],[-1.08,.82,-1.23],'Domestic dining table visible through the ground-floor window')
 release(g);del g;s=use(h,'room-chest-of-drawers-kit')
 onfloor(s,r'TNS_.*',[.49,3.22,-1.63],'Full-size traditional tansu chest, original ironwork and drawer joinery in the upstairs bedchamber',-12)
 release(s);del s;return h
def nakatani():
 h=House('nakatani',BOX,'Nakatani: 1949 surveyed detached tiled home with stepped genkan and working domestic kitchen',[4.91,0,-.355],-np.pi/2);h.report={'donors':[h.meta],'protected':'Original open entrance apron, actual closed private door, native kitchen counter, basin, faucet, partially drawn curtain. No public door through the kitchen.'}
 def f(p):
  x,y,z=p.T;return np.stack([lin(z,-5.274,5.274,-2.54,2.54),piece(y,[0,3.25,5.0453],[.09,2.72,3.84]),lin(-x,-4.193,4.193,-3.51,.215)],axis=1)
 # Real survey roof plus original gable top. Native small entrance, housing and almost 1m deep kitchen bay are separate projections in front of this shell.
 allfront=[[-5,-1,-1.5],[5,2.70,2]];cut_side=[[-5,-1,-5],[-1.72,2.755,2]];face=survey(h,'kyoh_data_data77__82',f,2.7,([],[allfront,cut_side]))
 def precas(q):return cut(q,[[-1.48,.7,3.81],[-.05,2.7,4.16]])
 # Separate plan glazing: rendered clear real inner pane on one side, hinged/retracted outer leaf and the visible pre-existing faucet.
 mult(h,r'(HouseWindowsFront(Frames|Seals|Surrounds)|HouseWindow_F2_.*)',[.493,.975,.671],[2.175,2.30,.816],'Kitchen sash: cast aluminium casing, glass, crescent and separate head; right leaf open',precas)
 mult(h,r'HouseEntry_.*',[-2.02,.32,-.220],[-1.002,2.252,-.065],'Closed private house door with actual glazing slit hinges and pull, one metre behind open porch')
 mult(h,r'HousePorchLamp.*',[-.98,1.98,-.077],[-.85,2.22,.001],'Original genkan cut-glass porch lamp, not a modern display')
 mult(h,r'House(LetterBox.*)',[-2.254,1.06,-.05],[-2.01,1.48,.022],'Domestic posting slot and metal flap on side of original recess')
 # Use separate real sash assembly in the old narrow entry sidelight, not a replacement wall across the porch. Grid/surround has independent depth.
 mult(h,r'(HouseWindowsFront(Frames|Seals)|HouseWindow_F2_.*)',[-.975,.62,-.16],[-.335,2.223,-.066],'Slim glazed sidelight at private entrance',precas)
 # The nearest end wall is exchanged for the actual external model's punched ground-storey cedar cladding, two real sash/reveal groups, foundation vents and the inner wall return, instead of applying windows on the old opaque native end.
 def sf(p):
  x,y,z=p.T;return np.stack([-2.34+(x+3.0)*.88,piece(y,[0,.36,2.80,3.0],[.07,.326,2.73,2.84]),lin(z,-3.99,3.99,-3.31,-.006)],axis=1)
 h.select(r'House(CladdingLeft|WindowsLeft.*|Window_L1_.*|CornerLower(Back|Front)L|FoundationLeft|HouseFoundationLeft.*)|S1_WallLeft',sf,'Real weathered cedar return with actual punched side sash and original interior reveals',lambda q:cut(q,[[-3.20,-.01,-4.1],[-2.76,2.84,4.1]]))
 mult(h,r'House(Heater|HeaterRails|HeaterSeam|HeaterFlue|HeaterFlueSlots|HeaterPipes|HeaterValves)',[2.07,.85,-.006],[2.34,1.67,.14],'Small period flued exterior gas water heater beyond the kitchen, with pipes and valves')
 release(h);s=use(h,ROW);tiles(s,face)
 mult(s,r'HT_.*',[-2.51,2.55,-.56],[2.45,3.14,1.325],'Original folded standing-seam domestic lean-to and supporting arms over genkan and kitchen')
 release(s);del s;c=use(h,'room-cupboard-kit')
 rule=r'CBT_(Upper.*|Door[AB]|Pane[AB]|Bead[AB]|GlassPull[AB]|Hinge(Arm|Cup)[AB][01])';F=mult(c,rule,[.76,1.37,-.737],[1.88,2.48,-.365],'Actual wood and glazed wall cupboard above the sink, with two fitted shelves and hinges')
 shelves=[]
 for i in (1,2):
  m=c.parts['CBT_UpperShelf'+str(i)];lo,hi=bounds(m);shelves.append(float(F(hi.reshape(1,3))[0,1]))
 release(c);del c;s=use(h,'room-dishes-kit')
 for j,(u,k,ix)in enumerate([(1.04,'DWN',0),(1.28,'DCW',0),(1.52,'DDB',1),(1.07,'DHC',1)]):onfloor(s,k+'_Body',[u,shelves[ix]+.001,-.531],'Original unscaled dishes resting on actual cupboard shelf')
 # Source and native kitchen share the real old working counter. Kettle and rack occupy opposite landing areas, never the empty sink opening.
 release(s);del s;s=use(h,'room-pot-pan-kit');onfloor(s,r'PY_.*',[1.974,.908,.006],'Actual 258 mm stovetop kettle parked beside original kitchen basin',-22)
 release(s);del s;s=use(h,'room-dish-rack-kit');onfloor(s,r'DR_.*',[.825,.908,-.012],'Original wire draining rack and cup, on the other solid side of the actual basin',92)
 release(s);del s;return h
def arakawa():
 h=House('arakawa',SUB,'Arakawa: detached gabled suburban residence, sheltered garden loggia and occupied upper balcony',[-4.90,0,-8.245],np.pi/2);h.report={'donors':[h.meta],'protected':'The lower outdoor gallery and its northern side remain open, with original vegetable garden, climbing beans, clothes and lifted family floor.'}
 def F(p):
  x,y,z=p.T;w=((y-2.90)/.22).clip(0,1);return np.stack([x*(2.05*(1-w)+1.80*w)/3.60,piece(y,[0,.36,3.12,5.76,7.598],[.07,.351,2.90,4.96,6.12]),lin(z,-4.20,4.20,-4.75,-.07)*(1-w)+lin(z,-4.20,4.20,-4.28,-.50)*w],axis=1)
 h.select(r'House(Barge.*|Drip.*|EaveFlashing.*|Fascia.*|Ridge.*|RoofDeck.*|Slates.*|SnowGuards.*|Soffit.*|Gutter.*|DownpipeBack.*|Corner(Upper|Lower)Back.*|Siding(Lower|Upper)(Back|Left|Right).*|Belt(Back|Left|Right)|Window_[BLR].*|Windows(Back|Left|Right).*|Vent(Bath|Hall|Rear).*|Foundation(Back|Left|Right)|HouseFoundation(Back|Left|Right).*)',F,'Full imported gabled residence: individual slates, punched side/back siding, real sash and rainwater system')
 h.select(r'S[12]_(WallLeft|WallRight|WallBack|LightLiving|LightLivingShade|LightFront|LightFrontShade|Skirting|Cornice)',F,'Punched internal room linings, cornices and period pendant lights behind the three actual side and rear window faces')
 h.select(r'S[12]_WindowReveals',F,'Original aluminium reveal faces align native rooms to imported side sash openings',lambda q:cut(q,[[-6,-1,-6],[6,8,3.95]]))
 def notfront(q):
  return absent(q,[[-3.0,3.12,4.0],[2.92,5.84,4.50]])
 h.select(r'House(SidingUpperFront.*|BeltFront|CornerUpperFront.*)',F,'Remaining original upper corner casings and end strips around true balcony window',notfront)
 def down(q):return cut(q,[[.18,.55,3.98],[2.55,2.49,4.40]])
 def top(q):return cut(q,[[-2.8,3.75,3.98],[-.89,5.42,4.40]])
 mult(h,r'House(Window_F1_.*|WindowsFront(Frames|PanesGlass|Seals))',[-1.804,.689,-.176],[1.275,2.36,-.065],'Original garden-facing big slide, punched return and two true glazed leaves',down)
 mult(h,r'House(Window_F2_.*|WindowsFront(Frames|PanesGlass|Seals))',[-1.375,2.97,-.61],[.997,4.46,-.504],'Open-plan bedroom/garden balcony sliding light',top)
 mult(h,r'HouseCanopy(?!Pipe).*',[-2.20,2.45,-.50],[2.28,2.83,1.55],'Covered family gallery from actual galvanized/board soffit, no opaque front wall')
 mult(h,r'House(GasMeter.*|Tap.*)',[1.78,.13,-.075],[2.02,1.19,.027],'Gas service dial, fittings and water tap beside garden')
 mult(h,r'HousePorchLamp.*',[-1.93,1.95,-.071],[-1.79,2.20,.046],'Small working-area metal-capped garden lamp')
 release(h);s=use(h,NAR)
 # Bulkhead shortened so the actual existing dry towel rail and nested domestic room behind stay visible.
 mult(s,r'HouseBalcony(?!Pipe).*',[-1.865,2.876,-.505],[1.81,3.275,.729],'Actual balcony slab with low 23 cm parapet, copper drain and cap flashing; clothes remain visible over the low kerb')
 release(s);del s;s=use(h,ROW)
 mult(s,r'OB_Guard',[-1.838,3.24,-.472],[1.783,3.931,.707],'Actual non-opaque steel balcony guard: independently modeled open rails and stanchions')
 mult(s,r'OB_PoleUprights',[-1.32,3.70,.206],[1.35,3.984,.443],'Actual projecting laundry-pole supports behind retained original towels and galvanized rail')
 release(s);del s;g=use(h,'town-shitamachi-diner-shopfront')
 for a,b,c,d,z in [(-1.75,-1.31,.71,2.34,-.343),(.92,1.23,.71,2.34,-.343),(-1.29,-.72,3.04,4.42,-.732)]:
  mult(g,r'DN_UpperCurtain1',[a,c,z-.036],[b,d,z+.036],'Individual pleated cotton household curtains drawn to the sides, no solid panel behind the windows')
 release(g);del g;s=use(h,'room-table-kit')
 onfloor(s,r'DT4_.*',[.42,.346,-2.07],'Actual 1.35 m four-person family dining table, no commercial countertop',-9)
 release(s);del s;s=use(h,'room-electric-fan-kit')
 onfloor(s,r'FF_.*',[-.997,.346,-1.16],'Domestic swing fan for the August living room; original 978 mm shaft, wire guard and physically separate blades',12)
 release(s);del s;return h
BUILD={'imai':imai,'nakatani':nakatani,'arakawa':arakawa}
NAMES={'imai':'W1 Imai house','arakawa':'W3 Arakawa','nakatani':'E2 Nakatani'}
RM={'imai':[444,473,*range(432,444),*range(446,451),*range(454,461),*range(465,473),*range(475,487),*range(492,503),*range(503,510)],'nakatani':[1215,*range(1232,1250),*range(1265,1274),*range(1284,1300)],'arakawa':[1309,1310,1311,1351,1352,1353,1326,1367,*range(1315,1325),*range(1339,1346),*range(1358,1367),*range(1369,1378),*range(1382,1389)]}
def manifest():
 docs=[json.loads((O/('aki-'+k+'-provenance.json')).read_text())for k in BUILD];native=json.loads((P/'metadata/native-openings.json').read_text());mods=[];inst=[];rm=[]
 for k,d in zip(BUILD,docs):
  mods.append({'id':d['id'],'url':'architecture/'+d['id']+'.glb'});inst.append({'model':d['id'],'position':d['position'],'yaw':d['yaw'],'scale':[1,1,1],'label':d['title']});objs=[q for q in native[NAMES[k]]['objects']if q['id'] in RM[k]];assert len(objs)==len(RM[k]);rm+=[q['name']for q in objs]
 wr(O/'aki-homes-placements.json',{'models':mods,'instances':inst});wr(O/'aki-homes-removals.json',{'objectNames':rm,'solids':[],'extraWalk':[],'actions':[]});wr(O/'AKI-HOMES-provenance.json',[{k:v for k,v in d.items()if k not in ['sources_by_node','component_spans_by_material','image_source_sizes']}for d in docs])
if __name__=='__main__':
 if sys.argv[1]=='manifest':manifest()
 else:
  h=BUILD[sys.argv[1]]();h.save()
