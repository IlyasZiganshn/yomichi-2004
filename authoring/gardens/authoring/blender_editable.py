"""blender -b --python authoring/blender_editable.py -- [output.blend], Blender 3.4+.
The stems, leaves and each courtyard plant remain independent named editable meshes.
Y-up game coords -> Blender Z-up; branch seams and normalized leaf UVs retained.
"""
import bpy,sys,json,collections
from pathlib import Path
p=Path(__file__).resolve().parent.parent;d=json.loads((p/'gardens.json').read_text());bpy.ops.wm.read_factory_settings(use_empty=True)
byname=collections.defaultdict(list)
for q in d['geo']:byname[q[3]].append(q)
groups={}; mats={}
for rid,m in d['materials'].items():
 r=int(rid); mat=bpy.data.materials.new(m['name']);mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links
 basis=n.get('Principled BSDF');basis.inputs['Roughness'].default_value=m['roughness']
 def tex(key,non=False):
    b=n.new('ShaderNodeTexImage'); img=bpy.data.images.load(str(p/m['texture'][key]),check_existing=True);b.image=img
    if non:img.colorspace_settings.name='Non-Color'
    if r<186:b.extension='CLIP'
    return b
 base=tex('baseColor');l.new(base.outputs['Color'],basis.inputs['Base Color'])
 normal=n.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.72; l.new(tex('normal',True).outputs['Color'],normal.inputs['Color']);l.new(normal.outputs['Normal'],basis.inputs['Normal'])
 if r<186:
    rough=tex('roughness',True);l.new(rough.outputs['Color'],basis.inputs['Roughness']);l.new(base.outputs['Alpha'],basis.inputs['Alpha'])
    try:mat.blend_method='CLIP';mat.alpha_threshold=.502
    except Exception:pass
    mat['backlightFraction']=m['translucency'];mat['alphaCutoff']=.502
 else:
    channels=n.new('ShaderNodeSeparateRGB');l.new(tex('orm',True).outputs['Color'],channels.inputs[0]);l.new(channels.outputs['G'],basis.inputs['Roughness'])
 mats[r]=mat
for name,rows in byname.items():
 grpname=name.split(' |')[0];c=groups.get(grpname)
 if c is None:c=bpy.data.collections.new(grpname);bpy.context.scene.collection.children.link(c);groups[grpname]=c
 vs=[];inds={};fs=[];uvs=[]
 for pts,n,col,nm,uv,r in rows:
    f=[]
    for x,y,z in pts:
        v=(x,-z,y)
        if v not in inds:inds[v]=len(vs);vs.append(v)
        f.append(inds[v])
    ids=[]
    for ii,jj in enumerate(f):
        if not ids or f[ids[-1]]!=jj:ids.append(ii)
    if len(ids)>2 and f[ids[0]]==f[ids[-1]]:ids.pop()
    if len(ids)<3:continue
    fs.append([f[ii] for ii in ids]);uvs.append([uv[ii] for ii in ids])
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
 obj=bpy.data.objects.new(name,mesh);c.objects.link(obj);obj.data.materials.append(mats[rows[0][5]])
 u=mesh.uv_layers.new(name='botanical UV')
 for f,uv in zip(mesh.polygons,uvs):
    for idx,(x,y) in zip(f.loop_indices,uv):u.data[idx].uv=(x,1-y)
    f.use_smooth=rows[0][5]==186
 obj['species']=grpname;obj['unit']='metre'
bpy.context.scene.unit_settings.system='METRIC';bpy.ops.file.pack_all()
dest=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else p/'authoring'/'yomichi_gardens.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
print('BLEND',len(groups),'plants',len(byname),'mesh groups',len(d['geo']),'faces')
