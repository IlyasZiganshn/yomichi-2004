"""Private frontage only, derived from physical source and route clearance."""
import numpy as np,json,math
from pathlib import Path
exec(Path('south-r20/grade_junction3.py').read_text().split('def densify')[0])
# Frontages behind the old pavement terminating in visible horizon houses:
# west lot uses a closed wood gate flanked by short cedar boards with a
# low concrete foundation, avoiding the new bypass entirely.
p=json.load(open('south-r18/loop-design.json'))['routes']['western residential loop close']['worldPoints'][:-1]
q=json.load(open('south-r20/byway-realign3.json'))['route']['worldPoints'][::-1]
p=np.array([*p,*q[1:],[-27.4,18.2],[-26,18.2]])
# Only the actual north side of the new lane, with existing private house
# entrance/forecourt clearly separated. No fence in an active public lane.
segments=[{'name':'west private frontage cedar screen and double gate','a':[-39.75,17.65],'b':[-34.55,17.65],'height':1.38,'halfThickness':.065}]
results=[]
for s in segments:
 aa,bb=np.array(s['a']),np.array(s['b']);points=np.linspace(aa,bb,math.ceil(np.linalg.norm(bb-aa)/.1)+1);mincl=100;minroad=100;ground=[]
 for Q in points:
  c=clearance(Q);y,o=height(*Q);mincl=min(c,mincl)
  ds=[]
  for a,b in zip(p,p[1:]):
   d=b-a;t=np.clip((Q-a)@d/(d@d),0,1);ds.append(np.linalg.norm(Q-a-t*d))
  minroad=min(minroad,min(ds));ground.append([*Q.tolist(),y,str(o)])
 s.update({'minSourceObstacleClearanceM':mincl,'minPlannedRouteCenterlineM':minroad,'sourceGroundSamples':ground})
 assert mincl>.35 and minroad>1.4 and all(z[2] is not None for z in ground)
 results.append(s)
print([(s['name'],s['minSourceObstacleClearanceM'],s['minPlannedRouteCenterlineM'],min(q[2]for q in s['sourceGroundSamples']),max(q[2]for q in s['sourceGroundSamples']))for s in results])
Path('garden-r21/frontage-plan.json').write_text(json.dumps({'status':'offline proposal; exact full source crossing and newer grade route geometry validation required before any collider or release','references':['https://www.city.kyoto.lg.jp/sogo/page/0000013986.html (2007 historical townscape guidance recommends roofed gates and garden walls/hedges in setbacks)','https://kyoto-bunkaisan.city.kyoto.lg.jp/kyotoisan/nintei-theme/kyoumachiya.html (house culture including prewar front gardens, private roji and public through-roji)'],'segments':results},indent=2))
