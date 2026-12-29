"""End of the control street: an actual T-junction and courtyard across it. Y-up metres, no backdrop planes."""
from pathlib import Path
import math,numpy as np,json
Q=[];C=[];COL={
 217:(0x454646,'dry junction surface','clean_asphalt'),
 218:(0x898477,'warm ground concrete','concrete_floor_02'),
 219:(0xb4a995,'rough lime plaster','beige_wall_001'),
 220:(0x554b39,'weathered timber frames','japanese_wooden_wall'),
 221:(0x42483f,'grey ceramic tile clay','grey_roof_tiles'),
 222:(0x696958,'zinc',''),223:(0x536969,'blue grey recessed window glass',''),224:(0x676c51,'old green veranda zinc',''),
 225:(0x56513d,'garden soil','brown_mud_03')}
M={i:{'name':n,'texture':t,'color':c}for i,(c,n,t)in COL.items()};M[223].update(transmission=.86,roughness=.12)
def quad(a,r,name):
 a=np.array(a,float);n=np.cross(a[1]-a[0],a[2]-a[0]);ln=np.linalg.norm(n)
 if ln<1e-8:return
 n/=ln;up=int(np.argmax(abs(n)));uv=[[p[0]/2,-p[2]/2]if up==1 else [p[0 if up==2 else 2]/1.75,-p[1]/1.75]for p in a]
 Q.append([a.round(5).tolist(),n.round(5).tolist(),COL[r][0],name,uv,r])
def box(x,y,z,w,h,d,r,n,coll=False):
 pts=[(x+i*w/2,y+j*h/2,z+k*d/2)for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
 for ids in [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]:quad([pts[i]for i in ids],r,n)
 if coll:C.append([x,z,w,d,y+h/2,y-h/2,n])
def roof(x,z,w,d,base,peak,r,n):
 x0=x-w/2;x1=x+w/2;z0=z-d/2;z1=z+d/2
 # continuous real eaves, tile strips, shadow boards, hipped end planes, rounded crest approximated with eight lengths.
 y=base;e=.13;ip=min(1.07,d/3);A=[x0,y,z0];B=[x1,y,z0];D=[x0,y,z1];E=[x1,y,z1];U=[x0+ip,peak,z];V=[x1-ip,peak,z]
 for coords in [[A,U,V,B],[D,E,V,U],[A,D,U,U],[B,V,E,E]]:quad(coords,r,n+' hip roof slopes')
 for zz in [z0,z1]:box(x,base-.065,zz,w,.13,.14,220,n+' weathered eave fascia')
 for xx in [x0,x1]:box(xx,base-.065,z,.14,.13,d,220,n+' return fascia')
 for si in (-1,1):
  for j in range(1,11):
   t=j/11;zz=z+si*(d/2)*(1-t);yy=y+(peak-y)*t+.018;ww=w-2*ip*t;box(x,yy,zz,ww,.033,.053,221,n+' real ceramic course')
 # physical ridge cap, not painted line
 box(x,peak+.025,z,w-ip*2,.12,.19,221,n+' ridge cap')
 for j in range(0,12):
  t=j/11;box(x0+ip+(w-2*ip)*t,peak+.073,z,.076,.042,.205,221,n+' cap collar')
def pane(x,y,z,w,h,n):
 # deeply set sash, interior curtain and real separate glass plane.
 box(x,y,z+.105,w,h,.038,220,n+' inner recess')
 box(x,y,z+.045,w*.91,h*.90,.018,223,n+' dielectric')
 for xx in [x-w/2,x+w/2,x]:
  box(xx,y,z-.01,.055,h+.08,.09,220,n+' joinery mullion')
 for yy in [y-h/2,y+h/2]:box(x,yy,z-.012,w+.085,.057,.11,220,n+' timber sill')
def house(x,z,w,d,h1,h2,n):
 # Ground floor exposed exterior walls are physically cut around front windows and entrance.
 zfront=z-d/2;box(x,.10,z,w+.23,.20,d+.2,218,n+' mineral foundation',True)
 box(x,h1/2+.14,z+d/2,w,h1,.18,219,n+' back wall',True)
 for side in (-1,1):box(x+side*(w/2-.07),h1/2+.14,z,.14,h1,d,219,n+' plaster return',True)
 box(x,h1-.24,zfront,w,.53,.16,219,n+' structural header');box(x,.47,zfront,w,.53,.17,220,n+' wooden sill belt')
 seg=w/3
 for i in range(3):
  cx=x-w/2+seg*(i+.5);pane(cx,1.53,zfront,seg-.23,1.25,n+' downstairs bay')
 for i in range(4):box(x-w/2+i*seg,1.5,zfront,.12,2.65,.17,220,n+' exposed structural posts',True)
 wz=w*.80;dz=d*.81;ux=x+w*.045;uz=z+.16
 roof(x,z,w+1.12,d+1.,h1+.09,h1+.58,221,n+' lower wraparound')
 box(ux,h1+h2/2+.12,uz,wz,h2,dz,219,n+' upper envelope')
 front=uz-dz/2-.105
 for i in range(3):pane(ux-wz*.31+i*wz*.31,h1+h2*.52,front,wz*.255,.91,n+' upper shoji bay')
 roof(ux,uz,wz+.84,dz+.78,h1+h2+.20,h1+h2+1.25,221,n+' tiled main roof')
 # Two discretely recessed outdoor air vents, plinth drainage and porch wing.
 box(ux+wz*.32,h1+h2*.55,front-.16,.48,.22,.19,222,n+' galvanised upper vent')
 box(x,2.16,zfront-.56,w*.62,.11,1.22,224,n+' sheltered entry zinc awning')
 for xx in [x-w*.24,x+w*.24]:box(xx,1.09,zfront-1.03,.078,2.15,.074,220,n+' porch column')
# Narrow east–west street under foot, bounded by an architectural T junction. No hole at the start, no floating facade shells.
def rect(x0,x1,z0,z1,y,r,n):quad([(x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0)],r,n)
rect(-25,23.5,21.82,26.08,-.012,217,'Southbound lane turns east and west')
for sign,z in [(-1,21.81),(1,26.10)]:
 for i in range(-25,24):
  if sign<0 and -4<=i<=3:continue
  box(i+.49,.035,z,.978,.071,.25,218,'Junction fitted kerbstone',False)
rect(-25,23.5,26.23,44,-.04,225,'Japanese courtyard ground across T crossing')
house(-1.8,33.3,8.4,6.3,2.88,2.065,'Mizunoki two-storey compound')
# Adjacent low roof steps differ in profile and scale, real garden edge not billboard.
house(11.4,34.5,6.3,5.1,2.62,1.68,'South east lane house')
for x,z,w,h in [(-8.4,28.4,4.1,1.37),(4.11,28.16,3.68,1.06),(16.7,28.63,3.9,1.40)]:
 box(x,.12,z,w,.24,.26,218,'rough boundary stone strip',True)
 for j in range(math.ceil(w/.136)):
  xx=x-w/2+.07+j*.136;box(xx,h/2+.16,z,.117,h,.061,220,'cedar overlapping privacy boards')
 box(x,h+.16,z,w+.12,.085,.112,222,'folded zinc coping')
 for xx in [x-w/2,x,x+w/2]:box(xx,h/2+.1,z+.08,.10,h,.13,220,'garden fence timber post',True)
P=Path(__file__).resolve().parents[1]/'sources/southturn.json';P.write_text(json.dumps({'geo':Q,'cut':C,'materials':M,'removeObjects':[]},separators=(',',':')));print(len(Q),'junction faces')
