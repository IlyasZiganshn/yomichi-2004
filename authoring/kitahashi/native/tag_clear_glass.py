"""Stage only exact verified 4+48 source open panes, preserving all GLB BIN
bytes and source material fields. Execute before custom contact-chart derivation.
Raw authored input remains untouched; overlay imports/ paths into fresh V6.
"""
from pathlib import Path
import argparse,sys,json,hashlib,struct,copy
from collections import defaultdict
import numpy as np
from thin_glass import REGISTRY,tag_material
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'surface-gi'))
import surface_receivers as S
SHA=lambda b:hashlib.sha256(b).hexdigest()
def norm(a):return a/np.maximum(np.linalg.norm(a),1e-30)
def sheets(j,b,matid):
 out=[]
 def rec(i,M):
  n=j['nodes'][i];X=M@S.trs(n)
  if 'mesh'in n:
   for p in j['meshes'][n['mesh']]['primitives']:
    if p.get('material')!=matid:continue
    assert p.get('mode',4)==4
    P0=S.av(j,b,p['attributes']['POSITION']).astype(float);P=P0@X[:3,:3].T+X[:3,3];I=S.triangle_indices(j,b,p)
    Q=np.rint(P/2e-5).astype('i8');E=defaultdict(list)
    for k,tri in enumerate(I):
     for a,c in [(0,1),(1,2),(2,0)]:E[tuple(sorted((tuple(Q[tri[a]]),tuple(Q[tri[c]]))))].append(k)
    assert max(map(len,E.values()))==2
    paired=sorted(q for q in E.values()if len(q)==2);assert sorted(sum(paired,[]))==list(range(len(I))),'must be disjoint two-triangle source sheets'
    assert all(q==[2*k,2*k+1]for k,q in enumerate(paired)),'source panes not contiguous; no silent index reordering'
    p['extras']=dict(p.get('extras',{}),yomichiDielectricSheets=[{'firstIndex':3*q[0],'indexCount':6,'center':P0[np.unique(I[q])].mean(0).tolist()}for q in paired])
    for q in paired:
     T=P[I[q]];P0=T.reshape(-1,3);g=norm(np.cross(T[0,1]-T[0,0],T[0,2]-T[0,0]))
     assert len(np.unique(np.rint(P0/2e-5).astype('i8'),axis=0))==4 and np.max(abs((P0-P0[0])@g))<.0005
     assert np.dot(g,norm(np.cross(T[1,1]-T[1,0],T[1,2]-T[1,0])))>.9999
     area=float(np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1).sum()/2);assert area>.01
     out.append((P0,g,area))
  for c in n.get('children',[]):rec(c,X)
 for n in j['scenes'][j.get('scene',0)]['nodes']:rec(n,np.eye(4))
 for k,(P,g,area)in enumerate(out):
  u=norm(np.cross(np.eye(3)[np.argmin(abs(g))],g));v=np.cross(g,u);B=np.stack([u,v]);X=P@B.T
  for A,h,_ in out[:k]:
   if abs(g@h)<.99999:continue
   Y=A@B.T;ov=np.maximum(np.minimum(X.max(0),Y.max(0))-np.maximum(X.min(0),Y.min(0)),0)
   assert not(abs((A[0]-P[0])@g)<.025 and np.prod(ov)>1e-4),'overlapping parallel panes too close for independent thin slabs'
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('out',type=Path);a=p.parse_args();D=a.raw.resolve();O=a.out.resolve();assert D!=O and not O.exists();O.mkdir(parents=True);doc=json.loads((D/'imports/placements.json').read_text());rows={m['id']:m for m in doc['models']};receipt={}
 for model,(name,count)in REGISTRY.items():
  m=rows[model];assert 'adaptedSourceSha256'not in m,'must use authored GLBs, not runtime cook';src=D/'imports'/m['url'];assert src.suffix=='.glb';j,b=S.decode(src)
  found=[(i,x)for i,x in enumerate(j['materials'])if x.get('name')==name];assert len(found)==1;i,mat=found[0];panes=sheets(j,b,i);assert len(panes)==count
  tag=tag_material(model,mat);mat['extras']=dict(mat.get('extras',{}),yomichiDielectric=tag)
  js=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*((-len(js))%4);bb=bytes(b);assert len(bb)%4==0
  dst=O/'imports'/m['url'];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb)
  j2,b2=S.decode(dst);assert bytes(b2)==bb
  receipt[model]={'sourceSHA256':SHA(src.read_bytes()),'derivedSHA256':SHA(dst.read_bytes()),'unchangedBinSHA256':SHA(bb),'material':name,'openPlanes':count,'physicalProjectedAreaM2':sum(x[2]for x in panes),'tag':tag}
 (O/'thin-glass-source.json').write_text(json.dumps(receipt,indent=2));print('Actual approved clear panes',sum(x['openPlanes']for x in receipt.values()),'with no duplicate close plane, all BIN bytes identical.')
if __name__=='__main__':main()
