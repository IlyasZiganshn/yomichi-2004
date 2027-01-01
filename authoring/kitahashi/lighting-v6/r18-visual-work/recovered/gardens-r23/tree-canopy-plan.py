import json,numpy as np,math,struct,gzip,pathlib
from pathlib import Path
# Source GLB with exact node transforms.
exec(Path('south-r18/audit_full.py').read_text().split('def trs(')[1].split('models={')[0].join(['def trs(', '']))
r=json.load(open('gardens-r23/tree-plan.json'));p=json.load(open('r22-south/imports/placements.json'));M={q['id']:q for q in p['models']}
s=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);T=np.array(s[:,:9]).reshape(-1,3,3);mn=T.min(1);mx=T.max(1)
R=np.concatenate([glb(Path('perimeter-r22/residential-parcel-edges.glb.gz')),glb(Path('garden-r21/west-private-frontage.glb.gz')),glb(Path('south-r20/junction8-street-links.glb.gz'))]);rmin=R.min(1);rmax=R.max(1)
out=[]
for model,scale in [('nature-v6-kuro-matsu-authentic',.61),('nature-v6-open-green-beech',.59)]:
 G=glb(Path('r22-south/imports')/M[model]['url'].split('?')[0]);allp=G.reshape(-1,3);c=[]
 for q in r['candidates']:
  x,y,z=q['position'];v=q['normalOut'];yaw0=math.atan2(v[0],v[1])
  for t in [0,math.pi/2,math.pi,math.pi*1.5]:
   yaw=yaw0+t;mat=trs(q['position'],[0,math.sin(yaw/2),0,math.cos(yaw/2)],scale);P=allp@mat[:3,:3].T+mat[:3,3];l=P.min(0);h=P.max(0);l[1]=y+.08
   # Count actual nearby source geometry in canopy volume; rank clear lots.
   old=int(((mn<=h)&(mx>=l)).all(1).sum());new=int(((rmin<=h)&(rmax>=l)).all(1).sum())
   c.append(dict(q,model=model,scale=scale,yaw=round(yaw,5),sourceBroadAboveRoot=old,newGeometryBroad=new,canopyBounds=[l.tolist(),h.tolist()]))
 c.sort(key=lambda q:(q['newGeometryBroad']+q['sourceBroadAboveRoot'], -q['score']))
 print(model,[(q['position'],q['sourceBroadAboveRoot'],q['newGeometryBroad'])for q in c[:10]])
 out.append({'model':model,'candidates':c[:18]})
chosen=[]
for group in out:
 q=next((q for q in group['candidates']if all(math.dist(q['position'][::2],x['position'][::2])>10 for x in chosen)),None)
 if q:chosen.append(q)
Path('gardens-r23/tree-canopy-plan.json').write_text(json.dumps({'sites':chosen,'ranked':out,'scope':'broad-phase actual canopy source clearance; exact intersections still mandatory'},indent=2));print('chosen',[(q['model'],q['position'],q['sourceBroadAboveRoot'],q['newGeometryBroad'])for q in chosen])
