from pathlib import Path
import sys,numpy as np,io,json,struct,subprocess,tempfile
from PIL import Image,ImageDraw
from adapt import load,extract,P,K
old=K/'assets/nature'
def render(p,ang,tmp,exe):
 s=load(p);j=s['j'];M=[];T=[];lookup={}
 for a,f,m,S,n in extract(s):
  key=m['name'];i=lookup.get(key)
  if i is None:
   i=len(M);lookup[key]=i;pp=m.get('pbrMetallicRoughness',{});fac=pp.get('baseColorFactor',[1,1,1,1]);tx=pp.get('baseColorTexture');im=Image.new('RGBA',(1,1),(255,255,255,255))if tx is None else Image.open(io.BytesIO(s['get'](j['images'][j['textures'][tx['index']]['source']]))).convert('RGBA');im.thumbnail((768,768));M.append(struct.pack('<iifffff',*im.size,float(m.get('alphaCutoff',.5))if m.get('alphaMode')=='MASK'else 0.,float(fac[3]),*fac[:3])+im.tobytes())
  V=a['POSITION'];uv=a.get('TEXCOORD_0',np.zeros((len(V),2)));b=np.concatenate([V,a['NORMAL'],uv],axis=1).astype('<f4')[f].reshape(-1,24);q=np.zeros((len(b),25),'<f4');q[:,:24]=b;q[:,24]=np.int32(i).view('f4');T.append(q)
 Z=np.concatenate(T);f=tmp/'in.bin';f.write_bytes(struct.pack('<ii',len(Z),len(M))+b''.join(M)+Z.tobytes());p=tmp/'preview.ppm';subprocess.run([str(exe),str(f),str(p),str(ang)],check=True);return Image.open(p).copy()
sets=[('Trained Japanese pine',old/'kuro-matsu.glb','kuro-matsu-authentic'),('Young deciduous',old/'momiji-court.glb','open-green-beech'),('Shaded fern',old/'bracken.glb','fern-raised'),('Unmanaged understory',old/'shrub.glb','understory-upright'),('True terracotta candidate',old/'potted-broadleaf.glb','terracotta-pothos')]
with tempfile.TemporaryDirectory()as q:
 T=Path(q);ex=T/'preview';subprocess.run(['g++','-O3',str(P/'authoring/preview.cpp'),'-o',str(ex)],check=True);out=Image.new('RGB',(840,720),(232,233,222));d=ImageDraw.Draw(out)
 for i,(name,a,b)in enumerate(sets):
  nx=(i%3)*280;ny=(i//3)*360;d.text((nx+4,ny+0),name,fill=(30,45,31))
  for j,m in enumerate([a,P/'source'/(b+'-raw.glb')]):
   r=render(m,26,T,ex);r.thumbnail((134,154));out.paste(r,(nx+j*139,ny+19));r=render(m,105,T,ex);r.thumbnail((134,154));out.paste(r,(nx+j*139,ny+170));d.text((nx+j*139+3,ny+318),'V5'if j==0 else'V6 source',fill=(50,55,40))
 out.save(P/'QA/source-comparison.jpg',quality=89)
