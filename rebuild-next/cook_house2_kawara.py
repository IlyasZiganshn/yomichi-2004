#!/usr/bin/env python3
"""New ceramic J-profile roof over exact original hipped substrate. No copied
manufacturer CAD or image. Tile working dimensions from 2004 Japanese guide:
https://www.marusugi.co.jp/manu/guideline.pdf (J53A 235×265 mm).
Actual licensed donor surface maps: project grey_roof_tiles, original bytes.
Only crop interiors of photographed ceramic tiles to avoid double seams."""
import argparse,gzip,hashlib,json,math,struct
from pathlib import Path
import numpy as np
H=lambda a:hashlib.sha256(a).hexdigest()
SOURCE='58ce7deef947d3323ba664fdcdc60b2fcb4e0267bad6d0893bbaf72f60b180f4'
# Actual source upper-face plane corners: eave center, half width, hip ridge
EAVE=5.02; RIDGE=6.35; DZ=3.475; DX=1.5288
W=.265; L=.235
PROF=np.array([.035,.023,.007,.009,.021,.035])
US=np.array([0.,.14,.34,.60,.83,1.])
VS=np.array([0.,.12,.65,1.])
LIP=np.array([.013,.009,.004,0.])
# Measured interior patches (pixel coordinates from the exact 1024px donor),
# no tile boundaries; same crop on all registered base/ARM/normal maps.
CROPS=[(94,35,126,132),(285,42,304,130),(414,42,451,135),(645,43,677,134),
       (760,45,810,136),(912,45,944,136),(99,185,130,255),(420,185,453,259),
       (658,184,689,257),(779,185,811,258),(912,184,948,259)]
def clip(poly,fn):
 out=[]
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  fa,fb=fn(a),fn(b)
  if fa>=-1e-10:out.append(a)
  if (fa>=0)!=(fb>=0):out.append(a+(b-a)*fa/(fa-fb))
 return np.asarray(out)
