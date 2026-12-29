"""Structural street daylight correction: an open roof monitor and occupied side frontages. No global uplift, no emissive glass."""
import json,math
import numpy as np
from pathlib import Path
D=Path(__file__).resolve().parents[1];G=[];C=[];rm=set()
def load(name):
 import gzip
 a=D/'sources'/(name+'.json');return json.loads((a.read_bytes() if a.exists()else gzip.decompress((a.with_suffix('.json.gz')).read_bytes())).decode())
M={219:0xa39486,220:0x726252,221:0x565755,222:0x626660,223:0x67818b,218:0x8e8a7e,224:0x696f66,233:0xb6b0a0,232:0x807362,234:0x8c7860,136:0x889694,145:0x9d9d8d}
def face(pts,r,name,c=None,n=None):
 v=np.asarray(pts,float)
 if len(v)==3:v=np.vstack((v,v[-1]))
 a=np.cross(v[1]-v[0],v[2]-v[0]);l=np.linalg.norm(a)
 if l<1e-10:return
 if n is not None and np.dot(a,n)<0:
  v=v[[2,1,0,3]] if np.array_equal(v[3],v[2]) else v[::-1];a=-a
 a=a/l;h=np.argmax(abs(a));uv=[[round(p[0 if h!=0 else 2]/1.23,5),round((-p[2]if h==1 else-p[1])/1.23,5)]for p in v]
 G.append([v.round(5).tolist(),a.round(6).tolist(),c if c is not None else M[r],name,uv,r])
def box(x0,x1,y0,y1,z0,z1,r,name,c=None,col=False):
 if min(x1-x0,y1-y0,z1-z0)<=1e-8:return
 p=[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)]
 for ids in [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]:face([p[i]for i in ids],r,name,c)
 if col:C.append([(x0+x1)/2,(z0+z1)/2,x1-x0,z1-z0,y1,y0,name])
def clamp_split(v,dim,sign,limit):
 def d(u):return sign*(u[dim]-limit)
 if not v:return []
 out=[]
 for a,b in zip(v,v[1:]+v[:1]):
  da,db=d(a),d(b)
  if da>=0:out.append(a)
  if (da>0 and db<0)or(da<0 and db>0):out.append(a+da/(da-db)*(b-a))
 return out
def first(n,p,r):
 for i in range(1,len(p)-1):face([p[0],p[i],p[i+1]],r,n)
def cut(rec,x0,x1,z0,z1):
 v,n,c,name,uv,r=rec[:6]
 # UV interpolation as well as the position is performed at the new real opening.
 v=[np.array([*p,*t])for p,t in zip(v,uv)]
 if np.array_equal(v[2],v[3]):v=v[:3]
 rem=v
 for dim,sign,limit in [(0,1,x0),(0,-1,x1),(2,1,z0),(2,-1,z1)]:
  if not rem:break
  outside=clamp_split(rem,dim,-sign,limit)
  for j in range(1,len(outside)-1):
   t=[outside[0],outside[j],outside[j+1],outside[j+1]];w=[q[:3]for q in t]
   if np.linalg.norm(np.cross(w[1]-w[0],w[2]-w[0]))<1e-9:continue
   G.append([[s.round(5).tolist()for s in w],n,c,name+' around real daylight well',[s[3:].round(5).tolist()for s in t],r])
  rem=clamp_split(rem,dim,sign,limit)
A=load('cycle-repair');P='Moriyama | purpose-built workshop roof lantern | ';xl,xr,zl,zr=-19.58,-16.84,-61.49,-57.20
for rec in A['geo']:
 nm=rec[3]
 if any(s in nm for s in ['small ridge ventilator','monitor ends','ridge ventilation blade']):rm.add(nm)
 elif any(s in nm for s in ['backward high ceiling','rear workshop sheds sloping plane','rear workshop sheds underside','rear workshop sheds folded standing seam','rear workshop sheds capped ridge']):
  rm.add(nm);cut(rec,xl,xr,zl,zr)
# Open well: the upper throat is smaller than inside of the ceiling to give bright sloped reveals.
# Daylight reaches the bench at normal incidence through actual clear glazing. There is no black closed ceiling behind.
def roofy(x):
 return 3.22+.4998*min((x+20.33)/1.428,( -15.57-x)/3.332)
def wallx(x,y,x2,y2,z0,z1,n,r=233):
 face([(x,y,z0),(x2,y2,z0),(x2,y2,z1),(x,y,z1)],r,P+'splayed lime-finished lightwell',None,n)
