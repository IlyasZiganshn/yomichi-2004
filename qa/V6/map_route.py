"""Build an actual-map ordinary walking route and verify it statically before browser.
Named public rooms, both north arc directions, both garden entrances, all 16 E sites,
historic gate/east trade area, crossing. Upper-only non-level rooms explicitly excluded."""
import json,argparse,math,sys,hashlib
from pathlib import Path
from walk_nav import Navigator
P=argparse.ArgumentParser();P.add_argument('world',type=Path);P.add_argument('garden',type=Path);P.add_argument('out',type=Path);a=P.parse_args();w=json.load(open(a.world));g=json.load(open(a.garden));start=(-.28,14.15);N=Navigator(w,margin=.24,step=.12,crossing_path=a.world.parent/'crossing.js')
# Main northern loop, true rooms, old main street, then trade alley and courtyard.
# A goal must be reachable by ordinary collision at level ground; if the exact
# authored viewpoint falls inside a displayed prop, choose nearest actual eye and report.
rows=[
 ('Aki old entrance',[-.28,14.15],0),('Old Hoshino studio approach',[0,8.48],math.pi/2),('Aki west residential frontage',[-1.5,5.8],-math.pi/2),
 ('Old street laundry / ramen',[0,-5],math.pi/2),('Northern alley',[0,-20.3],math.pi),('Crossing southern gate',[0,-26.30],0),('Crossing northern gate',[0,-33.5],math.pi),
 ('Kosen workshop approach',[5.8,-33.2],math.pi/2),('North east approach',[0,-38.9],0),('East residential bend',[3.05,-41.05],0),('East lane middle',[3.45,-46.5],math.pi/2),('East neck',[2.15,-51.3],0),
 ('Tada porch',[4.94,-58.61],math.pi/2),('Tada kitchen',[6.79,-57.96],math.pi/2),('Tada porch return',[4.94,-58.61],math.pi),('North fruit front',[-1.15,-61.8],0),('Komatsu open shop',[-2.02,-65.9],0),('Komatsu stock room',[-4.26,-69.45],0),('Komatsu return',[-1.15,-61.8],math.pi),
 ('North market turn',[-8.1,-62.5],math.pi/2),('Northern west lane',[-12.95,-60],-math.pi/2),('Moriyama pump apron',[-15.35,-60.94],-math.pi/2),('Moriyama service room',[-16.10,-60.95],-math.pi/2),('Moriyama bench bay',[-19.08,-59.425],-math.pi/2),('Moriyama door return',[-15.35,-60.94],math.pi/2),
 ('West north lane',[-12.7,-59],0),('Weaver engawa',[-15.92,-51.55],-math.pi/2),('Weaver loom room',[-17.46,-52.16],-math.pi/2),('Weaver recess',[-18.59,-50.07],-math.pi/2),('Weaver porch return',[-15.92,-51.55],math.pi/2),
 ('North west bend',[-12.5,-44],math.pi),('West rail approach',[-11.48,-39.67],math.pi/2),('North rail forecourt',[-6.5,-39.08],math.pi/2),('Crossing north return',[0,-33.2],math.pi),('Crossing south return',[0,-25.7],math.pi),
 ('Aki mixed street',[0,0],math.pi),('Hoshino studio door',[4.47,8.48],0),('Hoshino actual public counter',[4.47,6.33],0),('Hoshino exit',[4.47,8.48],math.pi),('Main Aki south junction',[0,23.95],math.pi/2),('Trade market spawn',[10.6,23.95],math.pi/2),('Kitahashi gate map',[13.6,23.05],0),
]
# 25 real garden checkpoints and all physical entrances (route authoring).
garden=g['route']
rows.extend((f'Flower garden authored route {i+1:02d}',p,None) for i,p in enumerate(garden))
rows.extend([('East market front',[18,23.95],math.pi/2),('Green public phone booth',[25.45,22.18],0),('Trading alley centre',[31.48,23.95],math.pi/2),('Second street shop',[39.4,24.1],math.pi/2),('Trading alley snack machines',[43.1,23.95],math.pi/2),('Merchant alley door',[56.19,18.81],0),('Merchant actual tatami interior',[57.16,18.55],0),('Merchant exit',[56.19,18.81],math.pi),('East trail endpoint',[61.40,23.95],-math.pi/2),('Trade alley reverse',[54,23.95],-math.pi/2),('Return central lane',[12,23.95],-math.pi/2)])
report={'world':'actual source '+str(a.world),'worldSha256':hashlib.sha256(a.world.read_bytes()).hexdigest(),'ordinaryStart':start,'permanentCrossingCollisionReceipt':N.crossingReceipt,'route':[],'blockedGoals':[],'actionReachability':[],'nonpublicDiagnosticRooms':[],'upperDiagnosticOnly':[s for s in w['captureSites']if s['position'][1]>2.0]}
PRIVATE={'Tada kitchen':'actual private family room behind entrance; public verandah remains walkable','Komatsu stock room':'staff-only receiving room behind public sales counter','Weaver loom room':'private historic family loom room behind real entry','Weaver recess':'private domestic timber recess, viewed from engawa/window'}
cur=start;total=0
for label,p,y in rows:
 if label in PRIVATE:
  report['nonpublicDiagnosticRooms'].append({'label':label,'probe':p,'status':'intentionally nonpublic diagnostic/capture viewpoint','geometryOwnerConfirmation':PRIVATE[label]});continue
 p=list(map(float,p))
 try:
  q,dev=N.closest_reachable(p,cur,max_dist=.82)
  # Exact goal if actually walkable and connects at the planner's margin; otherwise physical neighbour.
  if N.free(*p):q=p;dev=0
  route=N.route(cur,q);length=sum(math.dist(x,z)for x,z in zip([cur]+route[:-1],route));total+=length
  report['route'].append({'label':label,'requested':p,'walkGoal':q,'offsetM':dev,'heading':y,'waypoints':route,'plannedWalkMeters':length});cur=q
 except Exception as e:report['blockedGoals'].append({'label':label,'requested':p,'error':str(e)})
for x in w['actions']:
 p=[x['pos'][0],x['pos'][2]]
 try:
  q,d=N.closest_reachable(p,start,max_dist=x.get('range',1.7)-.12);N.route(start,q);report['actionReachability'].append({'label':x['label'],'target':p,'reachable':True,'eye':q,'distanceM':d,'allowedRangeM':x.get('range',1.7)})
 except Exception as e:report['actionReachability'].append({'label':x['label'],'target':p,'reachable':False,'error':str(e)})
report['plannedRouteMeters']=total;report['staticallyConnected']=not report['blockedGoals']and all(x['reachable']for x in report['actionReachability']);a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2));print('goals',len(report['route']),'blocked',report['blockedGoals'],'actions',sum(x['reachable']for x in report['actionReachability']),'/',len(w['actions']),'meters',total)