def cook(site,out):
 src=site/'imports/architecture/house2-r16.glb.gz';raw=gzip.decompress(src.read_bytes());assert H(raw)==SOURCE
 n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);buf=bytearray(raw[28+n:]);mesh=d['meshes'][0];ro=mesh['primitives'][9];assert d['materials'][ro['material']]['name']=='R16 gray ceramic roof'
 def rd(i):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];k={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']];return np.frombuffer(buf,dt,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k).copy()
 pos=rd(ro['attributes']['POSITION']);ix=rd(ro['indices']).reshape(-1,3);tri=pos[ix];areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
 assert len(ix)==214 and np.flatnonzero(areas>5).tolist()==list(range(6))
 # Source geometry plane faces remain as actual dark ceramic substrate,
 # only six original broad top faces move to distinct roof underlay material.
 def append(data,target=None):
  while len(buf)%4:buf.append(0)
  k=len(d['bufferViews']);view={'buffer':0,'byteOffset':len(buf),'byteLength':len(data)}
  if target:view['target']=target
  d['bufferViews'].append(view);buf.extend(data);return k
 def acc(a,kind,ct=5126,target=34962):
  a=np.asarray(a,dtype='<f4' if ct==5126 else '<u4');k=len(d['accessors']);v=append(a.tobytes(),target);ncomp={'VEC3':3,'VEC2':2,'SCALAR':1}[kind];a=a.reshape(-1,ncomp)
  q={'bufferView':v,'componentType':ct,'count':len(a),'type':kind}
  if kind=='VEC3':q.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
  d['accessors'].append(q);return k
 ro['indices']=acc(ix[6:].ravel(),'SCALAR',5125,34963)
 under=dict(ro);under['indices']=acc(ix[:6].ravel(),'SCALAR',5125,34963);under['material']=len(d['materials'])
 d['materials'].append({'name':'Kawara dark fired underlay','pbrMetallicRoughness':{'baseColorFactor':[.10,.105,.105,1],'metallicFactor':0,'roughnessFactor':.91}})
 mesh['primitives'].append(under)
 P=[];N=[];U=[];tiles=[];coverage=0.;expected=0.
 # origin at each edge centre; orthonormal upslope tangent, width tangent.
 planes=[([0,EAVE,-.53],[1,0,0],[0,RIDGE-EAVE,-DZ],2.73,1.2012),
         ([0,EAVE,-7.48],[-1,0,0],[0,RIDGE-EAVE,DZ],2.73,1.2012),
         ([2.73,EAVE,-4.005],[0,0,1],[-DX,RIDGE-EAVE,0],3.475,0.),
         ([-2.73,EAVE,-4.005],[0,0,-1],[DX,RIDGE-EAVE,0],3.475,0.)]
 for pi,(origin,u,v,w0,w1) in enumerate(planes):
  origin,u,v=np.array(origin,float),np.array(u,float),np.array(v,float);span=np.linalg.norm(v);v/=span;normal=np.cross(v,u)
  if normal[1]<0:normal=-normal
  expected+=(w0+w1)*span
  half=lambda y:w0+(w1-w0)*y/span
  # Use the closest integer number of working rows on actual slope,
  # 235 mm nominal, within 4mm where source slope allows.
  nu=math.ceil(2*w0/W);nv=round(span/L);step=span/nv
  for j in range(nv):
   y0=j*step
   for i in range(nu):
    x0=-w0+i*W;crop=CROPS[(i*7+j*3+pi*5)%len(CROPS)]
    def height(q):
     x,y=q;fu=np.clip((x-x0)/W,0,1);fv=np.clip((y-y0)/step,0,1)
     return .005+np.interp(fu,US,PROF)+np.interp(fv,VS,LIP)
    def world(q,h=None):return origin+u*q[0]+v*q[1]+normal*(height(q)if h is None else h)
    def uv(q):
     fu=np.clip((q[0]-x0)/W,0,1);fv=np.clip((q[1]-y0)/step,0,1)
     return [(crop[0]+fu*(crop[2]-crop[0]))/1024,(crop[1]+fv*(crop[3]-crop[1]))/1024]
    tile_area=0.
    def emit(a,b,c,want):
     A,B,C=np.array(a[0]),np.array(b[0]),np.array(c[0]);q=np.cross(B-A,C-A);ll=np.linalg.norm(q)
     if ll<1e-9:return
     if q@want<0:b,c=c,b;B,C=C,B;q=-q
     P.extend([A,B,C]);N.extend([q/ll]*3);U.extend([a[1],b[1],c[1]])
    for xa,xb in zip(US[:-1],US[1:]):
     for ya,yb in zip(VS[:-1],VS[1:]):
      # Full exposed footprint, clipped exactly to the four hipped roof faces.
      poly=np.array([[x0+W*xa,y0+step*ya],[x0+W*xb,y0+step*ya],[x0+W*xb,y0+step*yb],[x0+W*xa,y0+step*yb]])
      for fn in (lambda q:q[0]+half(q[1]),lambda q:half(q[1])-q[0]):
       if len(poly):poly=clip(poly,fn)
      if len(poly)<3:continue
      for k in range(1,len(poly)-1):
       a,b,c=poly[[0,k,k+1]];area=abs(np.linalg.det(np.array([b-a,c-a])))/2
       if area<1e-10:continue
       tile_area+=area;emit((world(a),uv(a)),(world(b),uv(b)),(world(c),uv(c)),normal)
    if tile_area>1e-9:
     coverage+=tile_area;tiles.append([pi,i,j,tile_area])
     # Eave-facing exposed lip. No coplanar double faces; skirt ends at
     # the upper profile of the preceding row (or exact substrate at eave).
     xl=max(x0,-half(y0));xr=min(x0+W,half(y0))
     cuts=sorted(set([xl,xr]+[x0+W*q for q in US if xl<x0+W*q<xr]))
     if xr>xl+1e-8:
      for aa,bb in zip(cuts,cuts[1:]):
       a=np.array([aa,y0]);b=np.array([bb,y0]);bot=lambda q:0. if j==0 else height(q)-LIP[0]
       emit((world(a),uv(a)),(world(b),uv(b)),(world(b,bot(b)),uv(b)),-v)
       emit((world(a),uv(a)),(world(b,bot(b)),uv(b)),(world(a,bot(a)),uv(a)),-v)
 assert abs(coverage-expected)<.001,(coverage,expected);assert 650<len(tiles)<950,(len(tiles))
 P=np.asarray(P);N=np.asarray(N);U=np.asarray(U);assert np.isfinite(P).all()and np.isfinite(N).all()and np.isfinite(U).all()
 actual=P.astype('<f4').astype(float).reshape(-1,3,3)
 actualArea=np.linalg.norm(np.cross(actual[:,1]-actual[:,0],actual[:,2]-actual[:,0]),axis=1)/2
 assert np.min(actualArea)>1e-10 and len({tuple(sorted(map(tuple,t)))for t in actual})==len(actual),'Float32 degeneracy or duplicate tile'
 # New true geometry over 6 source substrate faces; no bounds expansion
 # beyond original hip/ridge caps (small tile heights within existing envelope).
 original=pos;assert np.all(P.min(axis=0)>=original.min(axis=0)-.015)and np.all(P.max(axis=0)<=original.max(axis=0)+.015)
 # Reuse source rough/color maps. Macro tile shape is geometry; scale scanned
 # normal strength down because its tile-scale normals are not J-form normals.
 tilemat=json.loads(json.dumps(d['materials'][ro['material']]));tilemat['name']='Original J53A shaped ceramic kawara';tilemat['normalTexture']['scale']=.15
 mi=len(d['materials']);d['materials'].append(tilemat)
 mesh['primitives'].append({'attributes':{'POSITION':acc(P,'VEC3'),'NORMAL':acc(N,'VEC3'),'TEXCOORD_0':acc(U,'VEC2')},'material':mi,'mode':4})
 # Original exact image bytes embedded for independently movable GLB.
 images=[]
 for im in d['images']:
  data=(src.parent/im['uri']).read_bytes();assert H(data)==im['extras']['yomichiRaster']['id'];images.append(H(data));im['bufferView']=append(data);del im['uri']
 while len(buf)%4:buf.append(0)
 d['buffers'][0]['byteLength']=len(buf);d['asset']['generator']='Yomichi source-bound original J53A hip roof cook'
 j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 payload=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
 out.mkdir(parents=True,exist_ok=True);z=gzip.compress(payload,compresslevel=6,mtime=0);(out/'house2-kawara.glb.gz').write_bytes(z)
 report={'schema':'yomichi/arch-house2-kawara/1','sourceGLBSHA256':SOURCE,'glbSHA256':H(payload),'packedSHA256':H(z),'packedBytes':len(z),'originalRoofTriangles':214,'substrateTriangles':6,'trimTriangles':208,'newTileTriangles':len(P)//3,'realTilePatches':len(tiles),'coveredAreaM2':coverage,'expectedAreaM2':expected,'nominalWidthM':W,'nominalWorkingLengthM':L,'newBounds':[P.min(axis=0).tolist(),P.max(axis=0).tolist()],'sourceImageSHA256':images,'scope':'Independent new hipped roof tile geometry; source building walls, original footprint and collision unchanged. Fresh physical bake mandatory before GI use.'}
 (out/'house2-kawara.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('site',type=Path);q.add_argument('--out',type=Path,required=True);a=q.parse_args();cook(a.site,a.out)
