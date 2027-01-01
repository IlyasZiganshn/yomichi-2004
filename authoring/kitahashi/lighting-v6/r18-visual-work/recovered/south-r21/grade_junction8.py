"""Candidate physical street surfaces on exact source ground, not a runtime nav grant."""
import numpy as np,json,math,gzip,struct,hashlib,collections
from pathlib import Path
from scipy.ndimage import distance_transform_edt
P=np.load('south-r20/ground-source.npz');tri=P['tri'].astype(float);owners=P['owner'];originTri=tri[:,0];u=tri[:,1]-originTri;v=tri[:,2]-originTri
den=u[:,0]*v[:,2]-u[:,2]*v[:,0];mn=tri.min(1);mx=tri.max(1);idx=collections.defaultdict(list)
for i in range(len(tri)):
  if abs(den[i])<1e-10:continue
  for x in range(max(-56,math.floor(mn[i,0])),min(34,math.floor(mx[i,0]))+1):
   for z in range(max(13,math.floor(mn[i,2])),min(65,math.floor(mx[i,2]))+1):idx[x,z].append(i)
idx={q:np.array(i)for q,i in idx.items()}
def height(x,z):
  ids=idx.get((math.floor(x),math.floor(z)),np.empty(0,int));d=np.array([x,z])-originTri[ids][:,[0,2]]
  su=(d[:,0]*v[ids,2]-d[:,1]*v[ids,0])/den[ids];sv=(u[ids,0]*d[:,1]-u[ids,2]*d[:,0])/den[ids];m=(su>=-1e-7)&(sv>=-1e-7)&(su+sv<=1+1e-7);ids=ids[m];val=originTri[ids,1]+su[m]*u[ids,1]+sv[m]*v[ids,1]
  if not len(ids):return None,None
  i=int(np.argmax(val));return float(val[i]),owners[ids[i]]
R=np.load('south-r18/full-raster.npz');pitch=float(R['pitch']);origin=R['lo'];occ=R['native']|R['edge']|R['imp']|R['solid']|~R['ground'];dist=distance_transform_edt(~occ)*pitch
def clearance(p):
 x,z=p;ix,iz=np.floor((p-origin)/pitch).astype(int);return float(dist[iz,ix])
def densify(points,dt=.125):
 out=[points[0]]
 for a,b in zip(points,points[1:]):
  n=max(1,math.ceil(np.linalg.norm(b-a)/dt));out.extend(a+(b-a)*t/n for t in range(1,n+1))
 return np.array(out)
def smooth(p,r=.2):
 q=[p[0]]
 for a,b,c in zip(p,p[1:],p[2:]):
  ab=np.linalg.norm(b-a);bc=np.linalg.norm(c-b);d=min(r,ab*.25,bc*.25);x=b-(b-a)*d/ab;y=b+(c-b)*d/bc
  for t in np.linspace(0,1,5):q.append((1-t)**2*x+2*(1-t)*t*b+t*t*y)
 q.append(p[-1]);return np.array(q)
routes=json.load(open('south-r18/loop-design.json'))['routes']
# 2.5m total for west shared residential street, 1.70m garden pedestrian alley,
# 1.10m market shoulder; source-grid 1.5m/1.17m/1.5m minimum center clearance.
settings={'western residential loop close':(1.22,.14),'rear-garden to eastern residential frontage':(.80,.11),'market shoulder to southern lane':(.52,.08)}
srcraw=gzip.decompress(Path('r19-visual/imports/infra/district-road.glb.gz').read_bytes());src=json.loads(srcraw[20:20+struct.unpack_from('<I',srcraw,12)[0]])
# copy only actual R19 measured asphalt and brushed concrete source material and textures
mats=[];textures=[];images=[]
for mi in [0,1]:
 m=json.loads(json.dumps(src['materials'][mi]));refs=[m['pbrMetallicRoughness']['baseColorTexture'],m['pbrMetallicRoughness']['metallicRoughnessTexture'],m['normalTexture']]
 if 'occlusionTexture'in m:refs.append(m['occlusionTexture'])
 remap={}
 for r in refs:
  old=int(r['index'])
  if old not in remap:
   t=json.loads(json.dumps(src['textures'][old]));im=src['images'][t['source']];h=hashlib.sha256((Path('r19-visual/imports/facade-model-maps')/Path(im['uri']).name).read_bytes()).hexdigest();assert h==Path(im['uri']).stem
   t['source']=len(images);t['sampler']=0;images.append(im);remap[old]=len(textures);textures.append(t)
  r['index']=remap[old]
 mats.append(m)
