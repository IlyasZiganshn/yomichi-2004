#!/usr/bin/env python3
"""Enumerate exact world-space emitting source faces, welded components and actual area.
Read-only audit; no proposed light if material isn't selected in the exact registry.
"""
from pathlib import Path
import sys,json,struct,re,collections,math
import numpy as np
from scipy.spatial.transform import Rotation
D=Path(__file__).resolve().parent
# exact modelId/material label; don't classify arbitrary BLEND windows or decorative signs.
REG={
 'hoshino-twin-fluorescent':['Light'],'kitahashi-gate':['MAT_ARC_Lamp'],'arcade-entry':['MAT_ARC_Lamp'],'arcade-span':['MAT_ARC_Lamp'],
 'suzuran-light':['MAT_SG_Light_suzuran-three'],'banner-light':['MAT_SG_Light_banner-lantern'],'green-booth':['MAT_PhoneBooth_phone-booth-green_CeilingLight'],
 'aki-hinata':['MAT_CLS_Lamp'],'aki-hoshino':['MAT_KK_Lamp'],'aki-kikuya':['MAT_DN_Lamp'],'aki-imai':['MAT_HSR_Lamp','MAT_KB_Lamp'],'aki-nakatani':['MAT_HTB_Lamp'],
 'aki-arakawa':['MAT_HSA_Lamp'],'aki-komatsu':['MAT_PF_Lamp'],'aki-tada':['MAT_HTB_Lamp']}
C={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def av(j,b,k):
 a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];assert 'sparse'not in a and v.get('buffer',0)==0
 dtype=np.dtype(C[a['componentType']]);count=DIM[a['type']];q=np.ndarray((a['count'],count),dtype,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dtype.itemsize*count),dtype.itemsize)).copy()
 if a.get('normalized'):q=np.maximum(-1,q.astype(float)/np.iinfo(dtype).max)
 return q
def mat(n):
 if 'matrix'in n:return np.array(n['matrix'],float).reshape(4,4).T
 M=np.eye(4);M[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));M[:3,3]=n.get('translation',[0,0,0]);return M
def placement(o):
 s=o.get('scale',1);q=o.get('quaternion',[0,math.sin(o.get('yaw',0)/2),0,math.cos(o.get('yaw',0)/2)]);return mat(o) if 'matrix'in o else mat({'translation':o.get('position',[0,0,0]),'rotation':q,'scale':[s]*3 if isinstance(s,(int,float)) else s})
def decode(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];assert b[:4]==b'glTF';return json.loads(b[20:20+n]),b[28+n:]
def comps(tri):
 # Weld only actual coincident vertices at 0.05mm in world space, preserve independent lamps.
 q=np.rint(tri/.00005).astype('i8');ids={};links=np.arange(len(tri));
 def root(a):
  while links[a]!=a:links[a]=links[links[a]];a=int(links[a])
  return a
 for k,t in enumerate(q):
  for v in t:
   key=tuple(v)
   if key in ids:links[root(k)]=root(ids[key])
   else:ids[key]=k
 groups=collections.defaultdict(list)
 for k in range(len(tri)):groups[root(k)].append(k)
 out=[]
 for group in groups.values():
  T=tri[group];A=.5*np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1);P=T.reshape(-1,3);area=A.sum()
  if area<1e-9:continue
  out.append({'triangles':len(group),'areaM2':float(area),'bounds':[P.min(0).tolist(),P.max(0).tolist()],'centroid':np.average(T.mean(axis=1),axis=0,weights=A).tolist(),'heightRange':[float(P[:,1].min()),float(P[:,1].max())]})
 return sorted(out,key=lambda a:-a['areaM2'])
def audit(root):
 doc=json.loads((root/'imports/placements.json').read_text());names={m['id']:m for m in doc['models']};report={}
 for name,labels in REG.items():
  if name not in names:continue
  row=names[name];j,b=decode(root/'imports'/row['url']);mats={i:m['name'] for i,m in enumerate(j['materials']) if m.get('name') in labels};assert set(mats.values())==set(labels)
  by=collections.defaultdict(list)
  def walk(i,M):
   node=j['nodes'][i];X=M@mat(node)
   if 'mesh'in node:
    for p in j['meshes'][node['mesh']]['primitives']:
     if p.get('material') not in mats:continue
     assert p.get('mode',4)==4
     P=av(j,b,p['attributes']['POSITION']);I=av(j,b,p['indices']).reshape(-1,3);tri=P[I];tri=tri@X[:3,:3].T+X[:3,3];by[mats[p['material']]].append(tri)
   for c in node.get('children',[]):walk(c,X)
  for i in j['scenes'][j.get('scene',0)]['nodes']:walk(i,np.eye(4))
  rows={}
  for label,parts in by.items():
   tri=np.concatenate(parts);placements=[]
   for idx,o in enumerate(doc['instances']):
    if o['model']!=name:continue
    X=placement(o);w=tri@X[:3,:3].T+X[:3,3];C=comps(w);placements.append({'instanceIndex':idx,'components':C,'areaM2':sum(c['areaM2'] for c in C),'triangles':len(w)})
   rows[label]={'placements':placements}
  report[name]=rows
 return report
if __name__=='__main__':
 report=audit(Path(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(report,indent=2));
 for model,mats in report.items():
  for name,v in mats.items():
   p=v['placements'][0];print(model,name,len(v['placements']),'first area',round(p['areaM2'],5),'components',[(c['triangles'],round(c['areaM2'],5),[round(x,2) for x in c['centroid']]) for c in p['components'][:15]])
