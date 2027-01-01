"""Compare the former and corrected tree against ALL non-self imported geometry + surviving native faces, double-direction finite triangle intersections. No dependence on an old optical bake."""
from pathlib import Path
import json,sys,gzip,struct,subprocess,tempfile,math,hashlib
import numpy as np
from scipy.spatial.transform import Rotation
R=Path(__file__).resolve().parent; root=Path(sys.argv[1]);out=Path(sys.argv[2]);P=json.loads((root/'imports/placements.json').read_text());f=json.loads((R/'fit.json').read_text());K=Path(sys.argv[3]).resolve()if len(sys.argv)>3 else R.parent;sys.path.insert(0,str(K/'native'));from pack_mixed import mat,oldD,av
p=np.array(f['newPosition']);faces=[];mid=[];ing=[];trees={};structs={}; r=9.
def include(t,name):
 lo=t.min(1);hi=t.max(1);ok=(hi[:,0]>p[0]-r)&(lo[:,0]<p[0]+r)&(hi[:,2]>p[2]-r)&(lo[:,2]<p[2]+r)&(hi[:,1]>.5)&(lo[:,1]<9)
 if ok.any():faces.append(t[ok]);mid.extend([name]*ok.sum());structs[name]=structs.get(name,0)+int(ok.sum())
old=np.frombuffer(gzip.decompress((root/'scene.bin.gz').read_bytes()),dtype=oldD).reshape(-1,3);include(old[old['flag'][:,0]!=-1]['p'],'legacy');del old
for d in P['models']:
 fn=root/'imports'/d['url'];raw=fn.read_bytes();raw=gzip.decompress(raw)if fn.suffix=='.gz'else raw;n=int.from_bytes(raw[12:16],'little');j=json.loads(raw[20:n+20]);b=memoryview(raw)[28+n:];mesh=[]
 def chunks(i,parent):
  node=j['nodes'][i];M=parent@mat(node)
  for child in node.get('children',[]):chunks(child,M)
  for prim in j['meshes'][node['mesh']]['primitives']if 'mesh'in node else[]:
   v=av(j,b,prim['attributes']['POSITION']); ix=av(j,b,prim['indices']).reshape(-1,3);v=v@M[:3,:3].T+M[:3,3];mesh.append((v[ix],j['materials'][prim['material']].get('name','') if 'material' in prim else ''))
 for i in j['scenes'][j.get('scene',0)]['nodes']:chunks(i,np.eye(4))
 if d['id'] in ['nature-buna','nature-ginkgo']:
  mID=d['id'];sc=[.3909,.3833,.3909] if mID=='nature-buna'else[1,1,1];rq=[0,math.sin(1.65/2),0,math.cos(1.65/2)]if mID=='nature-buna'else f['newQuaternion'];M=mat(dict(scale=sc,rotation=rq)); trees[mID]=[(t@M[:3,:3].T,int('leaf'in n.lower()))for t,n in mesh];assert set(flag for _,flag in trees[mID])=={0,1}
 for a in P['instances']:
  if a['model']!=d['id']or a.get('landmark')in [f['beforeLandmark'],f['newLandmark']]:continue
  sc=a.get('scale',1);y=a.get('yaw',0)/2;M=mat(a)if 'matrix'in a else mat(dict(scale=[sc]*3 if np.isscalar(sc)else sc,rotation=a.get('quaternion',[0,math.sin(y),0,math.cos(y)]),translation=a['position']));
  for t,n in mesh:include(t@M[:3,:3].T+M[:3,3],d['id'])
A=np.concatenate(faces); dt=np.dtype([('p','<f4',(3,3)),('m','<i4')]);li=np.array(mid);meta={};oldT,newT='nature-buna','nature-ginkgo'
with tempfile.TemporaryDirectory()as temp:
 tD=Path(temp);exe=tD/'tree_bvh';subprocess.run(['c++','-O3','-std=c++17',str(R/'tree_bvh.cpp'),'-o',str(exe)],check=True,capture_output=True)
 for m,tree in trees.items():
  T=np.concatenate([s for s,_ in tree]);kind=np.concatenate([np.repeat(k,len(s))for s,k in tree]);n=len(T);grid=tD/'grid.bin';bg=np.empty(len(A),dt);bg['p']=A;bg['m']=li!='legacy';tt=np.empty(n,dt);tt['p']=T;tt['m']=kind
  with grid.open('wb') as fp:fp.write(struct.pack('<ii',len(A),n));bg.tofile(fp);tt.tofile(fp)
  scores=subprocess.run([str(exe),str(grid),*map(str,p.tolist())],input='0 0 1 1 0 0 1\n',text=True,check=True,capture_output=True).stdout.split();meta[m]={'woodPairs':int(scores[0]),'leafPairs':int(scores[1]),'woodFaces':int(np.sum(kind==0)),'leafFaces':int(np.sum(kind==1))}
# Re-derive the collider independently from the exact rigidly transformed source bark.
tr=np.concatenate([s for s,k in trees[newT] if k==0])+p;low,high=f['newSolid'][5],f['newSolid'][4];flat=tr.reshape(-1,3);cross=[flat[(flat[:,1]>=low)&(flat[:,1]<=high)]]
for y in [low,high]:
 for i,j in ((0,1),(1,2),(2,0)):
  v=tr[:,i];d=tr[:,j]-v;ok=(v[:,1]-y)*(tr[:,j,1]-y)<0;v=v[ok];d=d[ok];cross.append(v+d*((y-v[:,1])/d[:,1])[:,None])
un=np.concatenate(cross)[:,[0,2]];axis=(un.max(0)+un.min(0))/2;span=un.max(0)-un.min(0)+.008;millimetres=float(np.max(np.abs(np.r_[axis,span]-f['newSolid'][:4]))*1000);assert millimetres<.002
receipt={'measuredColliderMaxErrorMM':millimetres,'modelHashes':{v['id']:hashlib.sha256((root/'imports'/v['url']).read_bytes()).hexdigest()for v in P['models']if v['id'] in [oldT,newT,'aki-kikuya']},'actualShippedStaticTrianglesInRegion':len(A),'trianglesByObject':structs,'against':'all surviving native and all non-self imported surfaces in 18 by 18 m, 0.5 to 9m elevation; no branch or texture edits; leaf cards treated conservatively as fully opaque','old':meta[oldT],'new':meta[newT],'testedRoot':str(p.tolist()),'sourceSceneSha256':hashlib.sha256((root/'scene.bin.gz').read_bytes()).hexdigest(),'sourcePlacementsSha256':hashlib.sha256((root/'imports/placements.json').read_bytes()).hexdigest()};out.write_text(json.dumps(receipt,ensure_ascii=False,indent=1));print(receipt['old'],receipt['new']);assert meta[oldT]['woodPairs']>0 and meta[oldT]['leafPairs']>0 and meta[newT]['woodPairs']==meta[newT]['leafPairs']==0
