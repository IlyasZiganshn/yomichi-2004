"""Planning only, not admitted runtime navigation. Proposed loop links on exact conservative geometry."""
import numpy as np,json,math,heapq
from scipy.ndimage import distance_transform_edt,binary_fill_holes,label
from PIL import Image,ImageDraw
from pathlib import Path
P=np.load('south-r18/full-raster.npz');pitch=float(P['pitch']);lo=P['lo'];ground=P['ground'];occ=P['native']|P['edge']|P['imp']|P['solid'];road=P['road'];old=P['oldmask']
# Fill small enclosed building footprints; do not route through window or doorway into an empty model.
filled=binary_fill_holes(occ);holes=filled&~occ;lab,n=label(holes);counts=np.bincount(lab.ravel());ids=np.where((counts>0)&(counts*pitch*pitch<360)&(np.arange(len(counts))>0))[0];obs=occ|np.isin(lab,ids)|~ground
dist=distance_transform_edt(~obs)*pitch
# 2.70m full-width pedestrian/one-way lane: 1.35m from visible obstacle plus cell half-diagonal.
# Route endpoints may lie in existing road center, branch around precise artifacts.
W,H=dist.shape[1],dist.shape[0]
def cell(q):
 x,z=q;return (math.floor((z-lo[1])/pitch),math.floor((x-lo[0])/pitch))
def world(q):
 y,x=q;return [(x+.5)*pitch+lo[0],(y+.5)*pitch+lo[1]]
def route(a,b,clear,crop,avoid_existing=False):
 y0,x0=cell([crop[0],crop[1]]);y1,x1=cell([crop[2],crop[3]]);mask=(dist>=clear);mask[:y0,:]=False;mask[y1+1:,:]=False;mask[:,:x0]=False;mask[:,x1+1:]=False
 def snap(q):
  y,x=cell(q);ky,kx=np.where(mask[max(0,y-12):min(H,y+13),max(0,x-12):min(W,x+13)]);yy=ky+max(0,y-12);xx=kx+max(0,x-12);k=np.argmin((yy-y)**2+(xx-x)**2);return int(yy[k]),int(xx[k])
 start,end=snap(a),snap(b)
 if avoid_existing:
  # Existing lanes excluded beyond endpoint collars, so proposed closure adds a real alternative path.
  Y,X=np.ogrid[:H,:W];near=(Y-start[0])**2+(X-start[1])**2<(4/pitch)**2;near|=(Y-end[0])**2+(X-end[1])**2<(4/pitch)**2
  mask &= ~((distance_transform_edt(~road)*pitch<1.8)&~near)
 g={start:0};parent={};Q=[(0,0,start)];moves=[(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]
 while Q:
  _,v,u=heapq.heappop(Q)
  if v!=g[u]:continue
  if u==end:break
  for dy,dx in moves:
   p=u[0]+dy,u[1]+dx
   if not(0<=p[0]<H and 0<=p[1]<W and mask[p]):continue
   if dy and dx and not(mask[u[0]+dy,u[1]] and mask[u[0],u[1]+dx]):continue
   # Prefer existing lanes and moderate clearance; discourage arbitrary field crossing.
   c=math.hypot(dx,dy)*(1+.22/max(.15,dist[p]-clear+.15)+(0 if road[p] else .35))
   w=v+c
   if w<g.get(p,1e15):g[p]=w;parent[p]=u;h=math.hypot(p[0]-end[0],p[1]-end[1]);heapq.heappush(Q,(w+h,w,p))
 else:return None
 q=end;path=[q]
 while q!=start:q=parent[q];path.append(q)
 path=path[::-1]
 # Simplify only if every intermediate sampled point stays clear.
 def direct(a,b):
  l=math.hypot(b[0]-a[0],b[1]-a[1]);N=max(1,int(l*3))
  for t in np.linspace(0,1,N+1):
   y=int(round(a[0]+t*(b[0]-a[0])));x=int(round(a[1]+t*(b[1]-a[1])))
   if not mask[y,x]:return False
  return True
 simple=[path[0]];i=0
 while i<len(path)-1:
  k=i+1
  while k+1<len(path) and direct(path[i],path[k+1]):k+=1
  simple.append(path[k]);i=k
 length=sum(math.dist(world(i),world(j))for i,j in zip(simple,simple[1:]))
 return {'inputEndpoints':[a,b],'actualEndpoints':[world(start),world(end)],'clearanceM':clear,'minSampledClearanceM':min(float(dist[q])for q in path),'lengthM':length,'worldPoints':[world(q)for q in simple],'pathCells':len(path),'status':'planning candidate only; must model road surfaces, lot boundaries and real colliders; not runtime proof'}
links=[('rear-garden to eastern residential frontage',[1,48.7],[10.55,28.85],.95,[-8,26,33,61]),('western residential loop close',[-23.8,55.5],[-42,16],1.45,[-48,14,-16,62]),('market shoulder to southern lane',[10.55,25.7],[10.55,28.85],.65,[7,24,13,31]),('frontage connector',[.75,25.70],[.75,28.85],1.2,[-3,24,4,31])]
out={}
for name,a,b,c,crop in links:
 q=route(a,b,c,crop,avoid_existing=name=='western residential loop close')
 out[name]=q;print(name, None if q is None else (q['lengthM'],q['minSampledClearanceM'],len(q['worldPoints'])))
# Detailed source-driven plan only, plot south map; no geometry modifications.
l=cell([-55,14]);h=cell([30,64]);sl=np.s_[l[0]:h[0],l[1]:h[1]]
A=np.zeros((*ground[sl].shape,3),dtype=np.uint8);A[:]=[35,37,39];A[ground[sl]]=[155,145,114];A[road[sl]&ground[sl]]=[67,135,141];A[old[sl]&ground[sl]]=[132,163,112];A[obs[sl]&ground[sl]]=[119,56,48]
im=Image.fromarray(A).resize((2*A.shape[1],2*A.shape[0]),Image.Resampling.NEAREST);d=ImageDraw.Draw(im)
for i,(name,q) in enumerate(out.items()):
 if q is None:continue
 pts=[((cell(v)[1]-l[1])*2,(cell(v)[0]-l[0])*2)for v in q['worldPoints']];d.line(pts,fill=['#ffe159','#ffad33','#ffcf65','#ffd7b1'][i],width=5);d.text(pts[0],str(i+1),fill='white')
im.save('south-r18/loop-design.png');Path('south-r18/loop-design.json').write_text(json.dumps({'sources':['R18 exact native/placed/edge raster with source exclusion mask','MLIT community street guidance; GoTokyo Yanaka & Nezu; Recast clearance methodology'],'routes':out,'caveats':['No new collision admitted. Public route surfaces, slope and ground height, private site perimeter, walls, plants, lighting and actual ordinary gameplay require real geometry and QA. Do not hide world boundaries with an arbitrary larger hard-coded rectangle.']},indent=2))
