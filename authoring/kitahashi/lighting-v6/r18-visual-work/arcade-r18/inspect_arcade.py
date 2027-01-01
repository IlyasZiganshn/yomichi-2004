import json,gzip,struct,sys,io,hashlib
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,'../commerce-r16');from detail_inspect import tridata,read
ROOT=Path('../r16-b');p0=json.load(open(ROOT/'imports/placements.json'))
def get(key):
 q=next(q for q in p0['models']if q['id']==key);p=ROOT/'imports'/q['url'].split('?')[0]
 b=gzip.decompress(p.read_bytes());L=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+L]);return j,b[28+L:],p
def img(im,b,p):
 if im.get('uri'):
  z=(p.parent/im['uri']).read_bytes();q=im.get('extras',{}).get('yomichiFallback')
  if q:
   assert hashlib.sha256(z).hexdigest()==q['groupSha256'];z=z[q['offset']:q['offset']+q['bytes']];assert hashlib.sha256(z).hexdigest()==q['sha256']
 else:
  q=im['bufferView'];bv=j['bufferViews'][q];z=b[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
 return Image.open(io.BytesIO(z)).convert('RGB')
for key in ['kitahashi-gate','arcade-entry','arcade-span']:
 j,b,p=get(key);ims=[img(x,b,p)for x in j['images']]
 imout=Image.new('RGB',(4*330,((len(ims)+3)//4)*230),'white');d=ImageDraw.Draw(imout)
 print('\n',key,'instances',len([x for x in p0['instances']if x['model']==key]))
 for ii,im in enumerate(ims):
  a=np.array(im)/255.;nam=j['images'][ii].get('name','');print('IMG',ii,im.size,np.round(a.mean((0,1)),3),np.round(np.quantile(a,.1,axis=(0,1)),3),np.round(np.quantile(a,.9,axis=(0,1)),3),nam[:80])
  x=ii%4*330;y=ii//4*230
  cp=im.copy();cp.thumbnail((320,190));imout.paste(cp,(x,y+22));d.text((x,y),str(ii)+' '+nam[:39],fill='black')
 print('primitives')
 for pi,q in enumerate(j['meshes'][0]['primitives']):
  v,I,t,n,A=tridata(j,b,q);mat=j['materials'][q['material']]
  print(pi,mat['name'],len(t),np.round(v.min(0),3),np.round(v.max(0),3),'area',round(A.sum(),3))
 imout.save(key+'-maps.jpg')
