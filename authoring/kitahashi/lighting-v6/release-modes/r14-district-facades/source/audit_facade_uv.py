from pathlib import Path
import json,numpy as np,collections
exec(open('audit_materials.py').read().split("root=Path")[0])
root=Path('r13/imports');doc=json.load(open(root/'placements.json'));meta=json.load(open(root/'facade-surfaces/materials.json'));rules={(r['model'],r['material']):r for r in meta['rules']};out=collections.defaultdict(lambda: {'area':0.,'degenerateUVArea':0.,'mixedAxisArea':0.,'distortedArea':0.,'triangles':0,'degUvFaces':0})
for ob in doc['models']:
 if ob['id'] not in {k[0] for k in rules}:continue
 d,b=glb(root/ob['url'].split('?')[0])
 for mesh in d['meshes']:
  for pr in mesh['primitives']:
   i=pr.get('material',-1);m=d['materials'][i]['name'];key=(ob['id'],m);q=rules.get(key)
   if not q:continue
   scale=np.array(meta['materials'][q['scan']]['scaleMetres']);attr=pr['attributes'];p=accessor(d,b,attr['POSITION']);idx=accessor(d,b,pr['indices']).astype(np.int64).reshape(-1,3) if 'indices'in pr else np.arange(len(p)).reshape(-1,3)
   tri=p[idx];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(cross,axis=1)*.5;ax=np.argmax(np.abs(cross),axis=1);valid=area>1e-10
   votes=np.zeros((len(p),3));w=area*2
   for c in range(3):np.add.at(votes,(idx[:,c],ax),w)
   axis=np.argmax(votes,axis=1);uv=np.zeros((len(p),2));u=axis==0;uv[u]=p[u][:,[2,1]];uv[u,1]*=-1;u=axis==1;uv[u]=p[u][:,[0,2]];u=axis==2;uv[u]=p[u][:,[0,1]];uv[u,1]*=-1
   if '_YOMI_LIGHT_UV' not in attr and 'indices' in pr:
    # Exact per-face seam projection implemented in seamMetricFacade; duplicates
    # only change index/UV mapping, all source triangle corners stay identical.
    t=np.empty((len(idx),3,2),dtype=float)
    for x in (0,1,2):
     mask=ax==x
     t[mask]=tri[mask][:,:,[2,1] if x==0 else [0,2] if x==1 else [0,1]]
     if x!=1:t[mask,:,1]*=-1
   else:t=uv[idx]
   a=t[:,1]-t[:,0];c=t[:,2]-t[:,0];uarea=abs(a[:,0]*c[:,1]-a[:,1]*c[:,0])*.5
   expect=np.abs(cross[np.arange(len(ax)),ax])*.5
   mixed=np.any(axis[idx]!=axis[idx][:,:1],axis=1);deg=(uarea<1e-10)&valid;dist=((uarea<expect*.35)|(uarea>expect*3))&valid
   row=out[key];row['area']+=float(area.sum());row['mixedAxisArea']+=float(area[mixed].sum());row['degenerateUVArea']+=float(area[deg].sum());row['distortedArea']+=float(area[dist].sum());row['triangles']+=len(idx);row['degUvFaces']+=int(deg.sum())
rows=[]
for (model,mat),v in out.items():
 row={'model':model,'material':mat,**v};rows.append(row)
for r in sorted(rows,key=lambda v:v['distortedArea'],reverse=True)[:30]:print(r['model'],r['material'],round(r['area'],2),round(r['mixedAxisArea'],4),round(r['degenerateUVArea'],4),round(r['distortedArea'],4),r['degUvFaces'])
print('total',len(rows),sum(r['triangles'] for r in rows),'areas',sum(r['area'] for r in rows),sum(r['degenerateUVArea'] for r in rows),sum(r['distortedArea'] for r in rows))
Path('facade-uv-audit.json').write_text(json.dumps(rows,indent=2))
