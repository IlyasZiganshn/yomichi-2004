import sys
sys.path.insert(0,"r16-kyoto")
from build import *
OUT=Path("r16-crossfix/out")
import scipy.optimize
selection=json.loads((HERE/'horizon-selection.json').read_text())
REG={'west':[[24,-188],[75,58],[-66,23],-3,[-105,-26,-7,54]],'north':[[-192,-360],[107,51],[0,-108],-5,[-55,55,-143,-81.9]],'southwest':[[-188,-148],[86,48],[1,71],5,[-43,47,46.2,102]],'southeast':[[-104,-76],[58,49],[65,72],-4,[39,99,47,104]]}
def component(t):
 parents=list(range(len(t)));verts={}
 def f(i):
  while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
  return i
 def union(i,j):
  i,j=f(i),f(j)
  if i!=j:parents[j]=i
 for i,q in enumerate(t):
  for p in q:
   key=tuple(np.rint(p*500).astype(int))
   if key in verts:union(i,verts[key])
   else:verts[key]=i
 out=collections.defaultdict(list)
 for i in range(len(t)):out[f(i)].append(i)
 return list(out.values())
def hull_and_rect(q,center_global):
 xy=q.reshape(-1,3)[:,[0,2]];h=ConvexHull(xy);poly=xy[h.vertices];edges=np.roll(poly,-1,axis=0)-poly;angles=np.arctan2(edges[:,1],edges[:,0])
 best=None
 for theta in angles:
  u=np.array([math.cos(theta),math.sin(theta)]);v=np.array([-math.sin(theta),math.cos(theta)]);A=np.column_stack([u,v]);p=poly@A;lo,hi=p.min(0),p.max(0);dim=hi-lo;ar=dim.prod()
  if best is None or ar<best[0]:best=(ar,theta,lo,hi,A)
 _,theta,lo,hi,A=best
 dim=hi-lo;c=((hi+lo)*.5)@A.T
 # Narrow frontage, elongated roof depth typical but orientation guided by original hull and nearest street.
 if dim[0]>dim[1]*1.5:
  theta+=math.pi/2;dim=dim[::-1]
 A=np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]])
 outward=A[:,1]
 if np.dot(outward,-np.asarray(center_global))<0:theta+=math.pi
 # Rectangle extents clipped within actual original bounding envelope, no silhouette expansion.
 A=np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]])
 def corners(scale):
  return np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*dim*.5*scale@A.T+c
 raw=corners(1)
 sf=1.
 for i in range(2):
  for v in raw[:,i]:
   if v>c[i]+1e-9:sf=min(sf,(xy[:,i].max()-c[i])/(v-c[i]))
   elif v<c[i]-1e-9:sf=min(sf,(xy[:,i].min()-c[i])/(v-c[i]))
 sf=min(sf,.995);dim*=sf
 return c,dim,-math.degrees(theta),poly,sf
def rect(c,dim,yaw):
 theta=-math.radians(yaw);A=np.array([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]])
 return np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*dim*.5@A.T+c
def polyarea(p):
 if len(p)<3:return 0
 return .5*abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))
def overlap(p,q):
 l=list(p)
 def cross(a,b):return a[0]*b[1]-a[1]*b[0]
 for i in range(len(q)):
  a=q[i];v=q[(i+1)%len(q)]-a;out=[]
  if not l:return 0.
  x=l[-1];sx=cross(v,x-a)
  for y in l:
   sy=cross(v,y-a)
   if (sx>=-1e-9)!=(sy>=-1e-9):out.append(x+(y-x)*sx/(sx-sy))
   if sy>=-1e-9:out.append(y)
   x,sx=y,sy
  l=out
 return polyarea(np.array(l))
def source_center(row,reg):
 r=REG[reg];v=np.array(row['c'])-np.array(r[0]);a=math.radians(r[3]);return v@np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
