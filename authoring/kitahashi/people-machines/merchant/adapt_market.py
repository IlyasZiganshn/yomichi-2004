from pathlib import Path
import bpy,math,bmesh
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parent;cfg={'market-kosui':('flat',.095,440),'market-momo':('flat',.09,460),'market-bento':('flat',.220,6000),'market-onigiri':('flat',.295,3900),'market-goya':('flat',.254,2900),'market-lanterns':('height',.36,3900)}
for k,(size,length,num)in cfg.items():
 f=R/'sources'/k/'model.glb';bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f));objs=[(o,o.matrix_world.copy()) for o in bpy.context.scene.objects if o.type=='MESH']
 for o,W in objs:o.data=o.data.copy();o.parent=None;o.matrix_world=Matrix.Identity(4);o.data.transform(W);o.data.update()
 bpy.ops.object.select_all(action='DESELECT')
 for o,w in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0][0];bpy.ops.object.join();o=bpy.context.active_object;o.name='Aki | '+k.replace('-',' ');mesh=o.data
 def bounds(mesh):
  return [Vector([fn(v.co[i]for v in mesh.vertices)for i in range(3)])for fn in (min,max)]
 lo,hi=bounds(mesh);ds=hi-lo;L=ds.z if size=='height' else max(ds.x,ds.y);rot=Matrix.Identity(4)if ds.x>=ds.y or size=='height' else Matrix.Rotation(math.pi/2,4,'Z')
 mesh.transform(rot@Matrix.Diagonal([length/L]*3+[1])@Matrix.Translation(Vector((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z))));mesh.update()
 if k in ('market-kosui','market-momo'):
  bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000003);bm.to_mesh(mesh);bm.free();mesh.update()
 md=o.modifiers.new('Retain the silhouette; keep scan UVs','DECIMATE');md.ratio=min(1,num/len(mesh.polygons));md.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=md.name)
 for m in o.data.materials:
  if not m or not m.use_nodes:continue
  n=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if n:n.inputs['Roughness'].default_value={'market-kosui':.71,'market-momo':.91,'market-bento':.635,'market-onigiri':.712,'market-goya':.73,'market-lanterns':.87}[k];n.inputs['Metallic'].default_value=0
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;d=R/'build/intermediate';d.mkdir(parents=True,exist_ok=True)
 bpy.ops.export_scene.gltf(filepath=str(d/f'{k}.glb'),export_format='GLB',use_selection=True,export_yup=True,export_cameras=False,export_lights=False,export_animations=False,export_draco_mesh_compression_enable=False,export_texcoords=True,export_normals=True,export_tangents=False)
 print('ADAPT',k,len(o.data.polygons),[round(x,3)for x in o.dimensions])
