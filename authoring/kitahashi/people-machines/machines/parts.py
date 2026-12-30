from pathlib import Path
import sys
import scipy.sparse as ss
from scipy.sparse.csgraph import connected_components
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'resident'));from gltfutil import GL
def partition(G,pr):
 P0=G.a(pr['attributes']['POSITION']);P=P0*G.nodes[0]['scale'][0];tris=G.a(pr['indices']).reshape(-1,3)
 W,idx=np.unique(P0,axis=0,return_inverse=True);l=idx[tris].reshape(-1,3);i,j=l.T[:2];pairs=np.r_[l[:,[0,1]],l[:,[1,2]],l[:,[2,0]]]
 _,cs=connected_components(ss.coo_matrix((np.ones(len(pairs)),(pairs[:,0],pairs[:,1])),shape=(len(W),len(W))),directed=False)
 comp=cs[idx];tc=comp[tris[:,0]];o={}
 for cid in np.unique(tc):
  f=tris[tc==cid];A=P[np.unique(f)];o[cid]=dict(faces=f,lo=A.min(0),hi=A.max(0))
 return o
if __name__=='__main__':
 G=GL('../export/imports/district/capsule.glb')
 for pr in G.g['meshes'][0]['primitives']:
  nam=G.g['materials'][pr['material']]['name'];
  if nam not in ['Base_Color','FINAL-01','Final-02','Inside_mech','Final-05','Lock']:continue
  print('---',nam)
  for i,c in sorted(partition(G,pr).items(),key=lambda ic:-len(ic[1]['faces'])):
   if (nam=='Base_Color' and len(c['faces'])<12) or (nam=='Inside_mech' and i>6): continue
   print(i,len(c['faces']),c['lo'].round(3),c['hi'].round(3))
