"""Retain measured Japanese merchant architecture. Open an actual wooden doorway/ceiling in the source mesh, attach a cropped physically-sized 3D scanned tatami room. No painted interior plane."""
from adapt import *
R2=HOME/'ready2';R2.mkdir(exist_ok=True)
# Polygon clipping interpolates UVs, index attributes and normals. A room subtracted from an open, nonmanifold facade cannot use a naive Blender closed-solid Boolean.
def split(poly,axis,sgn,bound):
 ins=[];ext=[]
 for i,v in enumerate(poly):
  nextv=poly[(i+1)%len(poly)];a=(v[axis]-bound)*sgn;b=(nextv[axis]-bound)*sgn
  if a>=-1.e-7:ins.append(v)
  if a<=1.e-7:ext.append(v)
  if (a>1.e-7 and b<-1.e-7) or (a<-1.e-7 and b>1.e-7):
   z=v+(nextv-v)*(a/(a-b));ins.append(z);ext.append(z)
 return ins,ext
def clip(m,box,remain=True):
 lo,hi=np.array(box[0]),np.array(box[1]);P=m['P'];I=m['I'];p=P[I];imin=p.min(1);imax=p.max(1);whollyin=(imin>=lo-1e-6).all(1)&(imax<=hi+1e-6).all(1);outside=(imax<lo-1e-6).any(1)|(imin>hi+1e-6).any(1);affected=~(whollyin|outside);keep=outside if remain else whollyin
 if remain and outside.all():return m
 vv=np.concatenate([P,m['N'],m['uv']],axis=1);nested=[I[keep]];V=vv.tolist();extra=[]
 for idx in I[affected]:
  p0=list(vv[idx]);polys=[]
  for dim in range(3):
   for sign,bound in [(1,lo[dim]),(-1,hi[dim])]:
    if not p0:break
    p0,rej=split(p0,dim,sign,bound)
    if remain and len(rej)>=3:polys.append(rej)
  if not remain and len(p0)>=3:polys.append(p0)
  for poly in polys:
   oi=len(V);V.extend(poly);extra.extend([oi,oi+i,oi+i+1]for i in range(1,len(poly)-1))
 if extra:nested.append(np.array(extra,'i4'))
 idxs=np.concatenate(nested);ids,n=np.unique(idxs,return_inverse=True);a=np.array(V,'f4')[ids];N=a[:,3:6].copy();N/=np.maximum(1e-7,np.linalg.norm(N,axis=1)[:,None])
 return {**m,'P':a[:,:3].copy(),'N':N,'uv':a[:,6:8].copy(),'I':n.reshape(-1,3).astype('i4'),'col':None}
def sew_orig(w,g,k,store,texcache):
 for i,mat0 in enumerate(g.j['materials']):
  mat=copy.deepcopy(mat0);p=mat.setdefault('pbrMetallicRoughness',{});mat.pop('extensions',None)
  for m,key in [(p,'baseColorTexture'),(p,'metallicRoughnessTexture'),(mat,'normalTexture'),(mat,'emissiveTexture'),(mat,'occlusionTexture')]:
   if key not in m:continue
   t=m[key];ti=g.j['textures'][t['index']]['source'];im=g.image(ti);nm=mat.get('name','').lower();kd=key=='baseColorTexture'
   if kd and k=='chuo' and ('timber' in nm or 'lath' in nm):
    # The uncolored original shell had a single placeholder white material. A neutral scan avoids the first converted wood being saturated yellow.
    im=ImageEnhance.Color(im.convert('RGB')).enhance(.34 if 'timber' in nm else .18)
    p['baseColorFactor']=[.68,.67,.64,1] if 'timber' in nm else [.51,.48,.43,1]
   if k=='chuo' and 'stone'in nm:p['baseColorFactor']=[.71,.74,.72,1]
   # Geometry remains fully visible and has physical matt reflectance. Uploaded scan has soft captured daylight, not a substitute for runtime lighting.
   if k=='alcove' and kd:
    im=ImageEnhance.Color(im.convert('RGB')).enhance(.94);p['roughnessFactor']=.88;p['metallicFactor']=0
   t['index']=w.tex(im,k+':'+str(ti)+(':deamber' if kd and k=='chuo' else ''),key=='baseColorTexture' and mat.get('alphaMode') in ['BLEND','MASK'],maxs=1536)
  store[k,i]=len(w.j['materials']);w.j['materials'].append(mat)
def build():
 w=Writer();g=GLB(OUT/'chuo.glb');r=GLB(OUT/'alcove.glb');ids={};sew_orig(w,g,'chuo',ids,{});sew_orig(w,r,'alcove',ids,{})
 groups=collections.defaultdict(list);removed=0
 for m in g.meshes():
  n=len(m['I']);q=clip(m,[[-.63,-.04,-1.59],[.63,2.17,.3]],True)
  # underlying room lies a few cm higher than the former solid intermediate slab; prevent original boxed ceiling from hiding its real timbers.
  q=clip(q,[[-2.18,2.14,-4.43],[2.11,2.42,-.48]],True)
  if len(q['I']):groups[ids['chuo',m['m']]].append(q);removed+=n-len(q['I'])
 for m in r.meshes():
  # retain the room including the full near-side threshold/door jamb; discard the museum camera-place apron leading to the original scan.
  q=clip(m,[[-2.21,-.05,-5.47],[2.22,2.52,-1.66]],False);q=clip(q,[[-.54,-.05,-2.13],[.54,1.96,-1.61]],True)
  if len(q['I']):q['P']+=np.array([0.,-.037,1.08],'f4');groups[ids['alcove',m['m']]].append(q)
 for idx,group in groups.items():w.prim(idx,group)
 dest=R2/'chuo-open.glb';wk=QA/'chuo-room-uncompressed.glb';w.save(wk); subprocess.run([str(opt),'-i',str(wk),'-o',str(dest),'-noq','-mm','-si','0.79','-se','0.004','-sp'],check=True);wk.unlink();res=GLB(dest);ms=res.meshes();proofs=[json.loads((QA/(k+'-ready.json')).read_text()) for k in ['chuo','alcove']]
 # keep a single model origin & dimensions: z=0 is eave edge, floor y=0. Local open doorway takes x = -.63 .. +.63 at z≈-.91.
 d={'name':'Restored merchant house + walk-in matted tatami receiving room','sources':proofs,'contributing_authors':[q['author']for q in proofs],'remix_license':'CC BY 4.0','adapted_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'adapted_bytes':dest.stat().st_size,'triangles':sum(len(m['I'])for m in ms),'draws':len(ms),'bounds':[v.tolist()for v in bounds(ms)],'change':'Actual 1.26m wide opening through ground-floor front mesh and a cropped Japanese tatami room scan, not an overlay or background; metric, recalibrated wood colour, preserved authored geometry and UVs.'}
 (R2/'chuo-open.provenance.json').write_text(json.dumps(d,indent=2,ensure_ascii=False));print(d['triangles'],d['draws'],d['adapted_bytes'],d['bounds'])
if __name__=='__main__':build()
