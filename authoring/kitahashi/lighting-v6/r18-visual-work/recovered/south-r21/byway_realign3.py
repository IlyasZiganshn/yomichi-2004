from pathlib import Path
import json
# Load exactly the old source raster and physical clearance A* functions.
exec(Path('south-r18/route_design.py').read_text().split('links=[')[0])
a=[-29.25,18.5];b=[-41.275,19.175]
for c in [1.45,1.25,1.05,.85]:
 q=route(a,b,c,[-47,10,-28,24],False)
 print('clearance',c, None if q is None else (q['lengthM'],q['minSampledClearanceM'],q['worldPoints']))
 if q:
  Path('south-r20/byway-realign3.json').write_text(json.dumps({'source':'Actual western byway centre intersects visible horizon-west model between x~-34.5 and -42, loop endpoint shifted to clear source location. This source-backed realignment is candidate; must model actual road and lot edges, audit joins and source faces.','route':q},indent=2))
  break
