"""blender -b --factory-startup --python blender_mesh.py -- <rolling/model.bin.gz> <car.blend> . No texture dependencies."""
import bpy,sys,struct,gzip,collections,math,os
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:];src=Path(args[0]);target=Path(args[1]);bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
groups=collections.defaultdict(list)
v=list(struct.iter_unpack('<3f4b4B4B',gzip.decompress(src.read_bytes())))
for j in range(0,len(v),3):
 t=v[j:j+3];k=tuple(t[0][7:14])+(int(t[0][6]),);groups[k].append(t)
# Keep material IDs and wheel joints as separate, named, selectable sealed meshes.
for attrs,tris in groups.items():
 R,G,B,A,rough,metal,lamp,joint=attrs;name=('Glass'if A<255 else 'Lamp'if lamp else 'Moquette'if (R,G)==(122,80) else 'Body_Component')+'_%02x%02x%02x'%(R,G,B)+('_wheel_%d'%joint if 1<=joint<=4 else '_bogie_%d'%(joint-4)if joint else '')
 verts=[];faces=[];keys={}
 for tri in tris:
  face=[]
  for u in tri:
   xyz=(u[0],-u[2],u[1]);k=tuple(round(x,6)for x in xyz)
   if k not in keys:keys[k]=len(verts);verts.append(xyz)
   face.append(keys[k])
  faces.append(face)
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 obj=bpy.data.objects.new(name,mesh);S.collection.objects.link(obj);mat=bpy.data.materials.new(name);mat.use_nodes=True;pb=mat.node_tree.nodes.get('Principled BSDF')
 lin=lambda x:((x/255+.055)/1.055)**2.4 if x>10.3 else x/(255*12.92)
 pb.inputs['Base Color'].default_value=(lin(R),lin(G),lin(B),1.);pb.inputs['Metallic'].default_value=metal/255;pb.inputs['Roughness'].default_value=rough/255
 if A<255:
  pb.inputs['Transmission Weight'].default_value=.92;pb.inputs['IOR'].default_value=1.47
 if lamp:pb.inputs['Emission Color'].default_value=(lin(R),lin(G),lin(B),1)
 mesh.materials.append(mat)
S.render.filepath='//renders/';S.unit_settings.system='METRIC';S['copyright']='Original Yomichi rolling stock, no external brand or photograph.'
bpy.data.libraries.write(str(target),{S},path_remap='RELATIVE_ALL',fake_user=True,compress=False)
print('SEALED',len(groups),'mesh/material groups;',len(v)//3,'triangle faces',target.stat().st_size)
