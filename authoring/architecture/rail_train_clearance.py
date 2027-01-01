"""Aki4 rail protection: re-cut original workshop and house soffits + attached gutter relative to existing column seats. Aki3b unchanged. No shifting the track or houses."""
from pathlib import Path
import json,hashlib,os
import rail_court as R
from build_street import box,rail,roof
D=Path(__file__).resolve().parent
def go():
 base=json.load(open(D/'rail-court-v2.json'));matches=('rain hood under gable','annex roof well below eaves','lived-in gutter')
 def relevant(n):return n.startswith('Kosen west | Morita timber family house | ') and any(w in n for w in matches)
 base['geo']=[g for g in base['geo']if not relevant(g[3])]
 R.S.G.clear();R.S.cut.clear();R.lot('Kosen west | Morita timber family house',-7.40,-31.47)
 # Local façade +v points away from railway. Nearest allowed projection z=-31.620 means v>=.150;
 # original front structural posts extend from v=.080 to .192. Bearing on the back of these posts is maintained
 # by setting the true timber blocking/ledger INSIDE the hard-clearance line, not just moving an unconnected canopy.
 roof('rain hood under gable',-3.18,1.11,.230,1.390,2.59,.24,149,.76)
 roof('annex roof well below eaves',.92,3.26,.225,4.48,2.67,.14,156,.69)
 for u in [1.05,3.00]:box('annex canopy tied vertical post seat',u,.164,2.617,u+.106,.327,2.676,131)
 box('annex anchored eave purlin',1.004,.181,2.554,3.153,.286,2.665,131)
 # Works around the exterior of the existing right-hand annex wall. The lower leader is no longer hanging outside a wall.
 nm='lived-in gutter'
 rail(nm+' eaves half-round',(1.020,.22,2.627),(3.110,.22,2.627),.037,138)
 rail(nm+' spigot',(3.014,.22,2.625),(3.014,.22,2.526),.028,138)
 rail(nm+' swept return',(3.014,.22,2.526),(3.014,.303,2.393),.029,138)
 rail(nm+' leader',(3.014,.303,2.393),(3.014,.303,.245),.026,138)
 for h in [.5,1.55,2.22]:box(nm+' standoff riveted to sidewall',3.003,.270,h-.018,3.065,.348,h+.018,135)
 new=R.S.G;base['geo']+=new
 reach=max(p[2] for g in new for p in g[0]);assert reach<=-31.62,(reach,'roof on rolling stock side')
 # Worst conservative train box enlarged from exact rounded-car side profile covers all heights:
 # rail centre -29.95, 1.4025 max half width. This strict W-side projection includes pantograph, overstates reach.
 off=-29.95-1.402501-reach
 assert off>.267,off
 base['clearanceQA']={'baseline':'rail-court-v2.json','provenance':'train/qa/swept-clearance.json, full 17.4m body and current collector','maxTrainHalfWidthMetres':1.402501,'axisZ':-29.95,'allowedRoofMaximumZ':-31.62,'realClosestAddedZ':round(reach,5),'minimumClearanceFromConservativeCarPrismMetres':round(off,5),'railUnchanged':True,'oldPostsAndWallsUnchanged':True,'otherSystemsNotCertified':['R17 leaves','Utility 2 service drop','base terrain; these require independent train/route checks.']}
 p=D/'rail-court-v3.json';p.write_text(json.dumps(base,separators=(',',':'),ensure_ascii=False));print(len(base['geo']),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),base['clearanceQA'])
if __name__=='__main__':go()
