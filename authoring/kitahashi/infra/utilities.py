"""One CC0 scanned-style utility pole assembly from the publisher, one adapted
1980s green public phone booth, and original physically curved conductors joining
model insulator endpoints. Pole and booth primitives retain supplied UV/materials."""
from models import GLB,adapt,P,np
from scipy.spatial.transform import Rotation
import math,json,sys

def door(node,R,T):
 if node['name'].startswith('PGB_Door'):
  h=np.array([2.60-.348,0,.38]);a=Rotation.from_rotvec([0,-math.pi/2,0]).as_matrix();return a@R,a@(T-h)+h
 return R,T
POLES=[(8.4,.075,26.30),(22.4,.085,26.49),(38.55,.085,26.57),(55.65,.085,26.51)]

def cables(path):
 o=GLB();mat={'name':'weathered black suspended conductors','pbrMetallicRoughness':{'baseColorFactor':[.047,.05,.054,1.],'metallicFactor':.35,'roughnessFactor':.62}};o.d['materials'].append(mat);g={k:[] for k in ['POSITION','NORMAL','TEXCOORD_0','idx']}
 def cable(a,b,sag,r):
  a,b=np.array(a),np.array(b);steps=max(12,int(np.linalg.norm(b-a)*2));t=np.linspace(0,1,steps+1);line=a[None,:]*(1-t[:,None])+b[None,:]*t[:,None];line[:,1]-=4*sag*t*(1-t);ds=np.gradient(line,axis=0);ds/=np.linalg.norm(ds,axis=1,keepdims=True);side=np.cross(ds,[0,1,0]);side/=np.linalg.norm(side,axis=1,keepdims=True);up=np.cross(side,ds);angles=np.linspace(0,2*math.pi,9)[:-1];nn=np.cos(angles)[None,:,None]*side[:,None,:]+np.sin(angles)[None,:,None]*up[:,None,:];pp=line[:,None,:]+nn*r;idx=[]
  for i in range(steps):
   for k in range(8):a0=i*8+k;a1=i*8+(k+1)%8;b0=a0+8;b1=a1+8;idx.extend([a0,a1,b1,a0,b1,b0]);
  g['POSITION'].append(pp.reshape(-1,3));g['NORMAL'].append(nn.reshape(-1,3));g['TEXCOORD_0'].append(np.column_stack((np.tile(np.arange(8)/8,steps+1),np.repeat(t,8))));g['idx'].append(np.asarray(idx))
 for pa,pb in zip(POLES,POLES[1:]):
  d=pb[0]-pa[0]
  for h in [7.92,9.09]:
   for z in [-.88,0,.88]:cable([pa[0],pa[1]+h,pa[2]+z],[pb[0],pb[1]+h,pb[2]+z],.031*d,.018)
  cable([pa[0],pa[1]+5.75,pa[2]-.16],[pb[0],pb[1]+5.75,pb[2]-.16],.041*d,.024)
 o.write(path,[o.prim(g,0)])
if __name__=='__main__':
 src,out=map(P,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
 adapt(src/'town-public-phone-booth-kit/glb.glb',out/'green-booth.glb','PGB_',pivot=[2.6,0,0],maxtex=512,adjust=door)
 adapt(src/'japan-town-utility-pole-kit-astra-v001/glb.glb',out/'municipal-pole.glb','UtilityPole_',pivot=[0,0,0],maxtex=512)
 cables(out/'power-lines.glb')
