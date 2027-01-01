import bpy, math, os
from mathutils import Vector
from pathlib import Path
O=Path.cwd()/'aki-nature-r18-hybrid'
for name in ['before','after']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=False;s.cycles.device='CPU'
 s.render.resolution_x=480;s.render.resolution_y=576;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.filepath=str(O/(name+'-opposite.png'))
 s.world=bpy.data.worlds.new('Sky');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.52,.66,.80,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.55
 bpy.ops.import_scene.gltf(filepath=str(O/(name+'.glb')))
 for obj in list(bpy.context.scene.objects):
  if obj.parent is None: obj.scale=(.57254,.57254,.81791)
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.02));o=bpy.context.object;mat=bpy.data.materials.new('ground');mat.diffuse_color=(.25,.25,.23,1);o.data.materials.append(mat)
 bpy.ops.object.light_add(type='SUN',location=(4,-5,8));o=bpy.context.object;o.rotation_euler=(math.radians(23),math.radians(-25),math.radians(-20));o.data.energy=2.4;o.data.angle=.07
 bpy.ops.object.camera_add(location=(10,5,1.65));o=bpy.context.object;o.rotation_euler=(Vector((0,0,3.0))-o.location).to_track_quat('-Z','Y').to_euler();o.data.type='PERSP';o.data.lens=40;s.camera=o
 s.view_settings.view_transform='AgX'
 bpy.ops.render.render(write_still=True)
