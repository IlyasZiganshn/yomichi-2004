#!/usr/bin/env python3
"""Period-appropriate small planted rest pocket beside the actual west loop.
Reference: MLIT 1994 pocket parks (benches, planted beds, water, timber),
https://www.cgr.mlit.go.jp/furusato/contents/hiroshima/h23.htm.
Original layout/geometry; no people or copied architectural image.
"""
import argparse,gzip,json,math,struct
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
from cook_west_loop import LoopTerrain,clipped_triangles,bilinear_height,split_rows,poly
from cook_west_lane import ROOT,H,clear
from cook_west_yards import Yard
from compile_world import model_geometry,glb_document,transform_bounds,union
WEST='4cb5f4751f746230a79376eeab75b27d7c8cebc7275f5ad6f2212d71ffaea038'
LOOP='68ebb56ef08f2a9e34a73ce36efb2f9fa5ed3fce29a55eff955db9c6667cf853'
YARD='d6c34e73213564f7aa7512f0d0be2974528a8b334ef18dad85ec662538097013'
def doc(path,sha):
 raw=gzip.decompress(path.read_bytes());assert H(raw)==sha;n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),raw[28+n:]
def tris_for(d,b):
 for p in d['meshes'][0]['primitives']:
  a=d['accessors'][p['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];assert a['componentType']==5126 and 'indices'not in p
  t=np.frombuffer(b,'<f4',count=a['count']*3,offset=v['byteOffset']).astype(float).reshape(-1,3,3)
  for q in t:yield p['material'],q.tolist()
def cook(site,westdir,loopdir,yarddir,out):
 raw=(site/'manifest.sha256.json').read_bytes();assert H(raw)==ROOT
 manifest=json.loads(raw);place=json.loads((site/'imports/placements.json').read_bytes());world=json.loads((site/'world.json').read_bytes());terrain=LoopTerrain(site,manifest,place)
 west=json.loads((westdir/'west-lane.json').read_text());loop=json.loads((loopdir/'west-loop.json').read_text());assert west['glbSHA256']==WEST and loop['glbSHA256']==LOOP
 ld,lb=doc(loopdir/'west-loop.glb.gz',LOOP);looptris=list(tris_for(ld,lb));oldtris=list(split_rows(west['supportRows']))
 roadpoly=unary_union([poly(t)for _,t in oldtris+looptris]);assert roadpoly.is_valid
 # Small neighborhood rest pocket within source-vacant loop interior.
 # Oval gravel seating, straight permeable entry, two planted soil beds
 # (actual ground, never a pavement/vegetation overlap).
 entrance=box(-69.8,-8.50,-68.45,-3.9)
 plaza=Polygon([(-69.1+2.60*math.cos(i*2*math.pi/64),-9.0+1.72*math.sin(i*2*math.pi/64))for i in range(64)])
 beds=[Point(-70.81,-9.42).buffer(.63,resolution=18),Point(-67.4,-9.35).buffer(.53,resolution=18)]
 surface=plaza.union(entrance).difference(unary_union(beds)).difference(roadpoly);assert surface.is_valid
 mesh=Yard();support=[];shoulder=[]
 # Small 20cm cells over real barycentric terrain; clip to exact ground
 # polygon and old/new roadway, snap shared mesh boundaries to actual loop.
 minx,minz,maxx,maxz=surface.bounds
 for x in np.arange(minx,maxx,.20):
  for z in np.arange(minz,maxz,.20):
   clip=box(x,z,x+.2,z+.2).intersection(surface)
   for tri in clipped_triangles(clip):
    q=[]
    for xx,zz in tri:
     assert clear(world['solids']+[p['solid']for p in west['plots']],xx,zz,.02)
     y=terrain.h(xx,zz)+.026
     if roadpoly.boundary.distance(Point(xx,zz))<1e-7:
      for _,t in looptris:
       if poly(t).buffer(1e-7).covers(Point(xx,zz)):y=bilinear_height(xx,zz,t);break
     q.append([xx,y,zz])
    mesh.tri(4,q,want=[0,1,0]);support.append(q)
 for k,t in looptris:
  if k!=1:continue
  for tri in clipped_triangles(poly(t).intersection(entrance)):
   shoulder.append([[x,bilinear_height(x,z,t),z]for x,z in tri])
 # Physical rings supporting only actual planted soil, no walkable cover.
 for bed in beds:
  x,z=bed.centroid.x,bed.centroid.y;r=math.sqrt(bed.area/math.pi)
  for i in range(32):
   a=i*2*math.pi/32;b=(i+1)*2*math.pi/32
   def at(t,rr,dy):
    xx=x+rr*math.cos(t);zz=z+rr*math.sin(t);return [xx,terrain.h(xx,zz)+dy,zz]
   mesh.quad(0,at(a,r,.04),at(b,r,.04),at(b,r+.09,.12),at(a,r+.09,.12),[0,1,0])
   mesh.quad(0,at(a,r+.09,-.03),at(b,r+.09,-.03),at(b,r+.09,.12),at(a,r+.09,.12),[math.cos((a+b)/2),0,math.sin((a+b)/2)])
 # Real timber slatted bench on cast concrete piers plus metal supports.
 x0,x1,z0,z1=-69.72,-68.22,-10.38,-10.00;y=max(terrain.h(x,z)for x in(x0,x1)for z in(z0,z1))+.026
 for x in (x0+.17,x1-.27):mesh.box(0,x,x+.10,y-.025,y+.42,z0,z1)
 for j in range(5):mesh.box(1,x0,x1,y+.42,y+.46,z0+j*.075,z0+j*.075+.061)
 for x in (x0+.20,x1-.20):mesh.pipe(2,(x,y+.36,z0+.03),(x,y+.82,z0-.03),.018,12)
 for j in range(3):mesh.box(1,x0,x1,y+.55+j*.087,y+.62+j*.087,z0-.05,z0-.015)
 solids=[[(x0+x1)/2,(z0+z1)/2,x1-x0,z1-z0+.055,.84,y-.02],
         [-70.81,-9.42,.70,.70,2.8,terrain.h(-70.81,-9.42)],[-67.4,-9.35,.61,.61,2.5,terrain.h(-67.4,-9.35)]]
 # Original privately fictional water stand: actual trough and steel pipe
 # with non-running tap, period appropriate; no animation claimed.
 x,z=-67.23,-10.26;y=terrain.h(x,z)+.02
 mesh.box(0,x-.22,x+.22,y,y+.10,z-.20,z+.20);mesh.box(0,x-.12,x+.12,y+.10,y+.68,z-.11,z+.11)
 mesh.box(0,x-.23,x+.23,y+.68,y+.73,z-.18,z+.18)
 for x1,x2,z1,z2 in [(x-.23,x-.19,z-.18,z+.18),(x+.19,x+.23,z-.18,z+.18),(x-.19,x+.19,z-.18,z-.14),(x-.19,x+.19,z+.14,z+.18)]:mesh.box(0,x1,x2,y+.73,y+.79,z1,z2)
 mesh.pipe(2,(x,y+.74,z+.10),(x,y+.98,z+.10),.015,14);mesh.pipe(2,(x,y+.98,z+.10),(x,y+.98,z-.045),.015,14);mesh.pipe(2,(x,y+.98,z-.045),(x,y+.94,z-.045),.015,14)
 solids.append([x,z,.46,.36,1.,y])
 # Exact user source natural tree/fern/small shrub assets. Distinct model
 # silhouettes, source SHA and actual transformed conservative bounds.
 plants=[]
 for mid,x,z,scale,yaw in [('nature-momiji',-70.81,-9.42,.55,.71),('nature-yamazakura-far',-67.4,-9.35,.26,2.1),
   ('nature-v6-fern-compact',-71.22,-9.11,.85,.3),('nature-v6-fern-little',-70.48,-9.65,.91,2.4),('nature-v6-fern-spreading',-67.9,-9.42,.55,4.7),
   ('nature-shrub',-67.13,-9.04,1.,1.9),('nature-shrub',-70.81,-9.89,.87,1.1)]:
  m=next(q for q in place['models']if q['id']==mid);src=gzip.decompress((site/'imports'/m['url'].split('?')[0]).read_bytes());assert H(src)==m['sourceSha256']
  parts,_,tri=model_geometry(glb_document(src));b=union([transform_bounds(q,t)for q,t in parts]);assert max(abs(b[0][0]),abs(b[1][0]),abs(b[0][2]),abs(b[1][2]))*scale<1.75
  plants.append({'model':mid,'sourceSHA256':m['sourceSha256'],'position':[x,terrain.h(x,z),z],'scale':[scale,scale,scale],'yaw':yaw,'triangles':tri})
 # Check surface visible intersection and a continuous quiet walking entrance.
 actual=unary_union([poly(q)for q in support]);assert actual.intersection(roadpoly).area<1e-8 and abs(actual.area-surface.area)<1e-6
 # Complete path crosses existing road/shoulder, uses exact geometry and
 # stays between benches/plant beds. No fictional flat support.
 allp=unary_union([poly(q)for q in support+shoulder+loop['actualRenderedSupportTriangles']])
 pts=[(-69.1,float(z))for z in np.linspace(-4.25,-9.54,28)]
 assert all(allp.buffer(1e-7).covers(Point(*p).buffer(.21,resolution=12))for p in pts)
 # Material bytes copied from exact actual yard GLB, no new texture data.
 od,ob=doc(yarddir/'west-yards.glb.gz',YARD);d={'asset':{'version':'2.0','generator':'Yomichi small original planted rest pocket'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'materials':od['materials'],'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':od['textures'],'samplers':od['samplers']};buf=bytearray()
 def view(data,target=None):
  buf.extend(b'\0'*(-len(buf)%4));q={'buffer':0,'byteOffset':len(buf),'byteLength':len(data)}
  if target:q['target']=target
  i=len(d['bufferViews']);d['bufferViews'].append(q);buf.extend(data);return i
 for im in od['images']:
  v=od['bufferViews'][im['bufferView']];b=ob[v['byteOffset']:v['byteOffset']+v['byteLength']];assert H(b)==im['extras']['yomichiRaster']['id'];d['images'].append({**im,'bufferView':view(b)})
 def acc(a,t):
  a=np.asarray(a,'<f4');i=len(d['accessors']);d['accessors'].append({'bufferView':view(a.tobytes(),34962),'componentType':5126,'count':len(a),'type':t,'min':a.min(0).tolist(),'max':a.max(0).tolist()});return i
 count=0
 for k,vs in sorted(mesh.data.items()):
  a=np.asarray(vs,'<f4');tri=a[:,:3].astype(float).reshape(-1,3,3);good=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10;assert good.all()
  d['meshes'][0]['primitives'].append({'attributes':{'POSITION':acc(a[:,:3],'VEC3'),'NORMAL':acc(a[:,3:6],'VEC3'),'TEXCOORD_0':acc(a[:,6:],'VEC2')},'material':k,'mode':4});count+=len(a)//3
 buf.extend(b'\0'*(-len(buf)%4));d['buffers']=[{'byteLength':len(buf)}];j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
 # Independent conservative source raster from exact return-loop audit.
 rasterPath=loopdir/'clearance/west-occ.npz';assert H(rasterPath.read_bytes())=='cf9622bd03655b8a51f6a9f399b9ff0a23dea47ad8ab08fd788815f175a87fa3';raster=np.load(rasterPath);dist=raster['dist'];ox,oz,step=[float(raster[k])for k in ('x0','z0','step')]
 def clearance(x,z):return float(dist[int(round((z-oz)/step)),int(round((x-ox)/step))])
 geometric_clearance=min(clearance(v[0],v[2])for q in mesh.data.values()for v in q);plant_clearance=min(clearance(p['position'][0],p['position'][2])for p in plants)
 assert geometric_clearance>=2.0 and plant_clearance>=2.75
 z=gzip.compress(b,6,mtime=0);out.mkdir(parents=True,exist_ok=True);(out/'pocket-garden.glb.gz').write_bytes(z)
 rec={'schema':'yomichi/pocket-garden/1','sourceManifestSHA256':ROOT,'sourceRoadSHA256':WEST,'sourceLoopSHA256':LOOP,'sourceYardSHA256':YARD,'glbSHA256':H(b),'packedSHA256':H(z),'packedBytes':len(z),'triangles':count,'surfaceAreaM2':actual.area,'minimumRasterGeometryClearanceM':geometric_clearance,'minimumPlantCenterClearanceM':plant_clearance,'supportTriangles':support,'existingShoulderTriangles':shoulder,'walkSamples':pts,'solids':solids,'plants':plants,'sourcePlantTriangles':sum(p['triangles']for p in plants),'scope':'Original source-ground pocket park prototype, no actual walk/lighting acceptance yet.'}
 (out/'pocket-garden.json').write_text(json.dumps(rec,indent=2)+'\n');print({k:v for k,v in rec.items()if k not in ('supportTriangles','existingShoulderTriangles','walkSamples','plants','solids')})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('site',type=Path);p.add_argument('--west',type=Path,required=True);p.add_argument('--loop',type=Path,required=True);p.add_argument('--yard',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();cook(a.site,a.west,a.loop,a.yard,a.out)
