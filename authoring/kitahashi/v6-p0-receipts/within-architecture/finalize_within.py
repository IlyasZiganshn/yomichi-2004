"""Finalize actual narrow within-owner patches, removing only exact zero-area generated faces and generated sub-10^-11 m² slivers.
Retain any original tiny/nonzero primitive, original texture/vertex/chart bytes and exact source revision lineage.
"""
import json,struct,copy,hashlib
from pathlib import Path
import numpy as np
from modelio import GLB
D=Path(__file__).resolve().parents[1];B=D.parent/'source-v6/authoring/kitahashi/assets/architecture';P=D/'pack/within-owner';R=D/'pack/within-owner-refined';O=D/'pack/within-owner-final';O.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
def save(j,b,p):
 b+=b'\0'*(-len(b)%4);j['buffers'][0]['byteLength']=len(b);a=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();a+=b' '*(-len(a)%4);p.write_bytes(struct.pack('<4sII',b'glTF',2,len(a)+len(b)+28)+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(b),b'BIN\0')+b)
results=[]
for path in sorted(P.glob('*.glb')):
 mid=path.stem;base=(D.parent/'qa-v6/source-final-roof-normals/architecture/aki-weaver.glb')if mid=='aki-weaver'else B/path.name;orig=GLB(base);phase1=json.loads((P/(mid+'.json')).read_text());assert sha(base.read_bytes())==phase1['source_sha256'];x=R/path.name if (R/path.name).exists() else path;phase2=json.loads((R/(mid+'.json')).read_text())if x!=path else None
 if phase2:assert phase2['source_sha256']==phase1['sha256'] and sha(x.read_bytes())==phase2['sha256']
 g=GLB(x);j=copy.deepcopy(g.j);b=bytes(g.blob);original_counts={orig.j['materials'][q['material']]['name']:orig.j['accessors'][q['attributes']['POSITION']]['count']for q in orig.j['meshes'][0]['primitives']};zero=slivers=0;totalBefore=totalAfter=0;by=[]
 for k,q in enumerate(j['meshes'][0]['primitives']):
  m=j['materials'][q['material']]['name'].removesuffix(' | actual paired physical side');source_count=original_counts[m];I=g.attr(q['indices']).reshape(-1,3);N=g.attr(q['attributes']['NORMAL']);P0=g.attr(q['attributes']['POSITION']).astype('f8');T=P0[I];cr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);ar=np.linalg.norm(cr,axis=1)*.5;generated=I.max(1)>=source_count;z=(ar==0);sliver=generated&(ar>0)&(ar<=1e-11);assert not (z&~generated).any(),(mid,m,'unexpected original zero-area')
  keep=~(z|sliver);totalBefore+=len(I);totalAfter+=int(keep.sum())
  if keep.all():continue
  zero+=int(z.sum());slivers+=int(sliver.sum());by.append(dict(material=m,primitive=k,generated_zero_area=int(z.sum()),generated_sub_1e11_m2=int(sliver.sum())))
  old=j['accessors'][q['indices']];buf=I[keep].astype({5121:'u1',5123:'<u2',5125:'<u4'}[old['componentType']]).tobytes();assert len(buf)>0;b+=b'\0'*(-len(b)%4);off=len(b);b+=buf;bv=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=len(buf),target=34963));q['indices']=len(j['accessors']);j['accessors'].append(dict(bufferView=bv,componentType=old['componentType'],count=int(I[keep].size),type='SCALAR'))
 dest=O/path.name
 if zero or slivers:save(j,b,dest)
 else:dest.write_bytes(x.read_bytes())
 F=GLB(dest);assert F.j['materials'][:len(orig.j['materials'])]==orig.j['materials'] and F.j.get('textures')==orig.j.get('textures') and F.j.get('images')==orig.j.get('images') and F.blob[:len(orig.blob)]==orig.blob
 lengths=[];areas=[]
 for q in F.meshes():
  T=q['P'][q['I']].astype('f8');areas.extend(np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)*.5);lengths.extend(np.linalg.norm(q['N'],axis=1))
 assert len(areas)==totalAfter and np.isfinite(areas).all() and np.min(areas)>0
 r=dict(id=mid,target='assets/architecture/'+path.name,source_sha256=phase1['source_sha256'],first_phase_sha256=phase1['sha256'],second_phase_sha256=phase2.get('sha256')if phase2 else None,sha256=sha(dest.read_bytes()),bytes=dest.stat().st_size,original_triangles=phase1['original_faces'],new_triangles=totalAfter,generated_zero_area_removed=zero,generated_microscopic_slivers_removed=slivers,min_remaining_triangle_area_m2=float(np.min(areas)),strict_no_nonfinite=True,original_materials_images_and_binary_prefix_exact=True,details=by,primary_receipt=phase1,secondary_receipt=phase2)
 results.append(r);print(mid,totalBefore,totalAfter,zero,slivers,r['sha256'],flush=True)
(O/'receipt.json').write_text(json.dumps(results,indent=2,ensure_ascii=False))
