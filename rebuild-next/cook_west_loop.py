#!/usr/bin/env python3
"""Exact source-ground west return loop prototype, no runtime acceptance yet.
Clips pavement to existing outer footprint; uses actual old shoulder triangles
as support within the T junction, with no overlap or fictitious support plane.
"""
import argparse,gzip,hashlib,json,math,struct
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union,triangulate
import cook_west_lane as west
from cook_terrain import read_model
from cook_west_lane import Terrain,District,ROOT,H
CENTER=[[-75,-12.5],[-77.5,-7.875],[-73,-3.5],[-68,-4.5],[-55,-3.8],[-46.5,-4.5],[-43.7,-7.5],[-43.7,-12],[-43.7,-17.3]]
ROAD='4cb5f4751f746230a79376eeab75b27d7c8cebc7275f5ad6f2212d71ffaea038'
class LoopTerrain(Terrain):
 def __init__(self,site,manifest,place):
  id='r24-native-soil-replacement';r=next(x for x in place['models']if x['id']==id);o=next(x for x in place['instances']if x['model']==id)
  g,_=read_model(site,manifest,r,o);T=np.concatenate([v[:,:12].copy().view('<f4').reshape(-1,3)[ix]for _,v,ix in g]).astype(float)
  lo=T.min(1);hi=T.max(1);ok=(hi[:,0]>=-85)&(lo[:,0]<=-39)&(hi[:,2]>=-24)&(lo[:,2]<=4)
  self.T=T[ok];self.lo=self.T.min(1);self.hi=self.T.max(1)
def bilinear_height(x,z,t):
 a,b,c=np.asarray(t,float);u=b-a;v=c-a;den=u[0]*v[2]-u[2]*v[0];assert abs(den)>1e-10
 s=((x-a[0])*v[2]-(z-a[2])*v[0])/den;q=(u[0]*(z-a[2])-u[2]*(x-a[0]))/den
 return a[1]+s*u[1]+q*v[1]
def poly(t):return Polygon([(v[0],v[2])for v in t])
def split_rows(rows):
 for a,b in zip(rows,rows[1:]):
  for j in range(6):
   yield j,[a[j],a[j+1],b[j+1]]
   yield j,[a[j],b[j+1],b[j]]
def clipped_triangles(p):
 if p.is_empty or p.area<1e-10:return
 if p.geom_type!='Polygon':
  if hasattr(p,'geoms'):
   for x in p.geoms:yield from clipped_triangles(x)
  return
 ts=[t for t in triangulate(p)if p.covers(t) and t.area>1e-10]
 assert abs(sum(t.area for t in ts)-p.area)<max(1e-8,p.area*1e-7),'Incomplete polygon triangulation'
 for t in ts:yield list(t.exterior.coords)[:3]
