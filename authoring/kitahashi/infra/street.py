"""Actual walkable civil surface, Y up, designed between existing street levels.
All visible finishes are sourced CC0 PBR; original online display models stay
separate. Kerb breaks, joints and drains are modelled rather than painted shadows.
"""
from models import GLB,texture,ASSETS,P
from PIL import Image,ImageOps,ImageStat
import numpy as np,math,json,sys,hashlib
def road(src,dst,scans=None):
 scans=scans or P(__file__).resolve().parents[3]/'sources/scans'
 o=GLB(); groups={};tc={}
 def mat(name,base,rough=None,normal=None,color=[1]*4,metal=0.,roughfac=1.):
  pm={'baseColorFactor':color,'metallicFactor':metal,'roughnessFactor':roughfac};mm={'name':name,'pbrMetallicRoughness':pm,'doubleSided':False}
  def put(img,key):
   if key not in tc:
    dat,mime=texture(img,1024,False,90);tc[key]=o.tex(dat,mime,key)
   return {'index':tc[key]}
  if base:pm['baseColorTexture']=put(Image.open(base),base.name+base.parent.name)
  if normal:mm['normalTexture']={**put(Image.open(normal),'normal '+normal.name),'scale':.58}
  if rough:
   img=Image.open(rough);v=img.convert('RGB').split()[1] if '_arm.' in rough.name else img.convert('L');pm['metallicRoughnessTexture']=put(Image.merge('RGB',(Image.new('L',v.size,245),v,Image.new('L',v.size,int(metal*255)))),'rough '+rough.name+rough.parent.name)
  o.d['materials'].append(mm);return len(o.d['materials'])-1
 asp=src/'asphalt-weathered-neutral';conc=src/'concrete-drainage'
 a=mat('Poly Haven scanned aged asphalt',scans/'clean_asphalt_diff.jpg',scans/'clean_asphalt_arm.jpg',scans/'clean_asphalt_nor_gl.jpg',[.9,.9,.89,1.]);v=mat('scanned concrete roadside gully',scans/'concrete_floor_02_diff.jpg',scans/'concrete_floor_02_arm.jpg',scans/'concrete_floor_02_nor_gl.jpg',color=[.70,.73,.73,1.])
 wear=mat('reinstated pavement patch',asp/'map_basecolor.png',asp/'map_roughness.png',asp/'map_normal.png',[.63,.64,.64,1.]);stone=mat('worn scanned concrete footway',scans/'concrete_floor_02_diff.jpg',scans/'concrete_floor_02_arm.jpg',scans/'concrete_floor_02_nor_gl.jpg',color=[.86,.88,.87,1.]);soil=mat('ground under neighbourhood parcels',scans/'brown_mud_03_diff.jpg',scans/'brown_mud_03_arm.jpg',scans/'brown_mud_03_nor_gl.jpg',[.78,.82,.72,1.])
 iron=mat('galvanized drain grate',None,color=[.25,.27,.255,1],metal=.83,roughfac=.56);tar=mat('compressed tar joint',None,color=[.062,.062,.061,1.],roughfac=.76)
 def face(verts,m,uv0): 
  p=np.array(verts);n=np.cross(p[1]-p[0],p[2]-p[0]);nl=np.linalg.norm(n)
  if nl<1e-8:return
  n=n/nl;g=groups.setdefault(m,{'POSITION':[],'NORMAL':[],'TEXCOORD_0':[],'idx':[]});g['POSITION'].append(p);g['NORMAL'].append(np.tile(n,(len(p),1)));g['TEXCOORD_0'].append(np.asarray(uv0));g['idx'].append(np.array([0,1,2,0,2,3] if len(p)==4 else [0,1,2]))
 def top(x0,x1,z0,z1,y,m,period=2.3,angle=0):
  ps=[[x0,y,z0],[x0,y,z1],[x1,y,z1],[x1,y,z0]];face(ps,m,[[(p[0]*math.cos(angle)+p[2]*math.sin(angle))/period,(-p[0]*math.sin(angle)+p[2]*math.cos(angle))/period]for p in ps])
 def beam(x0,x1,z0,z1,bot,y,m):
  top(x0,x1,z0,z1,y,m,.85)
  for p1,p2 in [((x1,z0),(x0,z0)),((x1,z1),(x1,z0)),((x0,z1),(x1,z1)),((x0,z0),(x0,z1))]:
   face([[p1[0],bot,p1[1]],[p1[0],y,p1[1]],[p2[0],y,p2[1]],[p2[0],bot,p2[1]]],m,[[0,0],[0,.12],[1,.12],[1,0]])
 def edge(x,side):return (23.95+side*(2.13+.14*math.sin(x*.17)+.050*math.sin(x*.48)))
 # Road texture follows the real survey centreline, staggered verge panels reach shop thresholds.
 samples=np.linspace(10.8,63.75,99)
 for xa,xb in zip(samples[:-1],samples[1:]):
  for lo,hi in zip([-1,-.64,0,.64],[-.64,0,.64,1]):
   ps=[]
   for x,t in [(xa,lo),(xa,hi),(xb,hi),(xb,lo)]:ps.append([x,-.006+min(1.,max(0.,(x-10.8)/4.7))*(.018+.025*(1-abs(t)**1.6)),23.95+t*(edge(x,1)-23.95)])
   face(ps,a,[[(x*.873+z*.488)/3.8+0.06*math.sin(x*.22),(-x*.488+z*.873)/3.8]for x,y,z in ps])
  for side in[-1,1]:
   zz=edge((xa+xb)/2,side);inner=zz+side*.04;outer=zz+side*.24;d0=min(inner,outer);d1=max(inner,outer);bottom=-.045
   top(xa,xb,d0,d1,bottom,v,.7);beam(xa+.003,xb-.003,zz-.032,zz+.032,bottom,.031,v)
   # Drain must remain horizontal and porous in unbridged intervals. Continuous sidewalk behind.
   door=((int((xa-15.5)/.565)%23)<9) 
   if door:
    beam(xa+.006,xb-.006,d0,d1,bottom,.050,v)
    if int(xa*7)%3==0:top((xa+xb)/2-.052,(xa+xb)/2+.052,(d0+d1)/2-.012,(d0+d1)/2+.012,.0507,tar,.7)
   elif int((xa-15.5)/.565)%7 in(0,1):
    for ix in np.arange(xa+.014,xb-.008,.047):beam(ix,min(xb-.006,ix+.018),d0,d1,bottom,.043,iron)
   zz=outer+side*.046;beam(xa+.004,xb-.004,zz-.045,zz+.045,-.045,.084,v)
   foot=21.13 if side==-1 else 26.77;z0,z1=sorted([zz,foot]);top(xa,xb,z0,z1,.085,stone,1.57,.61)
 # Not uniform black stripes; two neighbourhood utility excavations have separately oriented finish and narrow repaired seams.
 for interior in [(22.7,25.17,23.16,23.76),(43.4,47.32,24.71,25.15),(56.42,57.07,23.42,24.62)]:
  x0,x1,z0,z1=interior;top(x0,x1,z0,z1,.0385,wear,1.51,-.77)
 # Destination end bends in the line of housing, not open sky beyond a flat map.
 # Soil between the actual plots north/south lies under their foundations.
 for z0,z1 in [(9.,21.13),(26.77,40.)]:
  top(15.5,65.1,z0,z1,-.025,soil,3.4,.43)
 # Continuous narrow apron, with separate materials and space behind for actual dirt yards.
 for z0,z1 in [(20.25,21.13),(26.77,27.65)]:top(15.5,63.75,z0,z1,.025,stone,2.1,.17)
 # Four independent tiled driveways; do not create a continuous pale concrete pad.
 for x0,x1,z0,z1 in [(16.2,18.8,27.65,30.2),(28.1,30.0,18.1,20.25),(40.4,42.6,27.65,29.3),(53.1,55.5,18.,20.25)]:top(x0,x1,z0,z1,.023,stone,1.8,.23)
 prims=[o.prim(g,m) for m,g in groups.items()];o.write(dst,prims)
if __name__=='__main__':road(P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]) if len(sys.argv)>3 else None)
