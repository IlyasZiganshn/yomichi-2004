"""Use only the physical 1950s/60s-style service hatch from seirogan's CC BY Showa shop scan. Remove museum walls, room perimeter and plaque."""
from pathlib import Path
import collections
def install(root,writer,place,w=2.50):
 from openhouse import clip,GLB,Image,np,rmat
 g=GLB(root/'source/showa.glb');src=g.image(0).convert('RGB');imsz=np.array(src.size);rot=rmat(-45);candidate=collections.defaultdict(list);ntri=0
 for q in g.meshes():
  q={**q,'P':q['P']@rot.T,'N':q['N']@rot.T}
  # Mask out museum pathways; retain real casework/back wall, local display shelves, counter and period fitting. Align scanned counter fascia parallel to the new wall.
  q=clip(q,[[-1.19,.035,-1.23],[1.24,2.36,1.035]],False)
  if not len(q['I']):continue
  q['P']=q['P']*[1.0,.97,1.]+[.59,.07,2.646];q['N'][:,1]/=.97;q['N']/=np.maximum(1e-9,np.linalg.norm(q['N'],axis=1))[:,None]
  # Original scan has one 1024-colour chart. Repack into four genuinely independent, metric scene patches so that the limited-mobile 384 mip can retain the historic glass/wood labels.
  centers=q['uv'][q['I']].mean(1);cells=np.clip(np.floor(centers*2),0,1).astype(int);keys=cells[:,1]*2+cells[:,0]
  for i in np.unique(keys):
   ii=q['I'][keys==i];ids,inv=np.unique(ii,return_inverse=True);r={**q,'P':q['P'][ids],'N':q['N'][ids],'I':inv.reshape(-1,3),'uv':q['uv'][ids],'col':None};candidate[int(i)].append(r);ntri+=len(ii)
 for i,ms in sorted(candidate.items()):
  vu=np.concatenate([m['uv']for m in ms]);lo=np.maximum(0,np.floor(vu.min(0)*imsz).astype(int)-5);hi=np.minimum(imsz,np.ceil(vu.max(0)*imsz).astype(int)+5);img=src.crop((int(lo[0]),int(lo[1]),int(hi[0]),int(hi[1])))
  m=len(writer.j['materials']);ti=writer.tex(img,'showa-hatch-chart'+str(i),False,1024);writer.j['materials'].append({'name':'Physical Showa service counter '+str(i),'doubleSided':True,'pbrMetallicRoughness':{'baseColorTexture':{'index':ti},'baseColorFactor':[1,1,1,1],'metallicFactor':0,'roughnessFactor':.84}})
  for q in ms:q['uv']=(q['uv']*imsz-lo)/(hi-lo);place(q,m,0,False)
 return ntri
