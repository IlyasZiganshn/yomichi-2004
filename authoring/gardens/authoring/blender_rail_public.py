"""Packed editable version for the crossing / north lane garden extension."""
import bpy,sys,json,collections
from pathlib import Path
P=Path(__file__).resolve().parent.parent
inp=Path(sys.argv[sys.argv.index('--')+1]);dest=Path(sys.argv[sys.argv.index('--')+2])
d=json.load(open(inp));d['materials']={**json.load(open(P/'gardens.json'))['materials'],**json.load(open(P/'rail-gardens-loop.json'))['materials'],**d['materials']};bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
by=collections.defaultdict(list)
for q in d['geo']:by[(q[3],q[5])].append(q)
mats={};groups={}
for rid,m in d['materials'].items():
 r=int(rid)
 if r not in {q[5] for q in d['geo']}:continue
 mat=bpy.data.materials.new(m['name']);mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links;basis=n.get('Principled BSDF');basis.inputs['Roughness'].default_value=m['roughness']
 def tex(k,non=False):
    node=n.new('ShaderNodeTexImage');rel=m['texture'][k];p=P/rel
    if not p.exists():p=P.parent/'branch/sources'/rel
    img=bpy.data.images.load(str(p),check_existing=True);node.image=img
    if non:img.colorspace_settings.name='Non-Color'
    if r<186 or r==187:node.extension='CLIP'
    return node
 if not m.get('texture'):
    rgb=[(m.get('color',0x657644)>>n)&255 for n in (16,8,0)];srgb=lambda t:t/12.92 if t<.04045 else ((t+.055)/1.055)**2.4
    basis.inputs['Base Color'].default_value=(*[srgb(c/255)for c in rgb],1.0);mat['backlightFraction']=m.get('translucency',.21);mats[r]=mat
    continue
 base=tex('baseColor');l.new(base.outputs['Color'],basis.inputs['Base Color'])
 norm=n.new('ShaderNodeNormalMap');norm.inputs['Strength'].default_value=.72;l.new(tex('normal',True).outputs['Color'],norm.inputs['Color']);l.new(norm.outputs['Normal'],basis.inputs['Normal'])
 if r<186 or r==187:
    l.new(tex('roughness',True).outputs['Color'],basis.inputs['Roughness']);l.new(base.outputs['Alpha'],basis.inputs['Alpha'])
    try:mat.blend_method='CLIP';mat.alpha_threshold=.502
    except Exception:pass
    mat['alphaCutoff']=.502;mat['backlightFraction']=m.get('translucency',.21)
 else:
    ch=n.new('ShaderNodeSeparateRGB');l.new(tex('orm',True).outputs['Color'],ch.inputs[0]);l.new(ch.outputs['G'],basis.inputs['Roughness'])
 mats[r]=mat
for (name,r),rows in by.items():
 key=' | '.join(name.split(' | ')[:2]);c=groups.get(key)
 if c is None:c=bpy.data.collections.new(key);bpy.context.scene.collection.children.link(c);groups[key]=c
 vs=[];inds={};fs=[];uvs=[]
 for pts,n,col,nm,uv,rr in rows:
    f=[]
    for x,y,z in pts:
        v=(x,-z,y)
        if v not in inds:inds[v]=len(vs);vs.append(v)
        f.append(inds[v])
    ids=[]
    for i,j in enumerate(f):
      if not ids or f[ids[-1]]!=j:ids.append(i)
    if len(ids)>2 and f[ids[0]]==f[ids[-1]]:ids.pop()
    if len(ids)<3:continue
    fs.append([f[i]for i in ids]);uvs.append([uv[i]for i in ids])
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update();obj=bpy.data.objects.new(name,mesh);c.objects.link(obj);obj.data.materials.append(mats[r]);u=mesh.uv_layers.new(name='Metric Botanical UV')
 for f,uv in zip(mesh.polygons,uvs):
    for i,(x,y) in zip(f.loop_indices,uv):u.data[i].uv=(x,1-y)
    f.use_smooth=r==186
 obj['unit']='metre'
bpy.context.scene.unit_settings.system='METRIC';bpy.ops.file.pack_all()
for im in bpy.data.images:
 if im.source=='FILE':
    assert im.packed_file;nm=Path(im.filepath).name;im.filepath='//assets/foliage/'+nm;im.filepath_raw=im.filepath
    for f in im.packed_files:f.filepath=im.filepath
bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)
print('Saved',len(by),'objects',len(d['geo']),'faces','packed',sum(len(i.packed_files)for i in bpy.data.images))
