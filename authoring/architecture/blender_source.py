"""Blender 4.x: blender -b --python blender_source.py. Build editable meshes from untouched authoring quads.
Game Y-up -> Blender Z-up. Objects split by their architectural function, grouped in 4 outliner collections.
"""
import bpy,json,sys,math,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parent
doc=json.loads((ROOT/'street.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
mats={}
def srgb(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
for key,r in doc['materials'].items():
    m=bpy.data.materials.new(r['name']);m.use_nodes=True;nodes=m.node_tree.nodes;links=m.node_tree.links
    b=nodes.get('Principled BSDF');rgb=tuple(srgb((r['color']>>x&255)/255) for x in [16,8,0])
    b.inputs['Base Color'].default_value=(*rgb,1);m.diffuse_color=(*rgb,1)
    b.inputs['Roughness'].default_value=r['roughness'];b.inputs['Metallic'].default_value=r['metallic']
    b.inputs['IOR'].default_value=r.get('ior',1.5)
    if r.get('transmission'):b.inputs['Transmission Weight'].default_value=r['transmission']
    def tex(kind):
        p=ROOT/r['texture'][kind]
        n=nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(p),check_existing=True);n.interpolation='Linear'
        n.location=(-650,{'baseColor':340,'normal':-120,'orm':70}[kind])
        if kind!='baseColor':n.image.colorspace_settings.name='Non-Color'
        return n
    if 'texture' in r and 'baseColor' in r['texture']:
        c=tex('baseColor');links.new(c.outputs['Color'],b.inputs['Base Color'])
    if 'texture' in r and 'normal' in r['texture']:
        n=tex('normal');N=nodes.new('ShaderNodeNormalMap');N.location=(-300,-130);links.new(n.outputs['Color'],N.inputs['Color']);links.new(N.outputs['Normal'],b.inputs['Normal'])
    if 'texture' in r and 'orm' in r['texture']:
        o=tex('orm');sep=nodes.new('ShaderNodeSeparateColor');sep.location=(-300,80)
        links.new(o.outputs['Color'],sep.inputs['Color']);links.new(sep.outputs['Green'],b.inputs['Roughness']);links.new(sep.outputs['Blue'],b.inputs['Metallic'])
        g=bpy.data.node_groups.get('glTF Material Output')
        if not g:
            g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');g.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
        occ=nodes.new('ShaderNodeGroup');occ.node_tree=g;links.new(sep.outputs['Red'],occ.inputs['Occlusion'])
    m['yomichi_material_id']=int(key);m['physical_repeat_m']=r['metresPerRepeat'];mats[int(key)]=m
groups=collections.defaultdict(list);col={}
for row in doc['geo']:groups[row[3]].append(row)
for name,faces in groups.items():
    asset=name.split(' | ')[0]
    if not asset in col:
        c=bpy.data.collections.new(asset);sc.collection.children.link(c);col[asset]=c
    verts=[];polys=[];uv=[];idx=[];roles=[];cache={}
    for xyz,n,c,_,t,role in faces:
        take=3 if xyz[2]==xyz[3] else 4;f=[]
        for p,U in zip(xyz[:take],t[:take]):
            q=(p[0],-p[2],p[1])
            if q not in cache:cache[q]=len(verts);verts.append(q)
            f.append(cache[q]);uv.append(U)
        polys.append(f)
        if role not in roles:roles.append(role)
        idx.append(roles.index(role))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],polys);mesh.update()
    # Each object retains its own edits, local material assignment and per-corner UVs.
    uvmap=mesh.uv_layers.new(name='physical-metre-UV')
    for i,u in enumerate(uv):uvmap.data[i].uv=u
    obj=bpy.data.objects.new(name,mesh);col[asset].objects.link(obj);obj['role_range']=','.join(map(str,roles));obj['yomichiName']=name
    for r in roles:mesh.materials.append(mats[r])
    for poly,i in zip(mesh.polygons,idx):poly.material_index=i
for im in bpy.data.images:
    if im.type=='IMAGE':
        try:im.pack()
        except RuntimeError:pass
sc['construction']='Four original lots, Yomichi summer 2004. Game-space metre source street.json and build_street.py.'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Yomichi_Street.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/'Yomichi_Street.glb'),export_format='GLB',export_yup=True,export_extras=True,export_tangents=True,export_materials='EXPORT',export_cameras=False,export_lights=False)
print('YOMICHI_EDITABLE',len(groups),'semantic objects',len(doc['geo']),'source facets')
