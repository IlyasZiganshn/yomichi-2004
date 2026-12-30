import bpy,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(R/'sedan.glb'))
objs=[(o,o.matrix_world.copy()) for o in bpy.context.scene.objects if o.type=='MESH'];ma=Matrix.Identity(4)
for o,w in objs:
 o.data=o.data.copy();o.parent=None;o.matrix_world=Matrix.Identity(4);o.data.transform(ma@w)
 if o.name.startswith(('Steering_wheel','Dashboard','Interior_GEN4DR')): # Right-hand-drive domestic cabin (donor had steering on L).
  o.data.transform(Matrix.Diagonal([1,-1,1,1]));o.data.flip_normals()
 o.data.update()
bpy.ops.object.select_all(action='DESELECT')
for o,w in objs:o.select_set(True)
bpy.context.view_layer.objects.active=objs[0][0];bpy.ops.object.join();o=bpy.context.active_object;o.name='Aki | 1986 family sedan';mesh=o.data;lo=Vector([min(v.co[i]for v in mesh.vertices)for i in range(3)]);hi=Vector([max(v.co[i]for v in mesh.vertices)for i in range(3)]);sc=4.26/max(hi.x-lo.x,hi.y-lo.y);orient=Matrix.Identity(4)if hi.y-lo.y>hi.x-lo.x else Matrix.Rotation(math.pi/2,4,'Z');mesh.transform(orient@Matrix.Diagonal([sc,sc,sc,1])@Matrix.Translation(Vector((-(hi.x+lo.x)/2,-(hi.y+lo.y)/2,-lo.z))));mesh.update()
for m in mesh.materials:
 if not m:continue
 p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not p:continue
 if m.name.lower()=='bodycolor':
  p.inputs['Base Color'].default_value=(.21,.057,.046,1);p.inputs['Metallic'].default_value=.27;p.inputs['Roughness'].default_value=.29
 elif 'GLASS' in m.name.upper():
  p.inputs['Metallic'].default_value=.04;p.inputs['Roughness'].default_value=.12
 elif 'Numberplates' in m.name:p.inputs['Metallic'].default_value=.07;p.inputs['Roughness'].default_value=.56
bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.gltf(filepath=str(R/'intermediate.glb'),export_format='GLB',use_selection=True,export_yup=True,export_cameras=False,export_lights=False,export_animations=False,export_draco_mesh_compression_enable=False,export_texcoords=True,export_normals=True,export_tangents=False)
print('DIMENSIONS',list(o.dimensions),'polys',len(mesh.polygons),'source range',list(lo),list(hi))