g={'asset':{'version':'2.0','generator':'Yomichi physical ground-following residential streets R20 planning'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'buffers':[{}],'bufferViews':[],'accessors':[],'images':images,'textures':textures,'samplers':[{'wrapS':10497,'wrapT':10497,'minFilter':9987,'magFilter':9729}],'materials':mats}
batches=collections.defaultdict(list);reports={};allp=[]
def sample(p,offset=.006):
 y,o=height(*p);return None if y is None else np.array([p[0],y+offset,p[1]])
def triangle(m,p,wanted=None):
 p=np.array(p);n=np.cross(p[1]-p[0],p[2]-p[0])
 if (np.dot(n,wanted)<0 if wanted is not None else n[1]<0):p=p[[0,2,1]];n=-n
 assert np.linalg.norm(n)>1e-9
 n=n/np.linalg.norm(n);assert wanted is not None or n[1]>.70
 # source real-world asphalt 4m; concrete 2.5m, consistent world-metric UV
 if wanted is None:
  uv=p[:,[0,2]]/(4 if m==0 else 2.5);T=np.array([1.,0.,0.]);T-=n*np.dot(n,T);T/=np.linalg.norm(T);sg=-1.
 else:
  T=np.cross([0.,1.,0.],n);T=T/np.linalg.norm(T);uv=np.stack((p@T,p[:,1]),1)/2.5;sg=1. if np.dot(np.cross(n,T),[0,1,0])>0 else -1.
 tan=np.tile([*T,sg],(3,1)) # UV V points +z, cross(N,T) points -z
 batches[m].append((p,np.tile(n,(3,1)),uv,tan));allp.extend(p)
for name,(half,strip) in settings.items():
 p=np.array(routes[name]['worldPoints'])
 if name=='western residential loop close':
  p=p[:-1];bypass=np.array(json.load(open('south-r20/byway-realign3.json'))['route']['worldPoints'])[::-1];assert np.linalg.norm(p[-1]-bypass[0])<.001;p=np.vstack([p,bypass[1:],[-27.4,18.2],[-26.,18.2]]) # flat actual asphalt cross section ±0.6m measured constant -0.0015m
 if name=='market shoulder to southern lane':p=np.array([[10.625,24.9],[10.625,25.775],[10.625,28.08]])
 seg=np.diff(p,axis=0);seg/=np.linalg.norm(seg,axis=1,keepdims=True)
 normals=np.stack([-seg[:,1],seg[:,0]],1);miters=[normals[0]]
 for a,b in zip(normals,normals[1:]):
  m=a+b;m/=np.linalg.norm(m);k=1/max(.60,float(m@a));miters.append(m*k)
 miters.append(normals[-1]);c=[p[0]];norm=[miters[0]]
 for j,(a,b) in enumerate(zip(p,p[1:])):
  N=max(1,math.ceil(np.linalg.norm(b-a)/.15))
  for k in range(1,N+1):
   t=k/N;c.append(a+(b-a)*t);norm.append(miters[j]*(1-t)+miters[j+1]*t)
 c=np.array(c);norm=np.array(norm);offsets=np.linspace(-half,half,max(5,math.ceil(2*half/.12)+1));scale=np.ones(len(c));
 if name=="western residential loop close":
  # Shared narrow pedestrian alley in existing west frontage. Smoothly reduce width before joining old asphalt.
  f=np.clip((c[:,0]+41.0)/4.5,0,1)*np.clip((26.0-c[:,1])/2.0,0,1);scale=1-.48*f*f*(3-2*f)
 O=offsets[None,:]*scale[:,None];base=[];minclear=10;owner_count=collections.Counter();missing=[]
 for i,(center,n) in enumerate(zip(c,norm)):
  row=[]
  for d in O[i]:
   q=center+n*d;minclear=min(minclear,clearance(q));y,o=height(*q)
   if y is None:missing.append([i,float(d),q.tolist()]);row.append(None)
   else:owner_count[o]+=1;row.append([q[0],y,q[1]])
  base.append(row)
 if missing or minclear<.15:
  reports[name]={'status':'REJECTED missing ground or obstacle clearance','missing':missing[:20],'nMissing':len(missing),'minBoundaryClearance':minclear};continue
 base=np.array(base);dS=np.linalg.norm(np.diff(c,axis=0),axis=1)
 # Actual 1.5% camber and shallow engineered road bed. Centreline is
 # the upper Lipschitz envelope of physical cross-section constraints.
 req=np.max(base[:,:,1]+.008+np.abs(O)*.015,axis=1)
 h=req.copy()
 for i in range(1,len(h)):h[i]=max(h[i],h[i-1]-.08*dS[i-1])
 for i in range(len(h)-2,-1,-1):h[i]=max(h[i],h[i+1]-.08*dS[i])
 top=base.copy();top[:,:,1]=h[:,None]-np.abs(O)*.015
 for iteration in range(2):
  lift=np.zeros(len(h))
  for i in range(len(top)-1):
   for j in range(len(offsets)-1):
    for q in [top[[i,i+1,i+1],[j,j,j+1]],top[[i,i+1,i],[j,j+1,j+1]]]:
     for x,y in [(.2,.2),(.6,.2),(.2,.6),(.33,.33),(.05,.475),(.475,.05),(.475,.475)]:
      r=q[0]+x*(q[1]-q[0])+y*(q[2]-q[0]);gy,_=height(r[0],r[2])
      if gy is not None and gy+.004>r[1]:lift[i:i+2]=np.maximum(lift[i:i+2],gy+.004-r[1])
  if not lift.max():break
  h+=lift
  for i in range(1,len(h)):h[i]=max(h[i],h[i-1]-.08*dS[i-1])
  for i in range(len(h)-2,-1,-1):h[i]=max(h[i],h[i+1]-.08*dS[i])
  top[:,:,1]=h[:,None]-np.abs(O)*.015
 # Source-matched approach / departure ramps: grade bed tapers into
 # existing substrate over 1.35m, rather than terminating at a raised lip.
 L=np.concatenate([[0.],np.cumsum(dS)]);q=np.clip(np.minimum(L,L[-1]-L)/1.35,0,1);taper=q*q*(3-2*q)
 top[:,:,1]=(base[:,:,1]+.006)*(1-taper[:,None])+top[:,:,1]*taper[:,None]
 # Correct sampled source-triangle discontinuity in the transition
 # with limited local elevation adjustment while retaining ≤17mm terminal lip.
 for iteration in range(4):
  lift=np.zeros(len(top))
  for i in range(len(top)-1):
   for j in range(len(offsets)-1):
    for q in [top[[i,i+1,i+1],[j,j,j+1]],top[[i,i+1,i],[j,j+1,j+1]]]:
     for x,y in [(.2,.2),(.6,.2),(.2,.6),(.33,.33),(.05,.475),(.475,.05),(.475,.475)]:
      r=q[0]+x*(q[1]-q[0])+y*(q[2]-q[0]);gy,_=height(r[0],r[2])
      if gy is not None and gy+.003>r[1]:lift[i:i+2]=np.maximum(lift[i:i+2],gy+.003-r[1])
  if lift.max()<1e-6:break
  top[:,:,1]+=lift[:,None];top[0,:,1]=np.minimum(top[0,:,1],base[0,:,1]+.017);top[-1,:,1]=np.minimum(top[-1,:,1],base[-1,:,1]+.017)
 # Final per-column grade envelope with 12% max short ramp grade.
 # Actual world-distance, not centreline proxy. This can raise end lip;
 # reject if an actual physical terminal ramp cannot fit.
 along=np.linalg.norm(np.diff(top[:,:,[0,2]],axis=0),axis=2)
 for i in range(1,len(top)):top[i,:,1]=np.maximum(top[i,:,1],top[i-1,:,1]-.12*along[i-1])
 for i in range(len(top)-2,-1,-1):top[i,:,1]=np.maximum(top[i,:,1],top[i+1,:,1]-.12*along[i])
 # Local exact native edge asphalt join, source triangle 3396721.
 # Smoothly increase only the contact patch by 7mm, recheck actual grade.
 r=np.linalg.norm(top[:,:,[0,2]]-np.array([9.40,28.24]),axis=2)/.35
 q=np.clip(1-r,0,1)
 top[:,:,1]+=.007*q*q*(3-2*q)
 # Final envelope retains the physical grade constraint.
 for i in range(1,len(top)):top[i,:,1]=np.maximum(top[i,:,1],top[i-1,:,1]-.12*along[i-1])
 for i in range(len(top)-2,-1,-1):top[i,:,1]=np.maximum(top[i,:,1],top[i+1,:,1]-.12*along[i])
 # To prevent source-underlay penetration and top surface gaps, constrain
 # each segment using independent 7 physical sample points per face. Exact
 # source curb boundaries may require a real road-cut or regrade instead.
 tris=[];checks=[];bad=0;maxpen=0;maxfill=0;minnorm=1
 for i in range(len(top)-1):
  for j in range(len(offsets)-1):
   m=1 if abs((offsets[j]+offsets[j+1])/2)>half-strip else 0
   for q in [top[[i,i+1,i+1],[j,j,j+1]],top[[i,i+1,i],[j,j+1,j+1]]]:
    n=np.cross(q[1]-q[0],q[2]-q[0]);minnorm=min(minnorm,abs(n[1])/max(1e-10,np.linalg.norm(n)))
    for x,y in [(.2,.2),(.6,.2),(.2,.6),(.33,.33),(.05,.475),(.475,.05),(.475,.475)]:
     r=q[0]+x*(q[1]-q[0])+y*(q[2]-q[0]);gy,o=height(r[0],r[2])
     if gy is None:bad+=1;continue
     e=r[1]-gy;maxpen=max(maxpen,-e);maxfill=max(maxfill,e)
     if e<.001 or e>.20:bad+=1;checks.append([abs(e),[float(r[0]),float(r[2])],float(e),str(o)])
    tris.append((m,q,None))
 # End cross sections must meet existing road grade, with at most 18mm
 # edge above substrate (low realistic lip). No arbitrary floating slab.
 end0=float(np.max(top[0,:,1]-base[0,:,1]));end1=float(np.max(top[-1,:,1]-base[-1,:,1]))
 if bad or minnorm<.85 or maxfill>.20 or max(end0,end1)>.018:
  reports[name]={'status':'REJECTED road grade/endpoint or source join requires manual cut and ramp','sampleFailures':bad,'maxPenetrationM':maxpen,'maxFillM':maxfill,'startLipM':end0,'endLipM':end1,'minUpNormal':minnorm,'minBoundaryClearance':minclear,'worst':sorted(checks,reverse=True)[:10]};continue
 # Physically visible concrete edge returns enclose compacted road bed.
 # Lower edge enters actual source grade by 2mm, not a floating decal.
 for j,sg in [(0,-1),(-1,1)]:
  for i in range(len(top)-1):
   a,b=top[i,j],top[i+1,j];l=base[i,j].copy();k=base[i+1,j].copy();l[1]-=.002;k[1]-=.002
   wanted=np.array([norm[i,0]+norm[i+1,0],0,norm[i,1]+norm[i+1,1]])*sg
   for q in [[a,l,k],[a,k,b]]:
    if np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0]))>1e-10:tris.append((1,np.array(q),wanted))
 for m,q,n in tris:triangle(m,q,n)
 reports[name]={'status':'PASS offline engineered bed and source grade only','triangles':len(tris),'lengthM':float(sum(dS)),'maxFillM':maxfill,'maxPenetrationM':maxpen,'startLipM':end0,'endLipM':end1,'minBoundaryClearance':minclear,'maxInteriorCentrelineGrade':float(max(abs(np.diff(h))/dS)),'maxActualLongitudinalSlope':float(np.max(np.abs(np.diff(top[:,:,1],axis=0))/np.maximum(1e-9,np.linalg.norm(np.diff(top[:,:,[0,2]],axis=0),axis=2)))),'surfaceGrid':top.round(5).tolist(),'sourceOwners':dict(owner_count),'centerline':c[::8].tolist()}
