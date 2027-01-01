"""Targeted Hoshino source correction. Preserve every unrelated source assembly and original action. No published inputs modified."""
from build import *
from copper import clean,patch
from PIL import ImageFile
ImageFile.MAXBLOCK=max(ImageFile.MAXBLOCK,8388608)
def subset(q,inds):
 ii=q['I'][inds];ids,i=np.unique(ii,return_inverse=True);return {**q,'P':q['P'][ids],'N':q['N'][ids],'uv':q['uv'][ids],'I':i.reshape(-1,3).astype('i4'),'col':None}
def outs(q,box):return clip(q,box,True)
def mult(s,rule,low,high,role,pre=None):
 Q=[pre(q)if pre else q for n,ms in s.parts.items()if re.fullmatch(rule,n)for q in ms];Q=[q for q in Q if len(q['I'])];assert Q,rule;a,b=bounds(Q);F=lambda p:(p-a)*(np.array(high)-low)/np.maximum(b-a,.0000001)+low
 for q in Q:s.add(q,role,F)
 return F
def use(primary,src):
 a=House(primary.k,src,primary.name,primary.world,primary.rot)
 for k in ('w','raws','record','mh','texSizes','scanm','scanlock'):setattr(a,k,getattr(primary,k))
 return a
def main():
 h=House('hoshino','tokyo-kanban-kenchiku-shophouse-kit','Hoshino Camera: repaired real fixed display, separated copper relief and new period ceiling/extension roof',[3.67,0,7.3],-np.pi/2)
 def F(p):
  x,y,z=p.T
  return np.stack([lin(x,0,4.55,-4.12,.63),piece(y,[0,.10,.675,2.14,2.70,3.6,6.4,8.75],[.07,.145,.48,2.26,2.61,3.47,5.65,7.34]),piece(z,[-9.57,-.25,0,.33],[-5.64,-.24,0,.30])],axis=1)
 # The commercial fixed display is NOT the donor dwelling's closed two-leaf entrance in front of another window.
 # Retain original sill, four actual solid window frames, glazing and lower apron; discard redundant internal donor door leaves/rails.
 skip=r'FCUG_(ShowCase|ShowShelf|Door[LR].*|DoorRails|StoneStep|ShowWindowGlass|SlatGlass)'
 def raised(n):
  if not re.fullmatch('FCUG_(PierPlates[01]|Scales)(Brown|Green|Dark)|FCUC_Plates(Brown|Green|Dark)',n):return F
  def T(p):
   q=p.copy();b=.054 if 'PierPlates'in n else -.002;color=n.split('_')[-1];height=.006 if color.endswith('Green')else .010 if color.endswith('Dark')else .014
   q[:,2]+=height*np.clip((q[:,2]-b)/(.009 if 'PierPlates' in n else .012),0,1)
   return F(q)
  return T
 sign=[[-2.99,2.73,.051],[2.99,3.43,1.5]]
 def fixed(q,rule):
  n=q['name'].split('/')[-1]
  if n in ('FCUG_Pier0','FCUG_Pier1'):patch(h,n,F,rule,sign);return
  if n.startswith('FCUG_PierPlates'):q=clean(q)
  z=tx(q,raised(n))
  # Original physical business plate must remain foreground: trim only donor relief protruding into the rear of its actual body.
  if n.startswith(('FCUG','FCUC','FCUU')) and any(s in n for s in ['Course','Scales','Plates','PierFrame','Pier','Wall','LatticeHead']):
   z=outs(z,sign)
  h.add(z,rule)
 for n,ms in h.parts.items():
  if re.fullmatch('FCUG_.*|FCU[UC]_.*',n)and not re.fullmatch(skip,n)and n not in ('FCUU_Blinds','FCUU_BlindBars'):
   for q in ms:fixed(q,'Original wall/fixed-sash assembly; separated physical copper relief')
 def blinds(p):
  x,y,z=p.T;scale=np.where(x<1.63,.23,np.where(x<2.89,.68,.91));wp=p.copy();wp[:,1]=5.89+(y-5.89)*scale;return F(wp)
 h.select(r'FCUU_(Blinds|BlindBars)',blinds,'Original partial bamboo shade in each upper window')
 # The donor side vitrine deliberately has two side panes; use the central two genuine door frames as permanent fixed center sash (not functioning false door). Their inner surfaces are re-seated on the exact adjacent side-window front depth. Pulls and duplicate back glazing are excluded.
 for q in [*h.parts['FCUG_DoorL'],*h.parts['FCUG_DoorR']]:h.add(q,'Original two central sash frames adapted as fixed permanent window mullions, flush with the actual side lights',lambda p:F(p+[0,0,.05]))
 # Exactly one outward face for each of the four real display sash plus four translucent upper transom panes. Retain original physical pane perimeter and coordinate data; eliminate duplicate rear glass and side-wall surfaces.
 for name in ('FCUG_ShowWindowGlass','FCUG_DoorLGlass','FCUG_DoorRGlass','FCUG_SlatGlass'):
  for q in h.parts[name]:
   t=q['P'][q['I']];e=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm=e/np.maximum(np.linalg.norm(e,axis=1)[:,None],1e-12);z=t.mean(1)[:,2];sel=(norm[:,2]>.98)&(z>z.max()-.0007);assert sel.sum()>=2
   q=subset(q,sel)
   if 'Door'in name:
    def P(p):
     p=p.copy();p[:,1]=lin(p[:,1],.548,2.088,.684,2.091);p[:,2]+=.05;return F(p)
    z=tx(q,P)
   else:z=tx(q,F)
   frosted=name=='FCUG_SlatGlass';mi=h.mat(q['m']);mat=copy.deepcopy(h.w.j['materials'][mi]);label='Hoshino transom / single actual frosted panel'if frosted else 'Hoshino fixed display / single actual dielectric surface';mat['name']=label;mat['pbrMetallicRoughness'].update(baseColorFactor=[.92,.942,.947,.34]if frosted else[.94,.965,.972,.075],roughnessFactor=.38 if frosted else .060,metallicFactor=0)
   existing=next((i for i,m in enumerate(h.w.j['materials'])if m.get('name')==label),None);mi=existing if existing is not None else len(h.w.j['materials'])
   if existing is None:h.w.j['materials'].append(mat)
   h.raws[mi].append(z);h.record[('One actual original outward dielectric face per fixed display pane and clerestory; no back surface',name)]+=len(z['I'])
 h.select(r'SU_(SideWalls|TopDeck|Rear.*|FrontDeck.*|LeftTin.*|RightTin.*|MatBorders|Floor|FrontLamp.*|Ceiling.*|Partition.*|Fusuma.*)',F,'Actual unchanged upper structure and room depth')
 h.select(r'RF_.*',F,'Original hipped tile and tinned gable roof construction')
 for rule,c,d in [(r'FTLG_(Hood|HoodBrackets|HoodSeams)',[.60,2.42,-.04],[4.12,2.68,.71]),(r'FTLG_(HeadCurve|HeadPanel|Keystone)',[.63,2.53,-.05],[4.12,3.50,.035])]:
  Q=[q for q in h.ms if re.fullmatch(rule,q['name'].split('/')[-1])];a,b=bounds(Q)
  h.select(rule,lambda p,A=a,B=b,C=np.array(c),D=np.array(d):(p-A)*(D-C)/np.maximum(B-A,1e-6)+C,'Actual entrance-extension weather hood')
 rule=r'FCUG_(Pier0|PierFrame0|PierPlates0.*)';Q=[q for q in h.ms if re.fullmatch(rule,q['name'].split('/')[-1])];a,b=bounds(Q)
 # No overlapping 4mm copied pier edge against the original east copper terminal. Secondary reveal starts 25mm within the existing native wall/boundary.
 for q in Q:
  n=q['name'].split('/')[-1];F0=lambda p:(p-a)*(np.array([.80,2.61,.012])-np.array([.654,.145,-.241]))/np.maximum(b-a,1e-6)+[.654,.145,-.241]
  if n=='FCUG_Pier0':patch(h,n,F0,'Actual narrow entrance pier, original pigment transfer');continue
  if n.startswith('FCUG_PierPlates'):q=clean(q)
  h.add(q,'Actual entrance reveal cladding, clear of original public door',F0)
 # Replace original native giant ceiling block with actual imported Japanese ceiling panel and unambiguous physically based neutral scanned plaster at lower face 3.145. Structural height remains fixture-compatible.
 Q=h.parts['SU_Ceiling'];a,b=bounds(Q);F2=lambda p:(p-a)*(np.array([4.12,3.192,.01])-np.array([-4.12,3.145,-5.77]))/np.maximum(b-a,1e-6)+[-4.12,3.145,-5.77]
 ceiling_mat=h.measured('plaster')
 for q in Q:
  z=tx(q,F2);p=z['P'];z['uv']=np.stack([p[:,0]/1.75,p[:,2]/1.75],axis=1).astype('f4');h.raws[ceiling_mat].append(z);h.record[('Original Japanese ceiling structure refitted to existing workroom, independent scanned plaster','SU_Ceiling')]+=len(z['I'])
 # Actual separately modeled cedar battens, mild rather than high frequency texture, each bay is a broad normal-width skimmed panel.
 for v0,v1 in [(-5.70,-3.86),(-3.84,-2.00),(-1.98,-.14)]:
  mult(h,r'SU_CeilingBattens',[-4.105,3.118,v0],[4.105,3.148,v1],'Authentic timber lining battens below original ceiling panel, no artificial black grid')
 h.report.update({'protected':'Floor .145m, all original internal walls and room volume, photography counter, shelving/cameras, resident [6.17,.145,4.96], all entrances, original right-side door/corner panes and all actions. Original sign and blade remain. Old prototype ceiling and rear low sheet roof replaced; full external building bounds and body collision unchanged.','single_display_dielectric':True,'repaired_main_wall_to_copper_relief':True,'gaps':'The top of original native ceiling and old underside overlapped within 1.6mm; two original roof envelopes now independently assembled. Ceiling underside y=3.145 vs 3.150 before.'})
 h.g.mm.madvise(mmap.MADV_DONTNEED);s=use(h,'tokyo-machi-koba-workshop-kit')
 def F3(p):
  x,y,z=p.T;return np.stack([lin(x,8.33,15.54,.650,4.121),piece(y,[5.72,6.78,6.89],[3.26,3.515,3.585]),lin(z,-9.25,.15,-5.755,-.032)],axis=1)
 s.select(r'RTN_(BargeBoards|Drip[LR]|EaveClosers|RidgeCap|RidgeClosers|Seams[LR]|Sheets[LR]|SkylightBars[LR]|Skylights[LR])',F3,'Genuine independent folded metal low extension roof, closes old cut behind 3.5m high studio fascia')
 h.report['extensionRoofSource']=s.meta;h.report['roof_division']='A separate genuine folded-metal short gable begins at local u=.650, outside upper floor u<=.63. Upper timber room roof remains unchanged. Existing closed glazed roof inserts serve attic only; the darkroom remains below its opaque plaster lining.'
 s.g.mm.madvise(mmap.MADV_DONTNEED);return h
if __name__=='__main__':main().save()
