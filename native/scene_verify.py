# Convert R21 native quads to the lighting ABI, no edits to the baseline.
import argparse, gzip, json, struct, math, pathlib, array, re, time
a=argparse.ArgumentParser();a.add_argument('native');a.add_argument('out');opt=a.parse_args()
src=pathlib.Path(opt.native);out=pathlib.Path(opt.out);out.mkdir(exist_ok=True,parents=True)
with (gzip.open(src,'rt') if str(src).endswith('.gz') else open(src)) as f:
 s=json.load(f)
b=array.array('f');m=bytearray();count=0;rev=0
for verts,n,c,name,uv,role,*_ in s['geo']:
 for ids in ((0,1,2),(0,2,3)):
  p,q,r=[verts[i] for i in ids]
  if p==q or q==r or r==p:continue
  u=[q[i]-p[i]for i in range(3)];v=[r[i]-p[i]for i in range(3)]
  k=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
  if sum(x*x for x in k)<1e-14:continue
  if sum(x*y for x,y in zip(k,n))<0:q,r=r,q;rev+=1
  b.extend([*p,*q,*r,((c>>16)&255)/255,((c>>8)&255)/255,(c&255)/255])
  m.append(1 if re.search(r'\b(glazing|glass pane|window glass|real glass)\b',name.lower()) else 2 if role==54 else 0);count+=1
(out/'soup.f32').write_bytes(b.tobytes());(out/'optics.bin').write_bytes(m)
print('Converted',count,'triangles; fixed winding',rev,'optical flags',[m.count(i) for i in range(4)])
