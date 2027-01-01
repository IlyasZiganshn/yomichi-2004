"""Native same-material exposed seams. Exact canonical R5+terrain origin; surgical
closed support geometry and genuine 260mm retaining-wall cross section from actual cap.
The already rendered finish, doors, interaction and collision geometry remain attached.
"""
import gzip,json,hashlib,sys,itertools
from pathlib import Path
import numpy as np
scene,M,out=map(Path,sys.argv[1:])
raw=gzip.decompress(scene.read_bytes()); sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(raw)=='e9d2d01b1f4a443b473e1b9bf4c2ba95c5c58f37bde63c220bb6f8f063f3e6d9'
dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);a=np.frombuffer(raw,dt).reshape(-1,3)
ids=np.frombuffer(gzip.decompress((M/'ids.u16.gz').read_bytes()),'<u2');names=json.loads((M/'names.json').read_text());assert len(a)==len(ids)==406979
changes={};meta={}
def near(a,b):return np.isclose(a,b,atol=1e-6,rtol=0)
def normal(p):
 p=np.asarray(p,dtype='f8');n=np.cross(p[1]-p[0],p[2]-p[0]); assert np.linalg.norm(n)>1e-9;return n/np.linalg.norm(n)
def add(i,p,why,order=(0,1,2),renormal=False):
 i=int(i);old=a[i];assert i not in changes and old['flag'][0]!=-1
 p=np.asarray(p,'f4'); perm=np.asarray(order); ns=old['n'][perm]
 if renormal:ns=np.broadcast_to(np.rint(normal(p)*127).astype('i1'),(3,3)).copy()
 assert np.isfinite(p).all() and np.dot(normal(p),ns[0])>125
 if np.array_equal(p,old['p']) and np.array_equal(ns,old['n']) and order==(0,1,2):return
 changes[i]=dict(face=i,semantic_id=int(ids[i]),semantic=names[ids[i]],before_sha256=sha(old.tobytes()),before=old['p'].tolist(),before_flag=int(old['flag'][0]),after=p.tolist(),permutation=[int(x) for x in order],after_normal=ns.tolist(),reason=why)
def fit_box(st,end,owner,old_limits,new_limits,why):
 ii=np.arange(st,end);assert np.all(ids[ii]==owner) and (a['flag'][ii,0]!=-1).all()
 p=a['p'][ii].astype('f8');lo=p.min((0,1));hi=p.max((0,1));assert np.allclose(np.r_[lo,hi],np.array(old_limits),atol=1e-5)
 assert np.logical_or(near(p,lo),near(p,hi)).all(),(st,lo,hi)
 assert len(set(map(tuple,p.reshape(-1,3))))==8
 q=p.copy()
 for ax in range(3):
  q[:,:,ax]=np.where(near(p[:,:,ax],lo[ax]),new_limits[ax],new_limits[ax+3])
 for i,qq in zip(ii,q):add(i,qq,why)
# Leave metal portal, complete column flange and folded shutters exactly untouched.
# Backing reduces a few millimeters, including adjacent faces, not moving the entire opening.
fit_box(154729,154739,912,[6.53,.149,-37.502,6.67,2.98,-32.22],[6.536,.149,-37.502,6.664,2.98,-32.226],
 'Actual left hall plaster backing is 6mm recessed behind projecting metal column and portal moulding; revetted edge and geometry of opening remain intact.')
fit_box(154741,154751,913,[9.69,.149,-37.51,9.83,2.98,-32.22],[9.694,.149,-37.51,9.824,2.98,-32.226],
 'Actual right hall plaster backing recessed 4–6mm on front and both wall faces; retains real metal lintel, channel column, and folded shutter ownership.')
fit_box(154859,154871,923,[6.53,2.57,-32.44,9.83,2.98,-32.196],[6.53,2.57,-32.434,9.83,2.986,-32.196],
 'Actual portal beam cap projects 6mm above adjacent hidden plaster end-wall tops; rear face recessed 6mm behind physically projecting bolted purlin heels; original opening head, portal frontage and side extent unchanged.')
fit_box(154763,154775,915,[6.53,2.88,-37.51,9.83,2.98,-32.22],[6.544,2.88,-37.51,9.816,2.974,-32.224],
 'Hall ceiling soffit y=2.88m retained; exterior edges remain embedded in the side wall and 6mm top backing offset behind portal beam to avoid shared draw plane.')