wallx(xl,3.01,xl+.12,roofy(xl)+.16,zl,zr,[1,0,0]);wallx(xr,3.01,xr-.12,roofy(xr)+.16,zl,zr,[-1,0,0])
for z,s in [(zl,1),(zr,-1)]:
 a,b=xl+.12,xr-.12
 for x,X in [(a,-18.902),(-18.902,b)]:
  face([(x,3.01,z),(X,3.01,z),(X,roofy(X)+.16,z+s*.09),(x,roofy(x)+.16,z+s*.09)],233,P+'end lightwell reveal',0xc2bbab,[0,0,s])
# Twin pitched, wired period glazing. Single physical dielectric sheet, profile around 2.5cm remits narrow mullions only.
l,r=xl+.09,xr-.09;g=-18.76;bot=3.84;peak=4.47;z0,z1=zl+.07,zr-.07
for a,b,ya,yb in [(l,g,bot,peak),(g,r,peak,bot)]:
 for k in range(5):
  z=z0+(z1-z0)*k/5;t=z0+(z1-z0)*(k+1)/5
  face([(a,ya,z),(a,ya,t),(b,yb,t),(b,yb,z)],136,P+'clear wired glazing bay '+str(k),0x8b9a98,[0,1,0])
  # A slim zinc standing cap bridges each actual glass seam.
  for edge in ([z]if k else[z-.006]):
   face([(a,ya+.018,edge-.014),(a,ya+.018,edge+.014),(b,yb+.018,edge+.014),(b,yb+.018,edge-.014)],222,P+'galvanized leaded bars',0x89918b,[0,1,0])
 for z in [z0,z1]:
  face([(a,ya-.01,z),(b,yb-.01,z),(b,roofy(b)+.105,z),(a,roofy(a)+.105,z)],136,P+'triangular glazed return',0x8b9a98,[0,0,1 if z==z1 else-1])
for x,y in [(l,bot),(g,peak),(r,bot)]:
 box(x-.022,x+.022,y-.025,y+.024,z0-.025,z1+.025,222,P+'ridge and glazing edge')
for x in [l,r]:box(x-.025,x+.025,roofy(x)+.08,bot,z0,z1,233,P+'genuine upstand',0xb2ab9b)
# Replace the two walking-side box masses with depth: occupied kitchen / low loom room, real side windows and useful covered verandas.
N=load('northlane')
for rec in N['geo']:
 nm=rec[3]
 if nm.startswith(('Weaver compound |','Tada home |')) and not ('raised ridge' in nm or 'foundation'in nm):rm.add(nm)
