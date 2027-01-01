import json,numpy as np,struct
from pathlib import Path
p=Path('perimeter-r22/residential-parcel-edges.glb');raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:]
def acc(i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype='<f4'if a['componentType']==5126 else '<u4',count=a['count']*({'VEC3':3,'SCALAR':1}[a['type']]),offset=v['byteOffset']).reshape(-1,3)
A=np.concatenate([acc(q['attributes']['POSITION'])[acc(q['indices'])]for q in d['meshes'][0]['primitives']]).astype(float)
S=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12)
j=json.load(open('perimeter-r22/source-crossings.json'));P=json.load(open('r20-bake/night/capture-input.json'));start=0
for k,num in P['byModel'].items():
 if k=='district-road':curbs=(start,start+num)
 start+=num
G={};exec(Path('south-r20/grade_junction3.py').read_text().split('def densify')[0],G);H=G['height']
counts={};bad=[];ranges=[]
for q in j['strictPairs']:
 a=A[q['newTri']];F=S[q['sourcePackedTri'],:9].reshape(3,3);norm=np.cross(a[1]-a[0],a[2]-a[0]);x,y,z=q['center'];g,_=H(x,z)
 if q['material']!=1:kind='UNCLASSIFIED nonfoundation contact'
 elif q['newSurface']=='top' and norm[1]<0 and q['sourceUpNormal']>.7:kind='buried downward foundation underside crossing sloped soil'
 elif q['newSurface']=='return' and q['sourceUpNormal']>.7 and (g is None or y<=g+.018):kind='foundation side below actual substrate upper envelope'
 elif q['newSurface']=='return' and curbs[0]<=q['sourcePackedTri']<curbs[1] and F[:,1].max()<=.09 and y<=.09 and a[:,1].max()<.19:kind='foundation sides physically anchored at existing low concrete curb'
 else:kind='UNCLASSIFIED'
 counts[kind]=counts.get(kind,0)+1
 if 'UNCLASSIFIED'in kind:bad.append(dict(q,triY=[float(a[:,1].min()),float(a[:,1].max())],ground=g))
 if 'curb' in kind:ranges.append([float(F[:,1].min()),float(F[:,1].max()),float(y)])
print(counts,'unclassified',len(bad),bad[:3]);print('curb ranges',np.array(ranges).min(0).tolist()if ranges else None,np.array(ranges).max(0).tolist()if ranges else None)
Path('perimeter-r22/contact-classification.json').write_text(json.dumps({'strictPairs':len(j['strictPairs']),'classifications':counts,'unclassified':bad,'scope':'actual source intersection only, intentional structural subgrade contacts; actual in-game visual and self geometry seal remain required'},indent=2))
assert not bad
