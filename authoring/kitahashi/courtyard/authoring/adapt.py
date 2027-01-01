"""Blender 4.3+, isolated import. Bake source matrices once, anchor in meters, collapse trunks separately from the leaf surfaces. Does not manufacture crowns."""
import bpy,sys,os,json,re,math
from pathlib import Path
from mathutils import Matrix,Vector
import numpy as np
P=Path(__file__).resolve().parent;OUT=P/'working';OUT.mkdir(exist_ok=True)
# id, source, match, target height in m (None means original authored meter height), per-material poly budget, anchor mode
jobs=[
('bamboo-screen','fence','^KNJS_',None,700,'center'),
('bamboo-lattice','fence','^YTMS_',None,600,'center'),
('lattice-end','fence','^YTME_',None,500,'center'),
('stone-basin','basin','^CZB_',None,3000,'center'),
('slatted-bench','park','^BNP_',None,950,'center'),
('street-board','park','^NTB_',None,600,'center'),
('pergola','park','^TRL_',None,800,'center')]
def point_array(ob):
 xyz=np.empty(len(ob.data.vertices)*3,dtype='f');ob.data.vertices.foreach_get('co',xyz);return xyz.reshape(-1,3)
def face_count(ob):
 ob.data.calc_loop_triangles();return len(ob.data.loop_triangles)
def run(job):
 name,s,match,h,budget,anch=job
 out=OUT/(name+'.glb');bpy.ops.wm.read_factory_settings(use_empty=True)
 source=P/'source'/(s+'.glb') if s!='rock_moss' else P/'source/rock_moss/rock_moss.gltf'
 bpy.ops.import_scene.gltf(filepath=str(source),import_pack_images=True)
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and re.search(match,o.name)]
 assert objects,(s,match)
 # Make all source and hierarchy transformations permanent. Retain keyed normals/UVs.
 for ob in objects:
  ob.data=ob.data.copy();m=ob.matrix_world.copy();ob.parent=None;ob.matrix_world=Matrix.Identity(4);ob.data.transform(m)
 v=np.concatenate([point_array(o) for o in objects])
 low=v[:,2].min();high=v[:,2].max();sf=h/(high-low) if h else 1.
 trunk=[o for o in objects if ('trunk' in o.name.lower() or any('trunk' in (m.name or '').lower() for m in o.data.materials if m))];vroot=np.concatenate([point_array(o) for o in trunk]) if anch=='trunk' and trunk else v
 foot=vroot[vroot[:,2]<(vroot[:,2].min()+max(.006,(high-low)*.024))]
 pivot=np.median(foot[:,0:2],axis=0) if len(foot) else (v[:,:2].max(0)+v[:,:2].min(0))*.5
 # Keep branch origin still rooted just below the country lane. Non-mesh transforms are removed by selection-only export.
 if anch=='center':pivot=(v[:,:2].max(0)+v[:,:2].min(0))*.5
 tr=Matrix.Diagonal(Vector([sf,sf,sf,1]))@Matrix.Translation(Vector((-float(pivot[0]),-float(pivot[1]),-float(low))))
 bpy.ops.object.select_all(action='DESELECT')
 for ob in objects:
  ob.data.transform(tr)
  # Region-aware structural crown lifting: remove whole low lateral shoots before simplification; no changes to trunk, street ground or UVs.
  if name=='buna' and not ('Trunk' in ob.name):
   import bmesh
   bm=bmesh.new();bm.from_mesh(ob.data)
   level=float(high-low)*(.31 if 'Foliage' in ob.name else .25)*sf
   below=[f for f in bm.faces if max(v.co[2] for v in f.verts)<level]
   if below:bmesh.ops.delete(bm,geom=below,context='FACES')
   bm.to_mesh(ob.data);bm.free();ob.data.update()
  faces=face_count(ob)
  # Collapse duplicate meshes only when necessary; no convex hull approximation.
  target=budget
  # glTF emits duplicate position vertices at sharp normals and UV seams. Decimating this triangle soup directly punches holes through posts and rails. Only small tied ropes, bolts and ornamental cleats need reduction; retain every face on the rest.
  ornamental=any(k in ob.name.lower() for k in ('bolt','knot','wrap','screw','saddle','cleat'))
  if not ornamental:target=faces
  if name.startswith('bamboo-'):
   target=280 if ornamental else (460 if 'rail' in ob.name.lower() or 'upright' in ob.name.lower() else 600)
  if name=='slatted-bench' and 'Frames' in ob.name:target=1650
  if name=='pergola' and ornamental:target=400
  # Welding duplicates FIRST is obligatory even for round bamboo rods with closed caps.
  if faces>target:
   import bmesh
   bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001);bm.to_mesh(ob.data);bm.free();ob.data.update();faces=face_count(ob)
  if name=='momiji':target=12000 if any('leaves' in mat.name.lower() for mat in ob.data.materials if mat) else 3900
  if faces>target:
   d=ob.modifiers.new('Preserve authored disconnected leaf islands','DECIMATE');d.ratio=target/faces;d.use_collapse_triangulate=True
   bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=d.name)
  ob.select_set(True)
 bpy.context.view_layer.objects.active=objects[0]
 bpy.ops.object.join()
 ob=bpy.context.object;ob.name='Yomichi '+name;ob.data.name=name
 # UVs, split normals, roughness, metallic and cutout remain authored.
 bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_animations=False,export_yup=True,export_apply=True,export_image_format='AUTO')
 v=point_array(ob);print('RESULT',name,face_count(ob),v.min(0),v.max(0),out.stat().st_size,flush=True)
 return {'id':name,'source':s,'sourceFilter':match,'sourceWorldPivotBlender':list(map(float,[*pivot,low])),'height':round(float(v[:,2].max()-v[:,2].min()),5),'span':list(map(float,(v.max(0)-v.min(0)))),'tris':face_count(ob),'scale':float(sf)}
if __name__=='__main__':
 selected=set(sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else None
 result=[]
 for j in jobs:
  if selected and j[0] not in selected:continue
  result.append(run(j))
 dest=OUT/'modelspec.json';before=json.loads(dest.read_text()) if dest.exists() else {};before.update({r['id']:r for r in result});dest.write_text(json.dumps(before,indent=2))