def build_sector(reg):
 name='horizon-'+reg;path=ROOT/'imports/architecture'/('higashi-'+reg+'.glb.gz');old=read(path);raw,d,a=old
 prims=d['meshes'][0]['primitives'];pieces=[];ranges=[]
 for p in prims:
  t=a(p['attributes']['POSITION'])[a(p['indices']).reshape(-1,3)];ranges.append((sum(len(x)for x in pieces),len(t)));pieces.append(t)
 t=np.concatenate(pieces);cs=component(t)
 buildings=[];terrain=[]
 for ii in cs:
  q=t[ii];y0,y1=float(q[:,:,1].min()),float(q[:,:,1].max())
  if y1-y0>3.0 and len(ii)>=12:
   lo=q.min((0,1));hi=q.max((0,1));loc=(lo+hi)*.5;c0=loc[[0,2]]+np.array(REG[reg][2]);c,dim,yaw,poly,sf=hull_and_rect(q,c0)
   buildings.append({'triangles':ii,'sourceBounds':[lo.tolist(),hi.tolist()],'c':c,'dim':dim,'yaw':yaw,'shapeFit':sf,'base':y0,'height':y1-y0})
  else:terrain+=ii
 rows=selection[reg];assert len(rows)==len(buildings),(reg,len(rows),len(buildings))
 # Exact original measured construction IDs matched to transformed source footprint centres by assignment.
 cs0=np.stack([source_center(x,reg)for x in rows]);b0=np.stack([x['c'] for x in buildings]);dist=np.linalg.norm(cs0[:,None,:]-b0[None,:,:],axis=2)
 I,J=scipy.optimize.linear_sum_assignment(dist)
 assert dist[I,J].max()<7.,(reg,dist[I,J].max())
 for i,j in zip(I,J):buildings[j]['row']=rows[i];buildings[j]['sourceCenterResidualM']=float(dist[i,j])
 # Conservative exact roof footprint intersection guard among reconstructed pieces.
 for _ in range(90):
  changed=False
  for i,x in enumerate(buildings):
   for y in buildings[i+1:]:
    o=overlap(rect(x['c'],x['dim'],x['yaw']),rect(y['c'],y['dim'],y['yaw']))
    if o>.02:
     x['dim']*=.98;y['dim']*=.98;changed=True
  if not changed:break
 violations=[]
 for i,x in enumerate(buildings):
  for y in buildings[i+1:]:
   o=overlap(rect(x['c'],x['dim'],x['yaw']),rect(y['c'],y['dim'],y['yaw']))
   if o>.02:violations.append([x['row']['key'],y['row']['key'],float(o)])
 if violations:print('WARNING footprint pairs',reg,violations,flush=True)
 w=Writer();records=[]
 for j,x in enumerate(buildings):
  if reg=='west' and x['row']['key']=='kyoh_data_data75__13':
   # Trim ONLY source rectangle east-facing local x edge. No terrain, other
   # buildings, yaw/height/depth or source block placement changes.
   cut=1.802;u=np.array([math.cos(math.radians(x['yaw'])),-math.sin(math.radians(x['yaw']))]);x['c']=x['c']+u*cut*.5;x['dim'][0]-=cut

  row=x['row'];year=row['year'];W,D=x['dim'];H=x['height'];seed=int(row['key'].split('__')[-1])+j*71
  # Period-based design variants preserve construction year distinctions. Heights >10m remain apartment silhouettes.
  style='apartment' if H>10.5 else 'machiya' if year<1940 else 'family' if year<1980 else 'duplex' if W>8 else 'family'
  variant='lattice' if style=='machiya' else 'doors' if style in ['apartment','duplex']else 'sliding'
  pal=['cream','gray','aged','pale','dark','brown'][seed%6];rtype='gable-depth' if seed%3==0 else 'gable-width'
  brief=(style,rtype,pal,style in ['apartment','duplex'] or year>=1970,variant)
  rec=house(w,row['key'],float(W),float(D),H,x['base'],x['c'].tolist(),x['yaw'],brief,seed,far=True)
  rec.update({'gmlId':row['id'],'constructionYear':year,'sourceBounds':x['sourceBounds'],'sourceCenterResidualM':x['sourceCenterResidualM'],'sourceFit':x['shapeFit'],'sourceTriangles':len(x['triangles'])});records.append(rec)
 keep=[]
 for p,(start,n) in zip(prims,ranges):keep.append((p,np.array([i-start for i in terrain if start<=i<start+n],dtype=int)))
 dest=OUT/('higashi-'+reg+'-r16.glb.gz');r=w.save(dest,old=old,keep=keep);r.update({'modelId':name,'file':dest.name,'houses':records,'retainedTerrainTriangles':len(terrain),'sourceBuildings':len(rows),'roofFootprintOverlapViolations':violations,'placement':next(i for i in P['instances']if i['model']==name),'source':'City of Kyoto/MLIT PLATEAU 2025 CC BY 4.0; exact retained original ground+road triangles; pre-2004 construction records'})
 (OUT/(dest.stem+'.json')).write_text(json.dumps(r,indent=2));print(name,len(records),r['newTriangles'],r['transferBytes'],'ground',len(terrain),flush=True);return r
if __name__=='__main__':
 regs=sys.argv[1:] or list(REG);r=[build_sector(x)for x in regs];(OUT/'horizon-receipt.json').write_text(json.dumps(r,indent=2))
