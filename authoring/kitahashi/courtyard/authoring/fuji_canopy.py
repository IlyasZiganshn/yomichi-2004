"""A living August fuji-dana. The compound leaf contour, colour and fold come from a real Japanese Wisteria floribunda sample from floraZia (CC0), NOT synthesized stencil shapes. Its separate flower object is deliberately not loaded. Trained branches follow the exact licensed trellis frame."""
from pathlib import Path
import math,io,json,sys
import numpy as np
from scipy import ndimage,interpolate
from PIL import Image
from glbutil import GLB,texture
P=Path(__file__).resolve().parent;W=P/'working'
def canopy(bark):
 g=np.load(W/'fuji-frame.npz');raw=g['rgba'];d=g['depth'];mask=raw[:,:,3]>0;h,w=mask.shape
 # Dilation outside the real silhouette avoids black fringe under alpha-to-coverage and on lower mips.
 idx=ndimage.distance_transform_edt(~mask,return_distances=False,return_indices=True);rgb=raw[idx[0],idx[1],:3];rgba=Image.fromarray(np.dstack([rgb,raw[:,:,3]]));rgba.thumbnail((480,840),Image.Resampling.LANCZOS);bf=io.BytesIO();rgba.quantize(colors=256,method=Image.Quantize.FASTOCTREE).save(bf,'PNG',optimize=True)
 dep=d[idx[0],idx[1]].copy();dep=ndimage.gaussian_filter(dep,5.2);root=np.median(np.where(mask[5])[0]);d0=np.median(dep[3:10,int(root)-1:int(root)+2]);dep=(dep-d0)*float(g['scale'])/h
 # Scan depth, sampled on a low-poly grid only where opaque photographed samples exist. No camera orientation dependence; each compound folds around its own petiole.
 X,Y=np.meshgrid(np.linspace(0,w-1,9),np.linspace(0,h-1,23));x=X.flatten();y=Y.flatten();z=dep[y.astype(int),x.astype(int)];ct=np.array([(v/h)for v in [x-root,(y-4),z*h]]).T;tu=np.c_[x/(w-1),y/(h-1)];t=[]
 for i in range(Y.shape[0]-1):
  for k in range(X.shape[1]-1):
   x0,x1=map(int,X[i,k:k+2]);y0,y1=int(Y[i,k]),int(Y[i+1,k]);cov=mask[y0:y1+1,x0:x1+1].mean()
   if cov>.012:
    j=i*X.shape[1]+k;t.extend([[j,j+1,j+X.shape[1]],[j+1,j+X.shape[1]+1,j+X.shape[1]]])
 t=np.array(t,int);o=GLB();al={'index':o.tex(bf.getvalue(),'image/png','Scanned Japanese wisteria leaf / ffish.asia')};bmap=[]
 for fname in ['Diffuse','nor_gl','arm']:
  data,mime=texture(Image.open(bark/('sakura_bark_'+fname+'.jpg')).copy(),386,False,84);bmap.append({'index':o.tex(data,mime,'Bark '+fname)})
 o.d['materials']=[{'name':'Fuji compound leaves | scan, no flowers in August','alphaMode':'MASK','alphaCutoff':.39,'doubleSided':True,'pbrMetallicRoughness':{'baseColorTexture':al,'metallicFactor':0.,'roughnessFactor':.80}},{'name':'Woody trained stem | bark, dielectric','pbrMetallicRoughness':{'baseColorTexture':bmap[0],'metallicRoughnessTexture':bmap[2],'metallicFactor':0.,'roughnessFactor':.95},'normalTexture':{**bmap[1],'scale':.67},'occlusionTexture':{**bmap[2],'strength':.66}}]
 def new():return {'POSITION':[],'NORMAL':[],'TEXCOORD_0':[],'idx':[]}
 leafs,wood=new(),new();rng=np.random.default_rng(17351)
 def unit(v):return v/(np.linalg.norm(v)+1e-9)
 def stem(points,radii,nseg=8):
  p=np.array(points);rad=np.asarray(radii);delta=np.gradient(p,axis=0);vel=delta/np.linalg.norm(delta,axis=1)[:,None];vv=[];ns=[];uv=[];ids=[];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
  prev=np.array([0.,0.,1.])
  for j,((x,y,z),u,r)in enumerate(zip(p,vel,rad)):
   a=unit(prev-u*(prev@u));b=unit(np.cross(u,a));prev=a
   for n in range(nseg+1):
    an=2*np.pi*n/nseg;v=a*np.cos(an)+b*np.sin(an);vv.append([x,y,z]+v*r);ns.append(v);uv.append([n/nseg*.52,s[j]*1.7]);ix=j*(nseg+1)+n
    if j and n:ids.extend([ix-1,ix-nseg-2,ix,ix,ix-nseg-2,ix-nseg-1])
  for q,v in zip(wood,[vv,ns,uv,ids]):wood[q].append(np.array(v))
 def twig(a,b,bend,sag,rad=.012):
  ls=np.linspace(0,1,max(6,int(np.linalg.norm(b-a)*10)));r=a+ls[:,None]*(b-a)+np.sin(ls*np.pi)[:,None]*np.array([bend,sag,-bend*.58]);stem(r,np.linspace(rad,rad*.22,len(r)),6);return r
 def compound(origin,heading,tilt,length,roll):
  # Tangent changes leaf droop over its length. Some younger shoots face the sky and others hang down from the trellis edge.
  H=np.array([math.cos(heading),0.,math.sin(heading)]);lat=np.array([-H[2],0.,H[0]]);vert=np.array([0.,1.,0.]);l=ct[:,1];ang=tilt+.23*l*l;flat=l*np.cos(ang);height=-l*np.sin(ang);ww=ct[:,0]*np.cos(roll)-ct[:,2]*np.sin(roll);up=ct[:,0]*np.sin(roll)+ct[:,2]*np.cos(roll)
  xyz=origin+(flat[:,None]*H+height[:,None]*vert+ww[:,None]*lat+up[:,None]*vert)*length
  tr=t[:,[0,2,1]].copy();n=np.zeros_like(xyz);q=np.cross(xyz[tr[:,1]]-xyz[tr[:,0]],xyz[tr[:,2]]-xyz[tr[:,0]]);[np.add.at(n,tr[:,j],q)for j in range(3)];n/=np.maximum(1e-7,np.linalg.norm(n,axis=1))[:,None]
  if n[:,1].sum()<0:tr=tr[:,[0,2,1]];n*=-1
  for k,v in zip(leafs,[xyz,n,tu,tr.ravel()]):leafs[k].append(v)
 # Curved mature vines physically wrap two of the six real columns from soil to lintel. Timbers remain visible beneath the canopy.
 for n,(px,pz,phase)in enumerate([(-1.680,-.972,.63),(1.680,.972,1.28)]):
  u=np.linspace(0,1,53);theta=phase+u*(2.45 if not n else 1.85)*np.pi;rr=.109+.028*(1-u)+.016*np.sin(5*u+phase);w=np.c_[px+rr*np.cos(theta),.022+2.607*u,pz+rr*np.sin(theta)];stem(w,.052*(1-u)+.022*u,9)
  for j in [21,34,45]:
   a=w[j];h=phase+j*.49;end=a+np.array([.28*np.cos(h),.16,.30*np.sin(h)]);twig(a,end,.035,.03,.006)
   for k in range(3):compound(end+(a-end)*k*.27,h+(-1)**k*.76,.32+k*.17,.31+rng.random()*.08, rng.normal(0,.22))
  # Each side runner has its own asymmetrical extent, rather than a grid of repeated clumps.
  for side in [-1,1]:
   size=3.62 if n==0 and side>0 else (3.22 if n==1 and side<0 else .47);u=np.linspace(0,1,max(6,int(size*13)));run=np.c_[w[-1,0]+side*u*size,2.64+.045*np.sin(u*8+phase),w[-1,2]+(.21 if n==0 else -.23)*u+.115*np.sin(u*8+phase)];stem(run,.021*(1-u)+.005*u,7)
   for jj in np.linspace(.06,.96,max(3,round(size*3.2))):
    aa=run[min(len(run)-1,round(jj*(len(run)-1)))];inside=(rng.random()>.34);direction=(1 if n==0 else -1)*(1 if inside else -1);reach=rng.uniform(.23,1.10 if inside else .53);end=aa+np.array([rng.uniform(-.35,.39),-.10+rng.uniform(-.055,.095),direction*reach]);points=twig(aa,end,rng.uniform(-.12,.12),rng.uniform(.00,.095))
    for k,v in enumerate(np.linspace(.12,1,max(3,int(reach*8)))):
     pos=points[round(v*(len(points)-1))];h=np.arctan2(direction,.33*(-1)**k)+(-1)**k*(.69+rng.uniform(-.35,.29));length=rng.uniform(.26,.43)*(1-.16*v);compound(pos,h,rng.uniform(.12,.85)+.36*v,length,rng.normal(0,.30))
 out=P/'out/assets/courtyard/summer-wisteria.glb';pr=[o.prim(leafs,0),o.prim(wood,1)];o.write(out,pr);print('real scanned compounds',len(leafs['POSITION']),'tris',[(o.d['accessors'][p['indices']]['count']//3)for p in pr],out.stat().st_size,flush=True)
if __name__=='__main__':canopy(Path(sys.argv[1])if len(sys.argv)>1 else P/'source/bark')
