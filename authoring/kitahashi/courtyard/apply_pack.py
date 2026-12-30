"""Seal optional garden patch into an assembled DIST, before district/sun/manifest bakes.
python apply_pack.py DIST PACKDIR; run once per fresh build. Requires Kitahashi nature v3/ready4 geometry. No source archive or upstream network traffic at runtime."""
from pathlib import Path
import json,shutil,sys,math,hashlib
def get(f):return json.loads(f.read_text())
def put(f,x):f.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
def apply(d,p):
 d,p=map(Path,(d,p));a=get(p/'courtyard.json');W=get(d/'world.json');I=d/'imports';L=get(I/'placements.json')
 assert not any(i['id'].startswith('garden-') for i in L['models']),'Garden already applied; use clean input'
 for m in a['moves']:
  mm=[i for i in L['instances']if i.get('landmark')==m['label']]
  if not mm and m.get('optional'):continue
  assert len(mm)==1,(m['label'],len(mm))
  i=mm[0];x,y,z=i['position'];target=m.get('to')or[round(x+m['dx'],4),y,round(z+m['dz'],4)]
  if 'old' in m:assert math.hypot(x-m['old'][0],z-m['old'][2])<.01,'Unexpected baseline for relocated tree'
  i['position']=target
  if 'collider' in m:
   co=[s for s in W['solids']if s[6]==m['collider']];assert len(co)==1,m['collider'];s=co[0];s[0]=target[0];s[1]=target[2];s[4]=round(s[4]+target[1]-y,4);s[5]=round(s[5]+target[1]-y,4)
 L['models']+=a['models'];L['instances']+=a['instances'];W['extraWalk']+=a['extraWalk'];W['solids']+=a['solids'];W['actions']+=a['actions'];W['courtyard']={'routeMeters':get(p/'footprint-metrics.json')['loopStreetToStreetMeters'],'twoEntrances':True}
 # Place scene-capture probes in the actual walkable volume (not simply inside the parcel AABB).
 sites=[{'position':[13.18,1.53,17.74],'label':'Garden | narrow western florist alley'}, {'position':[12.66,1.53,11.31],'label':'Garden | shade at western maple'}, {'position':[16.11,1.54,8.75],'label':'Garden | underneath the living wisteria trellis'}, {'position':[20.43,1.53,12.11],'label':'Garden | eastern return and cherry shade'}]
 W.setdefault('captureSites',[]).extend(sites);W['courtyard'].update({'captureSites':len(sites),'solidBodies':len(a['solids']),'actions':len(a['actions']),'placementsAdded':len(a['instances'])})
 district=W.get('district')
 if district is not None:
  district.update({'onlineModelTypes':len(L['models']),'placements':len(L['instances']),'newActions':int(district.get('newActions',0))+len(a['actions'])})
 for m in a['models']:
  q=I/m['url'];q.parent.mkdir(exist_ok=True);shutil.copyfile(p/'assets'/m['url'],q)
 (I/'credits').mkdir(exist_ok=True)
 for f in (p/'credits').glob('*'):shutil.copyfile(f,I/'credits'/f.name)
 # Existing six licensed gravel footsteps now play on the physically modelled aggregate. Restrict this to routed substrate; no synthetic recording.
 ctr=get(p/'contact-samples.json')
 # Four samples per metre max, cheap nearest-segment test; broad-phase only in the courtyard bounds.
 sample=ctr[::3]+[ctr[-1]]
 code='const p='+json.dumps(sample,separators=(',',':'))+', poly='+json.dumps(a['gardenExtent'],separators=(',',':'))+""";
export function gardenGround(x,z){if(x<10.5||x>23||z<5.5||z>21.7)return false;let inPoly=false;for(let i=0,j=poly.length-1;i<poly.length;j=i++){let [xi,zi]=poly[i],[xj,zj]=poly[j];if((zi>z)!=(zj>z)&&x<(xj-xi)*(z-zi)/(zj-zi)+xi)inPoly=!inPoly;}if(inPoly)return true;for(let k=1;k<p.length;k++){let [a,b,r]=p[k-1],[c,d,s]=p[k],u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(z-b)*v)/(u*u+v*v||1))),rad=(r+(s-r)*t);if((x-a-u*t)**2+(z-b-v*t)**2<=rad*rad)return true;}return false;}
"""
 (d/'garden-ground.mjs').write_text(code);f=d/'main.js';s=f.read_text();assert s.count("ground:C.inside?'wood':")==1
 f.write_text("import {gardenGround} from './garden-ground.mjs';\n"+s.replace("ground:C.inside?'wood':","ground:gardenGround(C.x,C.z)?'gravel':C.inside?'wood':",1))
 f=d/'CREDITS.txt';f.write_text(f.read_text()+'\nimports/credits/COURTYARD-CREDITS.txt\n');put(I/'placements.json',L);put(d/'world.json',W)
if __name__=='__main__':apply(*sys.argv[1:3])
