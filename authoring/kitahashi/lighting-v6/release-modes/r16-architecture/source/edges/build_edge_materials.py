from pathlib import Path
from PIL import Image
import numpy as np,json,hashlib
src=Path('../r16-base/imports/facade-surfaces');out=Path('edge-materials');out.mkdir(exist_ok=True)
names=['plaster','white','agedWood','cedar','yakisugi','roof','paintedMetal','flatMetal']
source=json.loads((src/'materials.json').read_text())
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(n,k):return Image.open(src/(n+'-'+k+'.webp')).convert('RGB')
def rgbpair(n):
 c=read(n,'base').resize((512,512),Image.Resampling.LANCZOS);normal=read(n,'normal');orm=read(n,'orm');p=np.asarray(normal).copy();p[:,:,2]=np.asarray(orm)[:,:,1];return c,Image.fromarray(p)
def crop(im,r):
 x0,y0,x1,y1=r;w,h=im.size;return im.crop((round(x0*w),round(y0*h),round(x1*w),round(y1*h)))
# Four distinct cropped surfaces INSIDE photographed roof tiles, no repeated
# macro tile seams from the scan. 3D tiles own the entire macro shape.
roofRects=[(.218,.139,.274,.192),(.521,.351,.579,.405),(.705,.552,.760,.607),(.837,.805,.891,.854)]
records=[]
for i,n in enumerate(names):
 c,p=rgbpair(n);rects=None
 if n=='roof':
  rects=roofRects;a=np.zeros((512,512,3),dtype='uint8');b=np.zeros_like(a)
  for k,r in enumerate(rects):
   x=(k%2)*256;y=(k//2)*256;cr=np.asarray(crop(read(n,'base'),r).resize((256,256),Image.Resampling.LANCZOS)).astype(float)
   # Reduce coloured moss staining slightly for gray glazed kawara, without
   # discarding photographed grit/variation. Individual tile tint varies.
   lum=cr.mean(axis=2,keepdims=True);cr=.45*cr+.55*lum;cr=cr*np.array([.83,.89,.97])
   nr=np.asarray(crop(read(n,'normal'),r).resize((256,256),Image.Resampling.LANCZOS)).copy();orm=np.asarray(crop(read(n,'orm'),r).resize((256,256),Image.Resampling.LANCZOS));nr[:,:,:2]=np.clip(128+(nr[:,:,:2].astype(float)-128)*.65,0,255).astype('uint8');nr[:,:,2]=np.clip(orm[:,:,1].astype(float)*.74+.08*255,0,255).astype('uint8')
   a[y:y+256,x:x+256]=np.uint8(np.clip(cr,0,255));b[y:y+256,x:x+256]=nr
  c,p=Image.fromarray(a),Image.fromarray(b)
 if n=='paintedMetal':
  # Source corrugation macro is built as standing seam geometry instead.
  rect=(.410,.13,.438,.79); rects=[rect]
  cr=crop(read(n,'base'),rect).resize((96,512),Image.Resampling.LANCZOS);nr=crop(read(n,'normal'),rect).resize((96,512),Image.Resampling.LANCZOS);orm=crop(read(n,'orm'),rect).resize((96,512),Image.Resampling.LANCZOS)
  # mirrored photographic полосы create a repeatable flat sheet microtexture.
  c=Image.new('RGB',(512,512));p=Image.new('RGB',(512,512))
  for k in range(6):
   c.paste(cr if k%2==0 else cr.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(k*96,0))
   a=np.asarray(nr if k%2==0 else nr.transpose(Image.Transpose.FLIP_LEFT_RIGHT)).copy();a[:,:,:2]=np.clip(128+(a[:,:,:2].astype(float)-128)*.25,0,255).astype('uint8');a[:,:,2]=np.asarray(orm)[:,:,1];p.paste(Image.fromarray(a),(k*96,0))
 cpath=out/(n+'-base.webp');ppath=out/(n+'-packed.webp');c.save(cpath,'WEBP',quality=93,method=6);p.save(ppath,'WEBP',lossless=True,method=6)
 records.append({'id':24+i,'name':n,'source':source['sources'][n],'sourceR15BaseSHA256':H(src/(n+'-base.webp')),'sourceR15NormalSHA256':H(src/(n+'-normal.webp')),'sourceR15ORMSHA256':H(src/(n+'-orm.webp')),'cropNormalized':rects,'base':cpath.name,'baseSHA256':H(cpath),'packed':ppath.name,'packedSHA256':H(ppath),'packedChannels':'OpenGL tangent-space R,G; linear roughness B; no fake baked illumination','resolution':512})
(out/'materials.json').write_text(json.dumps({'schema':1,'license':'CC0-1.0','source':'R15 canonical shared photographs (Poly Haven)','licenseURL':'https://polyhaven.com/license','materials':records},indent=2))
print('photos',len(records),'bytes',sum(x.stat().st_size for x in out.iterdir()))