fit_box(295940,295952,1748,[-20.75,3.25,-55.45,-15.73,3.36,-48.35],[-20.75,3.25,-55.442,-15.73,3.354,-48.358],
 'Actual 110mm ceiling body inside 160mm side returns; inset exterior ceiling edge 8mm into plaster wall and upper ceiling backing 6mm, unchanged room-facing soffit.')
for i in [12316,12317,12730,12731]:
 assert ids[i]==219 and np.all(near(a['p'][i,:,2],-42.55)) and a['tile'][i,0]==4
 q=a['p'][i].copy();q[:,2]=np.float32(-42.544);add(i,q,'Actual 90mm cedar fascia overlays roof gable wall by 6mm on outer plane; keeps complete fascia geometry and solid gable behind.')
# Native retaining wall consists of exact oppositely wound duplicate zero-thickness
# surface and genuine cap with both original inner/outer edges. Build physical outer
# wall at the already modeled outer cap edge; leave inner lining location unchanged.
panels=[];shared_outer={};walls=np.flatnonzero((ids==2037)&(a['flag'][:,0]!=-1));assert len(walls)==88
for f in walls[::2]:
 assert np.array_equal(ids[f:f+6],[2037,2037,2038,2038,2039,2039])
 outer=a['p'][f:f+2].astype('f8');inner=a['p'][f+2:f+4].astype('f8');cap=a['p'][f+4:f+6].astype('f8')
 vert=lambda p:sorted(set(map(tuple,p.reshape(-1,3))))
 ov=vert(outer);iv=vert(inner);cv=vert(cap)
 assert len(ov)==len(iv)==len(cv)==4 and ov==iv
 top=[x for x in ov if x[1]>0];assert len(top)==2 and all(x in cv for x in top)
 capoutside=[x for x in cv if x not in top];assert len(capoutside)==2
 lookup={};offset=[]
 for x in top:
  # The cap has exact corresponding endpoint heights; the nearest equal-height edge is unique.
  z=[y for y in capoutside if abs(y[1]-x[1])<1e-7];assert len(z)==1
  y=z[0]; xv=(x[0],x[2]);yv=(y[0],y[2]);d=np.array(yv)-xv
  assert .258<np.linalg.norm(d)<.262
  lookup[xv]=yv;offset.append([d[0],0,d[1]])
  if xv in shared_outer:assert shared_outer[xv]==yv
  shared_outer[xv]=yv
 direction=np.mean(offset,axis=0)
 for j in range(4):
  i=f+j;p=a['p'][i].astype('f8'); isouter=j<2
  if isouter:
   for row in p: row[0],row[2]=lookup[(row[0],row[2])]
  # Preserve full source vertex UV/color record under winding correction.
  order=(0,1,2) if float(normal(p)@direction)*(1 if isouter else -1)>0 else (0,2,1)
  p=p[list(order)]
  why='Retaining concrete external face follows the actual 260mm original dressed cap outer edge, no shared co-drawn surface; source UV and tint travel with vertex.' if isouter else 'Actual road-facing retaining inner lining unchanged in physical position. Correct oriented face/normal where necessary; UV and tint follow original vertex.'
  add(i,p,why,order=order,renormal=True)
 panels.append(dict(owner_face=int(f),cap_faces=[int(f+4),int(f+5)],thickness_m=[float(np.linalg.norm(d)) for d in offset],lining_unchanged_positions=True,physical_outer_edge_exact=True))
assert len(panels)==44
r=dict(source_scene_sha256=sha(raw),canonical_face_count=len(ids),faces_changed=len(changes),target='P0 actual same-material direct vertex tint differences, R5 + terrain native only',retaining_panels=panels,geometry_count_unchanged=True,source_collisions_placements_world_unchanged=True,all_original_uv_color_flags_tile_retained_per_vertex=True,changes=list(changes.values()))
out.write_text(json.dumps(r,indent=2));print('receipt',r['faces_changed'],'native faces, panels',len(panels),'thickness',min(x for p in panels for x in p['thickness_m']),max(x for p in panels for x in p['thickness_m']))
