"""Measured parcel and community passage; units metres, right-handed Y-up, both entrances on Kitahashi street.
Street release ABI is 5c + Kitahashi ready4. No camera spawn/warps, no global physics changes."""
from pathlib import Path
import json,math,numpy as np
P=Path(__file__).resolve().parent
# Two distinct garden mouths. The west one passes behind the existing wayfinding board.
route=[[12.29,23.62],[12.53,22.22],[12.46,21.34],[13.13,20.88],[13.17,19.86],[13.18,18.35],[13.18,15.22],[13.04,14.22],[12.65,12.80],[12.62,11.36],[12.61,10.23],[12.97,9.36],[14.0,8.75],[16.12,8.75],[18.02,8.75],[19.12,9.04],[20.02,10.04],[20.44,11.5],[20.45,14.59],[20.13,16.02],[20.12,17.64],[20.42,19.34],[20.92,20.30],[21.41,21.38],[21.52,23.77]]
# Most of the garden occupies a formerly unplayable back lot; trim the civil slab exactly around the rear house, not under it.
land=[[10.91,5.87],[22.74,5.87],[22.74,12.63],[20.03,13.23],[19.45,11.00],[13.67,11.00],[13.57,14.02],[11.11,14.02],[10.91,12.6]]
def build():
 objs=[];sol=[];modelids=set();acts=[]
 def o(m,x,y,z,yaw=0,s=1,name=None):
  id=('garden-'+m)if not m.startswith('nature-')else m
  if id.startswith('garden-'):modelids.add(m)
  objs.append({'model':id,'position':[round(x,4),round(y,4),round(z,4)],'yaw':round(yaw,5),'scale':s,'landmark':name or 'Kitahashi courtyard | '+m})
 def col(x,z,dx,dz,top,bot,title):sol.append([round(v,4) for v in (x,z,dx,dz,top,bot)]+[title])
 def fence(a,b,m,ny):
  x,z=a;X,Z=b;L=math.hypot(X-x,Z-z);n=math.ceil(L/1.86);yaw=-math.atan2(Z-z,X-x);l=L/n
  for i in range(n):
   t=(i+.5)/n;xx=x+(X-x)*t;zz=z+(Z-z)*t;o(m,xx,.018,zz,yaw,[round(l/1.846,4),ny,1.]);col(xx,zz,abs(math.cos(yaw))*l+.085,abs(math.sin(yaw))*l+.085,.018+ny*(1.81 if m=='bamboo-screen'else 1.04),.018,'Community flower plot | physical tied bamboo edge')
 o('summer-wisteria',16.11,.052,8.75,0,1,'藤棚 | authentic summer Wisteria floribunda, shade grown onto licensed trellis')
 o('climbing-ivy',13.716,.065,17.82,-math.pi/2,[.95,.91,.34],'Climbing ivy at the western alley, leaves kept outside the swept player.')
 o('climbing-ivy',17.8,.052,11.09,math.pi,[1.12,1.13,.91],'Photographed climbing ivy up the back plaster wall')
 o('nature-potted-broadleaf',11.06,.063,20.85,1.88,.81,'Flower shop veranda | terracotta beside the open entrance')
 o('nature-potted-grass',11.32,.065,21.04,-.48,.72,'Flower shop | a small August street herb pot')
 o('ground',0,0,0);fence((10.92,5.87),(17.2,5.87),'bamboo-screen',.89);fence((17.2,5.87),(22.72,5.87),'bamboo-lattice',1.03)
 fence((22.72,5.87),(22.72,12.61),'bamboo-screen',.86);fence((10.92,5.87),(10.92,12.71),'bamboo-lattice',.96)
 fence((10.92,12.71),(11.12,14.0),'bamboo-lattice',.85)
 # Reserve the actual passage around the measured tobacco shop, not the whole bounding lot.
 o('pergola',16.11,.053,8.75,0,[.70,.93,.72],'町内の休憩棚 | actual slatted shade house and two benches')
 # Exact AABBs of the supplier's six fluted supports and four distinct, individually accessible seat banks (not a rectangular pergola barrier).
 for x in [16.11-2.40*.70,16.11,16.11+2.40*.70]:
  for z in [8.75-1.35*.72,8.75+1.35*.72]:col(x,z,.24*.70,.24*.72,2.285,.053,'休憩棚 | fluted physical support')
 for x in [16.11-1.20*.70,16.11+1.20*.70]:
  for z in [8.75-.85*.72,8.75+.85*.72]:col(x,z,1.80*.70,.410*.72,.444,.053,'休憩棚 | solid slatted seat bank')
 o('slatted-bench',21.84,.048,8.12,-math.pi/2,.83,'Facing the summer herb garden')
 col(21.84,8.12,.53,1.48,.72,.04,'Community courtyard | bench')
 o('stone-basin',18.73,.048,6.61,-.32,.88,'Old machiya stone washing basin, turned into a small water garden')
 col(18.73,6.61,1.13,.83,.625,.047,'Community courtyard | actual cistern')
 o('street-board',11.80,.025,20.74,.23,.63,'花みち入口 | community garden wayfinding');col(11.80,20.74,.59,.14,1.26,.025,'Community garden | street sign')
 o('street-board',20.97,.052,10.54,-1.58,.82,'北橋花壇 | actual neighbourhood notice');col(20.97,10.54,.17,.756,1.68,.052,'Community garden | notice board')
 o('notice-outside',11.80,.025,20.74,.23,.63,'Framed 2004 garden directions')
 o('notice-inside',20.97,.052,10.54,-1.58,.82,'August handwritten watering rota')
 acts.extend([{'action':'read','label':'Прочесть указатель в цветочный двор','text':'Двор Кита-хаси открыт до заката. Проход между домами ведёт к бамбуковой ограде и скамейкам; через вторую калитку можно вернуться на торговую улицу.','range':1.30,'pos':[11.97,.93,21.06],'front':[.11,0,1]},
 {'action':'read','label':'Посмотреть расписание полива','text':'На августовском листке: «Вторник: семья Мори. Среда: Ито. Подсолнухи у ворот поливаем после четырёх». Внизу кто-то приписал карандашом: «Скамейки в тени, отдыхайте».','range':1.40,'pos':[20.70,1.15,10.54],'front':[-1,0,0]}])
 # Quiet plant composition: a single maple and a layered cherry shade the bench; paths and seated knees have clear space.
 o('nature-momiji-court',12.03,.036,7.10,2.40,[.59,.77,.66],'Community garden western maple');col(12.03,7.10,.215,.215,2.1,.035,'Community garden maple | root')
 # Moved tree, existing source solar, stock no duplication; moved former v2 keyaki trunk/collider as well.
 moves=[
 {'label':'South east garden | mature asymmetrical keyaki over fence','to':[21.05,.035,6.95],'old':[16.55,.014,31.18],'collider':'South east garden | mature asymmetrical keyaki over fence root physical contact'},
 {'label':'Kosen low aoki boundary group 26','to':[20.81,.041,6.56]}, {'label':'Kosen low aoki boundary group 27','to':[21.81,.033,6.62]}, {'label':'Kosen low aoki boundary group 28','to':[19.59,.040,6.23]}, {'label':'Kosen yatsude shade plant 16','to':[12.18,.039,6.68]}, {'label':'Kosen yatsude shade plant 17','to':[11.55,.033,7.47]}, {'label':'Shophouse doorstep planted border 4','to':[41.20,.035,26.98]}]
 # Shift orchard bed away from the publicly opened eastern passage, but keep a canopy above the market entry.
 X,Z=.32,-2.86
 for name in ['Pocket orchard by the lane entrance, old cherry','Orchard | source soil and granite edging']+[f'Orchard planted border {i}' for i in [0,1,2,3,4,5,6,7]]:
  moves.append({'label':name,'dx':X,'dz':Z,'optional': 'border' in name,**({'collider':name+' | trunk only'} if name.startswith('Pocket') else {})})
 for i,(x,z,s,yaw) in enumerate([(11.42,8.06,.62,.65),(11.79,8.25,.49,1.62),(11.73,7.84,.78,-.7),(20.65,6.72,.76,2.46),(19.61,6.63,.69,.2),(20.11,6.26,.3,1.11),(21.94,10.91,.54,.97),(21.78,11.45,.60,1.89),(12.02,13.04,.41,-1.26),(11.85,12.68,.39,-.2)]):
  o(['nature-stone-round','nature-stone-flat'][i%2],x,.008,z,yaw,s,'Grounded basalt garden edging '+str(i))
 for i,(x,z) in enumerate([(11.31,9.09),(11.66,10.04),(11.49,10.96),(12,6.44),(12.11,6.97),(13.35,6.27),(14.64,6.35),(16.41,6.42),(18.09,6.66),(20.23,7.06),(21.43,6.47),(22.11,10.82),(21.0,11.73),(22,9.71),(20.98,12.07),(12.0,13.56),(11.72,12.3),(13.32,10.51)]):
  o(['nature-ladyfern','nature-bracken','nature-hosta','nature-shrub','nature-broadplantain','nature-turf'][i%6],x,.048,z,1.718*i,.53+(i%5)*.075,'Garden understory '+str(i))
 for i,(x,z) in enumerate([(14.07,6.37),(14.20,6.61),(14.63,6.39),(14.79,6.66),(15.20,6.47),(15.49,6.62),(17.50,6.59),(18.14,6.32),(21.51,11.33),(21.36,11.77),(21.89,11.46)]):
  m='nature-sunflower'if i in [1,4,8] else 'nature-echinacea';o(m,x,.064,z,-.1+1.63*i,.66+(i%4)*.08,'Families’ summer flowers '+str(i))
 extra=[]
 for a,b in zip(route,route[1:]):
  a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a)
  for t in np.arange(0,1,.50/max(.01,L)):
   x,z=a*(1-t)+b*t;r=.57 if z>15.0 else (.88 if z>11 else 1.3);extra.append([round(float(x),3),round(float(z),3),r])
 extra.extend([[16.1,8.74,1.22],[20.45,8.44,1.45],[20.55,10.38,1.13],[18.8,7.22,1.0],[12.86,7.73,1.1]])
 return {'models':[{'id':'garden-'+m,'url':'courtyard/'+m+'.glb'}for m in sorted(modelids)],'instances':objs,'solids':sol,'extraWalk':extra,'moves':moves,'actions':acts,'route':route,'gardenExtent':land}
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False,indent=2))
