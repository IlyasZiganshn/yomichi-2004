from plateau_extract import *
from scipy import ndimage as ndi
from PIL import ImageDraw,ImageOps
# Preview renderer is optional for source reconstruction.
import gc,collections
SUR=PD/'picks';wp=lambda x:str(x)
def atlased(im,mes):
 # Cluster UV charts on a conservative quarter-resolution occupancy mask, then pack their full-size pixels. Prevent other buildings' atlas sections or unneeded identifiers being shipped.
 w,h=im.size;sk=max(1,int(np.ceil(max(w,h)/1024)));mw,mh=math.ceil(w/sk),math.ceil(h/sk);mask=Image.new('L',(mw,mh));draw=ImageDraw.Draw(mask);uvtri=[]
 for m in mes:
  tri=np.clip(m['uv'][m['I']],0,1)
  for pts in tri:draw.polygon([tuple(p)for p in (pts*[mw-1,mh-1]).round().astype(int)],fill=255)
  uvtri.append(tri)
 T,_=ndi.label(ndi.maximum_filter(np.asarray(mask),size=3)>0);tri=np.concatenate(uvtri);cent=(tri.mean(1)*[mw-1,mh-1]).round().astype(int);labels=T[cent[:,1],cent[:,0]]
 if not labels.all():
  k=(tri[:,0]*[mw-1,mh-1]).round().astype(int);labels=np.where(labels,labels,T[k[:,1],k[:,0]])
  if not labels.all():return im,mes
 boxes=[];N=0;sizePix=np.array([w,h]);_,inv=np.unique(labels,return_inverse=True)
 for ix in range(int(inv.max())+1):
  pts=tri[inv==ix].reshape(-1,2)*sizePix;lo=np.maximum(np.floor(pts.min(0)).astype(int)-3,0);hi=np.minimum(np.ceil(pts.max(0)).astype(int)+4,sizePix);sz=hi-lo
  boxes.append(dict(pos=lo,dx=int(sz[0]),dy=int(sz[1]),ix=ix));N+=sz.prod()
 if len(boxes)==1 and N>.6*w*h:return im,mes
 # Arrange largest charts first, fixed margin and shelves. Copy edge-adjacent border from original.
 width=max(max(b['dx'] for b in boxes),min(8192,math.ceil(math.sqrt(N)*1.18)))
 x=y=row=0
 for b in sorted(boxes,key=lambda v:-v['dy']):
  if x and x+b['dx']>width:x=0;y+=row;row=0
  b['at']=[x,y];x+=b['dx'];row=max(row,b['dy'])
 H=y+row;atlas=Image.new('RGB',(width,H),(94,90,86));sz=np.float32([width,H]);pos=np.zeros((len(boxes),2),'f4')
 for b in boxes:
  lo=b['pos'];im2=im.crop((lo[0],lo[1],lo[0]+b['dx'],lo[1]+b['dy'])).convert('RGB');atlas.paste(im2,tuple(b['at']));pos[b['ix']]=b['at']-lo
 oms=[];off=0
 for m,u in zip(mes,uvtri):
  n=len(m['I']);offset=pos[inv[off:off+n]];off+=n;new=(u*sizePix+offset[:,None,:])/sz
  # Vertex index and chart membership form a seam-safe vertex key.
  keys=np.stack((m['I'].reshape(-1),np.repeat(inv[off-n:off],3)),1);uq,idx,rep=np.unique(keys,axis=0,return_index=True,return_inverse=True);ids=uq[:,0];oms.append({**m,'P':m['P'][ids],'N':m['N'][ids],'uv':new.reshape(-1,2)[idx].astype('f4'),'col':None if m['col'] is None else m['col'][ids],'I':rep.reshape(-1,3).astype('i4')})
 return atlas,oms
def build(r,g,D):
 ms=D[r['tag']];M=rmat(-r['angle']);new=[]; 
 for m in ms:new.append({**m,'P':m['P']@M.T,'N':m['N']@M.T})
 lo,hi=bounds(new);center=(lo+hi)/2;center[1]=lo[1];center[2]=hi[2]
 for m in new:m['P']-=center
 w=Writer();groups=collections.defaultdict(list)
 for q in new:groups[q['m']].append(q)
 for mid,qq in groups.items():
  mat=g.j['materials'][mid];p=mat['pbrMetallicRoughness'];name=mat.get('name','survey surface');factor=p.get('baseColorFactor',[1,1,1,1]);spec={'baseColorFactor':factor,'roughnessFactor':.91,'metallicFactor':0};t=p.get('baseColorTexture')
  if t is not None:
   tex=g.j['textures'][t['index']];ii=tex.get('source',tex.get('extensions',{}).get('EXT_texture_webp',{}).get('source'));img=g.image(ii)
   if name.startswith('gion'):img=img.convert('RGB')
   else:img,qq=atlased(img,qq)
   spec['baseColorTexture']={'index':w.tex(img,str(mid),False,1536 if r['gion'] else 1024)}
  w.j['materials'].append({'name':name,'doubleSided':True,'pbrMetallicRoughness':spec});w.prim(len(w.j['materials'])-1,qq)
 base=SUR/(r['id']+'.glb');w.save(base)
 return base
def run():
 rs=json.loads((HOME/'metadata/survey-selection.json').read_text())
 for nm,items in __import__('itertools').groupby(sorted(rs,key=lambda r:r['file']),lambda r:r['file']):
  g,D,*_=data(PS/nm)
  for r in items:
   if (SUR/(r['id']+'.jpg')).exists():continue
   p=build(r,g,D);print(r['id'],p.stat().st_size,flush=True)
  del g,D;gc.collect()

if __name__=='__main__':run()