def house(x,z,w,d,h,name,sg,upper):
 # Front coords (n=0 front, +n into house; u along street). Real cubic rooms + architecturally thick floor/roof, never solid whole volume.
 F=x+sg*w/2;I=-sg
 def B(n0,n1,u0,u1,lo,hi,r,tag,c=None,solid=False):
  xx,XX=sorted([F+I*n0,F+I*n1]);box(xx,XX,lo,hi,z+u0,z+u1,r,name+' | '+tag,c,solid)
 def glass(n,u0,u1,lo,hi,tag):
  xx=F+I*n;face([(xx,lo,z+u0),(xx,lo,z+u1),(xx,hi,z+u1),(xx,hi,z+u0)],136,name+' | '+tag,0x8b9895,[sg,0,0])
 wall=0xb2aa9e if upper else 0xb3aa99;l=-d/2;r=d/2;top=h+.22
 # open rooms behind glazing; top board no massive fill from the lower floor
 B(w-.17,w,l,r,.23,top,233,'rear boundary plastered masonry',wall,True)
 for u in [l,r-.16]:B(.05,w,u,u+.16,.23,top,233,'proper side returns',wall,True)
 B(.04,w,l,r,.18,.27,234,'finished raised underfloor',None);B(.08,w-.10,l,r,top-.11,top,233,'ceiling joists and pale underlining',0xc4bfae)
 # A differently set back main inhabited facade, independent glazed bays and substantial scene relief.
 n=.67 if upper else .88
 B(n,n+.15,l+.13,r-.12,.24,.49,233,'low rendered base',wall,True)
 B(n,n+.15,l+.11,r-.1,2.16,2.46,233,'head of ground-floor openings',wall,True)
 for i,(u,U)in enumerate([(l+.15,l+.64),(l+.70,-.05),(.12,r-.71)]):
  if U-u<.22:continue
  for ua in [u,U-.046]:B(n-.038,n+.063,ua,ua+.046,.49,2.17,232,'solid sash jamb')
  B(n-.031,n+.09,u,U,.48,.54,234,'edge of sill');B(n-.031,n+.09,u,U,2.09,2.17,234,'sash header')
  mid=(u+U)/2;B(n-.04,n+.055,mid-.019,mid+.019,.52,2.14,232,'sash sliding meeting stile');glass(n+.024,u+.043,U-.045,.54,2.10,'real windows onto occupied room')
  B(n+.024,n+.065,u+.045,U-.045,.52,2.09,136,'windows restrict walking',0x86918f,False) if False else None
  # Gameplay collides only at the sill/glazing line, not a fictitious solid ground-floor cube.
  xx=F+I*(n+.03);C.append([xx,z+(u+U)/2,.055,U-u,2.12,.48,name+' | window plane'])
 for u in [l+.08,-.11,r-.68,r-.13]:B(n-.04,n+.14,u,u+.12,.23,2.47,232,'ground oak framing post',None,True)
 # Deep entry and bench with real door jamb; no flat patch on street wall.
 B(n+.13,n+.82,r-.68,r-.63,.23,2.20,233,'recessed porch inner wall',wall,True);B(n+.82,n+.91,r-.64,r-.12,.23,2.15,234,'family door at back of porch',None,True)
 B(-.13,n+.03,l+.1,r-.13,.18,.285,234,'raised veranda boards')
 for j in range(16):
  u=l+.08+(j+.2)*d/16
  B(-.16,n-.02,u,u+.024,.275,.293,232,'floorboard ends')
 for u in [l+.08,r-.2]:B(-.18,-.06,u,u+.135,.21,2.60,232,'covered gallery outer cypress post',None,True)
 B(-.22,-.03,l-.045,r+.03,2.43,2.63,234,'gallery structural lintel')
 B(-.40,n+.21,l-.20,r+.1,2.62,2.72,224,'sheet metal gallery roof',0x666b62)
 if upper:
  B(.04,w-.13,l+.1,r-.11,2.52,2.67,234,'upper occupied room true floor')
  B(.10,.25,l+.11,r-.1,2.67,3.17,233,'upper storey window sill',wall)
  B(.10,.25,l+.11,r-.1,4.42,top,233,'depth over upstairs louvres',wall)
  for u,U in [(l+.17,-.05),(.13,r-.20)]:
   glass(.18,u,U,3.17,4.43,'upper sliding glazing')
   for b in [u,(u+U)/2,U-.07]:B(.062,.25,b,b+.061,3.12,4.44,234,'upstairs wood stile')
  B(-.57,.03,l+.12,r-.19,2.91,3.0,218,'upper balcony narrow floor',0x959188)
  for u in [-2.63,-1.95,-1.24,-.59,0,.72,1.4,2.11,2.67]:B(-.62,-.57,u,u+.035,2.99,3.83,222,'steel balcony uprights',0x5c6562)
  B(-.64,-.565,l+.17,r-.18,3.79,3.85,222,'top balcony rail')
 else:
  B(n,n+.15,l+.12,r-.10,2.46,top,233,'lime plaster under exposed eaves',wall)
 # Distinct physical interior to be seen through side bays: loom trestle in Weaver and occupied kitchen / shelving in Tada.
 if not upper:
  B(n+1.2,n+2.38,-1.45,.61,.87,.97,232,'working textile loom frame')
  for nn in [n+1.25,n+2.28]:
   for u in [-1.4,.50]:B(nn,nn+.095,u,u+.10,.25,1.82,234,'loom timber upright')
  B(n+1.21,n+2.46,-1.37,.56,1.06,1.14,234,'loom shuttle reed');B(n+1.28,n+2.34,-1.29,.48,1.14,1.17,233,'roll of unbleached woven cloth',0xaba898)
 else:
  B(n+1.46,n+1.98,l+.31,-.27,.25,1.08,234,'real household kitchen cabinetry');B(n+1.41,n+2.02,l+.27,-.22,1.08,1.14,222,'stainless kitchen counter',0x8c9691)
  B(n+2.91,n+3.12,-1.31,1.18,1.14,1.23,234,'cupboard wall shelf');B(n+2.91,n+3.12,-1.31,1.18,1.71,1.79,234,'second kitchen shelf')
house(-18.25,-51.9,5.20,7.10,3.14,'Weaver household loom room',1,False)
house(7.45,-58.1,5.35,6.1,4.77,'Tada household court',-1,True)
(D/'sources/daylight-fronts.json').write_text(json.dumps({'geo':G,'removeObjects':sorted(rm),'removeCuts':sorted(rm),'cut':C,'materials':{},'actions':[]},ensure_ascii=False,separators=(',',':')))
print(len(G),'physically cut roof/frontage records',len(rm),'obsolete blocked parts',len(C),'bodies')
