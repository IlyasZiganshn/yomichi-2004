"""Replace five erroneous solid-from-ground upper floor slabs with genuine suspended construction.
No adjustments to the height or horizontal extent of their walk finishes, no edits to published input source packets."""
from pathlib import Path
import json,hashlib
import numpy as np
D=Path(__file__).resolve().parent
assemblies={'W2 Kikuya ramen | upstairs quarters floor':('street.json',.145),'W1 Imai house | setback upstairs floor':('street.json',.136),'Kosen west | Morita timber family house | upper tansu room floor':('rail-court-v3.json',.154),'Kosen rear | veranda apartments | upstairs dwelling floor':('rail-court-v3.json',.18),'W3 Arakawa | domestic garden loggia | second storey family room floor':('occupied-court.json',.177)}
def build():
 geo=[];stats={};srcfiles={};materials={}
 for name,(file,thick) in assemblies.items():
  if file not in srcfiles:srcfiles[file]=json.load(open(D/file))
  src=srcfiles[file];fs=[q for q in src['geo']if q[3]==name];assert len(fs)==6,(name,len(fs));points=np.asarray([q[0]for q in fs]).reshape(-1,3);lo=points.min(0);hi=points.max(0);bottom=float(hi[1]-thick)
  assert lo[1]<.10 and hi[1]>2.7
  for pp,n,c,_,uv,r in fs:
   new=[];t=[];span=float(src['materials'][str(r)]['metresPerRepeat']);materials[r]=src['materials'][str(r)]
   for (x,y,z),(u,v) in zip(pp,uv):
    Y=y if abs(y-hi[1])<.001 else bottom
    new.append([x,round(Y,5),z]);t.append([u,round(v+(Y-y)/span,5) if abs(n[1])<.1 else v])
   geo.append([new,n,c,name+'; true suspended assembly',t,r])
  stats[name]={'oldBottom':float(lo[1]),'oldTop':float(hi[1]),'newBottom':round(bottom,4),'newTop':float(hi[1]),'thicknessM':thick,'clearedLowerRoomVolumeM3':round((hi[0]-lo[0])*(hi[2]-lo[2])*(bottom-lo[1]),3)}
 out={'schema':'post-order physical upper floor correction','geo':geo,'removeObjects':list(assemblies),'materials':materials,'cut':[],'qa':stats,'applyAfter':['street','rail-court','occupied-court'],'note':'Each shell retains physical upper finish and true edge thickness; replaced oversized closed interior slabs, not fake transparent surfaces.'}
 p=D/'upper-floor-fix.json';p.write_text(json.dumps(out,separators=(',',':'),ensure_ascii=False));print(p.name,len(geo),hashlib.sha256(p.read_bytes()).hexdigest(),sum(x['clearedLowerRoomVolumeM3'] for x in stats.values()))
if __name__=='__main__':build()