print(json.dumps({k:{x:v for x,v in q.items()if x not in ['sourceOwners','centerline']}for k,q in reports.items()},indent=2))
out=Path('south-r20');(out/'junction8-grade-receipt.json').write_text(json.dumps(reports,indent=2))
# No automatic deployment; save a mesh only for accepted physical ribbons.
if not batches:raise SystemExit(0)
B=bytearray()
def ac(a,typ,target):
 a=np.ascontiguousarray(a);B.extend(b'\0'*((-len(B))%4));o=len(B);z=a.tobytes();B.extend(z);vi=len(g['bufferViews']);g['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(z),'target':target});j=len(g['accessors']);r={'bufferView':vi,'componentType':5126 if a.dtype.kind=='f'else 5125,'count':len(a),'type':typ}
 if typ=='VEC3':r.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 g['accessors'].append(r);return j
for m,r in batches.items():
 p,n,uv,t=[np.concatenate([x[i]for x in r]).astype('<f4')for i in range(4)];g['meshes'][0]['primitives'].append({'attributes':{'POSITION':ac(p,'VEC3',34962),'NORMAL':ac(n,'VEC3',34962),'TEXCOORD_0':ac(uv,'VEC2',34962),'TANGENT':ac(t,'VEC4',34962)},'indices':ac(np.arange(len(p),dtype='<u4'),'SCALAR',34963),'material':m})
g['buffers'][0]['byteLength']=len(B);j=json.dumps(g,separators=(',',':')).encode();j+=b' '*((-len(j))%4);z=struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(B),0x004e4942)+B;(out/'junction8-street-links.glb').write_bytes(z);(out/'junction8-street-links.glb.gz').write_bytes(gzip.compress(z,6,mtime=0))
