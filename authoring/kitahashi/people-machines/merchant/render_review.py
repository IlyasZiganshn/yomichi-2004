"""Source review, not a browser screenshot: matched Cycles previews of actual meshes on their measured shelves."""
from pathlib import Path
import sys,json,gzip,math,numpy as np,bpy
from mathutils import Vector
R=Path(__file__).resolve().parent;args=sys.argv[sys.argv.index('--')+1:];D=Path(args[0]).resolve();P=Path(args[1]).resolve();S=Path(args[2]).resolve();ch=args[3];rawStage=json.loads(P.read_text());names=json.loads((S/'names.json').read_text());ids=np.frombuffer(gzip.decompress((S/'ids.u16.gz').read_bytes()),'<u2')
dt=np.dtype([('p','<f4',3),('n','i1',3),('f','i1'),('uv','<f4',2),('c','u1',3),('m','u1')]);geo=np.frombuffer(gzip.decompress((D/'scene.bin.gz').read_bytes()),dt).reshape(-1,3)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=False;sc.world=bpy.data.worlds.new('neutral daylight');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.72,.83,1,1);bg.inputs[1].default_value=.78
if ch=='ramen':sc.view_settings.exposure=2.5;sc.cycles.samples=40 # Separate interior-only source inspection, not an exterior grade.
sc.render.resolution_x=520;sc.render.resolution_y=315;sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.world.color=(.76,.84,1)
models=R/'export/assets';typeid='Komatsu family fruit shop |' if ch.startswith('fruit')else'W2 Kikuya ramen |';sel=np.isin(ids,[j for j,n in enumerate(names)if n.startswith(typeid)]);isOld=ch.endswith('old')
if not isOld:sel&=~np.isin(ids,[j for j,n in enumerate(names)if n.startswith(typeid)and ('seasonal green pears'in n or 'summer peaches'in n)])
QQ=geo[sel&(geo['f'][:,0]!=-1)];pal={};W=json.loads((D/'world.json').read_text())
def coord(v):return (v[0],-v[2],v[1])
groups=QQ['m'][:,0].astype(int)+256*(QQ['f'][:,0]==1)
for tile in np.unique(groups):
 glass=tile>=256;t=int(tile%256);zz=QQ[groups==tile].ravel();p=zz['p'];me=bpy.data.meshes.new(W['materials'][t]);me.from_pydata([(float(x),float(-z),float(y))for x,y,z in p],[],np.arange(len(p)).reshape(-1,3).tolist());me.update();ob=bpy.data.objects.new('Source '+W['materials'][t],me);sc.collection.objects.link(ob);mat=bpy.data.materials.new(W['materials'][t]);me.materials.append(mat);mat.use_nodes=True;tree=mat.node_tree;bs=tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.81;col=me.color_attributes.new(name='Source vertex albedo',type='BYTE_COLOR',domain='CORNER');rgb=zz['c'].astype(float)/255.;c=np.column_stack((rgb,np.ones(len(rgb)))).astype('f4');col.data.foreach_set('color_srgb',c.ravel());attr=tree.nodes.new('ShaderNodeVertexColor');attr.layer_name=col.name;tree.links.new(attr.outputs['Color'],bs.inputs['Base Color'])
 if t not in [0] and (D/'maps'/(str(t)+'-c.webp')).exists():
  tx=tree.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(D/'maps'/(str(t)+'-c.webp')));uv=me.uv_layers.new(name='SourceUV');uv.data.foreach_set('uv',np.column_stack((zz['uv'][:,0],1-zz['uv'][:,1])).astype('f4').ravel());mix=tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mul=tree.nodes.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mean=W['averages'][t];mul.inputs[1].default_value=[1/max(.005,((v+.055)/1.055)**2.4)for v in mean];tree.links.new(tx.outputs['Color'],mul.inputs[0]);tree.links.new(mul.outputs[0],mix.inputs[2]);tree.links.new(attr.outputs['Color'],mix.inputs[1]);tree.links.new(mix.outputs[0],bs.inputs['Base Color'])
 if glass:
  transparent=tree.nodes.new('ShaderNodeBsdfTransparent');gloss=tree.nodes.new('ShaderNodeBsdfGlossy');gloss.inputs['Roughness'].default_value=.10;fr=tree.nodes.new('ShaderNodeFresnel');fr.inputs['IOR'].default_value=1.48;mx=tree.nodes.new('ShaderNodeMixShader');tree.links.new(fr.outputs[0],mx.inputs[0]);tree.links.new(transparent.outputs[0],mx.inputs[1]);tree.links.new(gloss.outputs[0],mx.inputs[2]);tree.links.new(mx.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
if not isOld:
 from mathutils import Matrix
 cache={}
 for a in rawStage['instances']:
  id=a['model']
  if not(id.startswith('market-') and ((ch=='fruit' and id in ('market-kosui','market-momo','market-goya')) or (ch=='ramen' and id in ('market-bento','market-onigiri','market-lanterns')))):continue
  if id not in cache:
   before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(models/(id+'.glb')));meshes=[obj for obj in set(bpy.data.objects)-before if obj.type=='MESH'];assert len(meshes)==1;original=meshes[0];data=original.data;data.transform(original.matrix_world);bpy.data.objects.remove(original,do_unlink=True);cache[id]=data
  ob=bpy.data.objects.new(a['label'],cache[id]);sc.collection.objects.link(ob);ob.location=coord(a['position']);ob.rotation_euler[2]=a['yaw'];ob.scale=(a['scale'],)*3
def at(o,p):o.rotation_euler=(Vector(coord(p))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=3.0;sun.data.angle=math.radians(2);sun.rotation_euler=Vector(coord((.59,-.76,-.26))).to_track_quat('-Z','Y').to_euler()
cam,target,lens=([-2.45,1.55,-61.58],[-1.80,.976,-63.35],49)if ch.startswith('fruit')else([-3.88,1.52,-2.48],[-4.72,.983,-2.60],43)
bpy.ops.object.camera_add(location=coord(cam));o=bpy.context.object;o.data.lens=lens;sc.camera=o;at(o,target);sc.render.film_transparent=False;sc.render.filepath=str(R/(ch+'-review.png'));bpy.ops.render.render(write_still=True)