def cook(site,source,out):
 mr=(site/'manifest.sha256.json').read_bytes();assert H(mr)==ROOT
 manifest=json.loads(mr);place=json.loads((site/'imports/placements.json').read_bytes());world=json.loads((site/'world.json').read_bytes());t=LoopTerrain(site,manifest,place)
 old=json.loads((source/'west-lane.json').read_text());raw=gzip.decompress((source/'west-lane.glb.gz').read_bytes());assert H(raw)==old['glbSHA256']==ROAD
 oldrows=old['supportRows'];oldtris=list(split_rows(oldrows));oldpoly=unary_union([poly(q)for j,q in oldtris]);assert oldpoly.is_valid
 west.CENTER=CENTER;pts=west.path_samples();rows=[]
 for i,p in enumerate(pts):
  tangent=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)];tangent/=np.linalg.norm(tangent);normal=np.array([-tangent[1],tangent[0]])
  a=[]
  for off in (-2.13,-1.93,-1.73,0.,1.73,1.93,2.13):
   x,z=p+normal*off;assert west.clear(world['solids']+[q['solid']for q in old['plots']],x,z,.025),(x,z,'solid')
   y=t.h(x,z)+(.045 if abs(off)<1.8 else .018)+.014*(1-abs(off)/2.13);a.append((float(x),float(y),float(z)))
  rows.append(a)
 rows[0]=oldrows[-1] # exact shared cap: same actual coordinates/elevation
 # No independent coplanar overlap with previous road. Source elevation on
 # each clipped triangle interpolated, snapped only at actual shared boundary.
 mesh=District();support=[];pieces=[];new_outer=unary_union([poly(q)for _,q in split_rows(rows)])
 ov=new_outer.intersection(oldpoly);assert ov.area>0
 def vertex(x,z,tri):
  p=Point(x,z);y=bilinear_height(x,z,tri)
  if oldpoly.boundary.distance(p)<1e-7:
   for _,v in oldtris:
    if poly(v).buffer(1e-7).covers(p):
     y=bilinear_height(x,z,v);break
  return [x,y,z]
 for j,tri in split_rows(rows):
  diff=poly(tri).difference(oldpoly)
  for v in clipped_triangles(diff):
   q=[vertex(x,z,tri)for x,z in v];mesh.tri(0 if j in (2,3)else 1,q,want=[0,1,0]);pieces.append(poly(q))
   if j in (2,3):support.append(q)
 # T-connection uses actual existing concrete shoulder, clipped to new
 # asphalt corridor for legal capsule support; no new rendered triangles.
 asphalt=unary_union([poly(q)for j,q in split_rows(rows)if j in (2,3)])
 shoulder=[]
 for j,tri in oldtris:
  if j in (2,3):continue
  for v in clipped_triangles(poly(tri).intersection(asphalt)):
   shoulder.append([[x,bilinear_height(x,z,tri),z]for x,z in v])
 allSupport=unary_union([poly(q)for j,q in oldtris if j in (2,3)]+[poly(q)for q in support+shoulder])
 supported=[allSupport.buffer(1e-6).covers(Point(*p).buffer(.21,resolution=12))for p in pts]
 assert all(supported),[list(p)for p,v in zip(pts,supported)if not v][:10]
 merged=unary_union(pieces);print('overlaps',merged.intersection(oldpoly).area,sum(p.area for p in pieces)-merged.area);assert merged.intersection(oldpoly).area<1e-7 and abs(sum(p.area for p in pieces)-merged.area)<1e-6
 # Preserve exact old road material bytes and indices, extract image payloads
 # from actual Windows candidate, no extra generated textures.
 n=struct.unpack_from('<I',raw,12)[0];oldDoc=json.loads(raw[20:20+n]);oldBuf=raw[28+n:]
 d={'asset':{'version':'2.0','generator':'Yomichi source-supported west loop'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'materials':oldDoc['materials'][:2],'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':oldDoc['textures'][:6],'samplers':oldDoc['samplers']};buf=bytearray()
 def view(b,target=None):
  buf.extend(b'\0'*(-len(buf)%4));q={'buffer':0,'byteOffset':len(buf),'byteLength':len(b)}
  if target:q['target']=target
  i=len(d['bufferViews']);d['bufferViews'].append(q);buf.extend(b);return i
 for im in oldDoc['images'][:6]:
  v=oldDoc['bufferViews'][im['bufferView']];b=oldBuf[v['byteOffset']:v['byteOffset']+v['byteLength']];assert H(b)==im['extras']['yomichiRaster']['id'];d['images'].append({**im,'bufferView':view(b)})
 def acc(a,t):
  a=np.asarray(a,'<f4');i=len(d['accessors']);d['accessors'].append({'bufferView':view(a.tobytes(),34962),'componentType':5126,'count':len(a),'type':t,'min':a.min(0).tolist(),'max':a.max(0).tolist()});return i
 count=0
 for k,vs in sorted(mesh.data.items()):
  a=np.asarray(vs,'<f4');tri=a[:,:3].astype(float).reshape(-1,3,3);assert np.all(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10)
  d['meshes'][0]['primitives'].append({'attributes':{'POSITION':acc(a[:,:3],'VEC3'),'NORMAL':acc(a[:,3:6],'VEC3'),'TEXCOORD_0':acc(a[:,6:],'VEC2')},'material':k,'mode':4});count+=len(a)//3
 buf.extend(b'\0'*(-len(buf)%4));d['buffers']=[{'byteLength':len(buf)}];j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
 z=gzip.compress(b,6,mtime=0);out.mkdir(parents=True,exist_ok=True);(out/'west-loop.glb.gz').write_bytes(z)
 rec={'schema':'yomichi/west-return-loop/1','sourceManifestSHA256':ROOT,'sourceRoadSHA256':ROAD,'glbSHA256':H(b),'packedSHA256':H(z),'packedBytes':len(z),'triangles':count,'routeLengthM':float(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()),'centerRoute':pts.tolist(),'actualRenderedSupportTriangles':support,'existingShoulderSupportTriangles':shoulder,'jointOverlapM2':float(merged.intersection(oldpoly).area),'innerSampleCount':len(pts),'sourceClearanceScope':'source legacy AABB and original west houses, full native/imported plan audit separate; no gameplay acceptance'}
 (out/'west-loop.json').write_text(json.dumps(rec,indent=2)+'\n');print({k:v for k,v in rec.items() if k not in ('centerRoute','actualRenderedSupportTriangles','existingShoulderSupportTriangles')})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('site',type=Path);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();cook(a.site,a.source,a.out)
