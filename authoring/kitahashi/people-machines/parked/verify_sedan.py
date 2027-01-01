from pathlib import Path
import bpy,math
from mathutils import Vector
R=Path(__file__).resolve().parent;sc=bpy.context.scene;bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;bpy.ops.import_scene.gltf(filepath=str(R/'aki-sedan.glb'))
sc.render.engine='CYCLES';sc.cycles.samples=20;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.use_denoising=False;sc.render.resolution_x=600;sc.render.resolution_y=355;sc.render.resolution_percentage=100;sc.world=bpy.data.worlds.new('evening sky neutral');sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.68,.77,.91,1);sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.65
def at(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.002));m=bpy.data.materials.new('neutral review floor');m.diffuse_color=(.15,.14,.128,1);bpy.context.object.data.materials.append(m)
bpy.ops.object.light_add(type='AREA',location=(3,1.5,4));l=bpy.context.object;l.data.energy=650;l.data.shape='DISK';l.data.size=3.6;at(l,(0,0,.6))
bpy.ops.object.camera_add(location=(3.4,-5.3,1.72));o=bpy.context.object;sc.camera=o;o.data.lens=42;at(o,(0,0,.62));sc.render.filepath=str(R/'car-reference.png');bpy.ops.render.render(write_still=True)
