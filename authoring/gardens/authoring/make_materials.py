"""Extract the original albedo atlas, make 3d-shoot texture tiles and coupled alpha/normal/roughness.
All botanical source imagery original. Specular-free albedo; no painted lighting.
UV convention top-left at (0,0); role 180/182 = 2x2 nonidentical compound sprays.
"""
from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage as nd
from pathlib import Path
import json,math,random
P=Path(__file__).resolve().parent.parent; M=P/'materials';M.mkdir(exist_ok=True)
src=np.array(Image.open(P/'authoring'/'august-botanical-original.png').convert('RGBA'),dtype=float)
leaves=[]
for i in range(6):
    xi=(i%3)*512;yi=i//3*512;c=src[yi:yi+512,xi:xi+512].copy()
    # Generated transparency has faint neutral matte. Recover only the leaf, keep the missing bite.
    green=c[:,:,1]-c[:,:,2];mask=(green>14)&(c[:,:,3]>150); lab,n=nd.label(mask); mask=lab==(np.argmax(np.bincount(lab.ravel())[1:])+1)
    y,x=np.where(mask);t=max(0,y.min()-3);b=min(512,y.max()+5);l=max(0,x.min()-3);r=min(512,x.max()+5)
    ant=np.clip((green-8)/20,0,1)*np.clip((c[:,:,3]-120)/100,0,1)*nd.binary_dilation(mask,iterations=2)
    rgb=c[:,:,:3];valid=mask
    _,inds=nd.distance_transform_edt(~valid,return_indices=True);rgb=rgb[tuple(inds)]
    im=Image.fromarray(np.dstack([rgb,ant*255]).astype('uint8')[t:b,l:r]);leaves.append(im)
def mipgutter(im):
    c=np.array(im);mask=c[:,:,3]>80;_,inds=nd.distance_transform_edt(~mask,return_indices=True);c[:,:,:3]=c[tuple(inds)][:,:,:3];return Image.fromarray(c,'RGBA')
def write(role,im,rou,normal=None):
    im=mipgutter(im);c=np.array(im)/255.;h,w=c.shape[:2]
    yy,xx=np.mgrid[0:h,0:w];lum=.2126*c[:,:,0]+.7152*c[:,:,1]+.0722*c[:,:,2];hi=lum-nd.gaussian_filter(lum,1.7)
    # Fine rib relief follows the source leaf's vein network; no invented illumination in base.
    gy,gx=np.gradient(nd.gaussian_filter(hi,.72))
    if normal is None:
        x=(xx/w-.5);ridge=np.sign(x)*np.exp(-abs(x)*25)*.13
        n=np.dstack([-2.3*gx+ridge,-2.3*gy,np.ones((h,w))])
    else: n=normal.astype(float)/127.5-1;n[:,:,0]-=gx*2.3;n[:,:,1]-=gy*2.3
    n/=np.maximum(.001,np.linalg.norm(n,axis=2,keepdims=True));rough=np.clip(rou-.14*hi,.35,.85)
    im.save(M/f'{role}-base.png',optimize=True);im.getchannel('A').save(M/f'{role}-alpha.png',optimize=True)
    Image.fromarray(np.clip((n*.5+.5)*255,0,255).astype('uint8')).save(M/f'{role}-normal.png',optimize=True)
    Image.fromarray((rough*255).astype('uint8')).save(M/f'{role}-roughness.png',optimize=True)
def bake_leaf(canvas,N,leaf,bot,tip,widthcoef,shade,roll=0):
    x,y=bot;vx,vy=np.array(tip)-bot;L=np.hypot(vx,vy);lx,ly=-vy/L,vx/L;W=L*widthcoef
    # local coordinates u across, v from tip to petiole. Project map onto a curved rachis.
    a=np.array([[lx*W,-vx,x+vx-lx*W*.5],[ly*W,-vy,y+vy-ly*W*.5],[0,0,1]])
    inv=np.linalg.inv(a);inv[0]*=leaf.width;inv[1]*=leaf.height;im=leaf.transform(canvas.size,Image.Transform.AFFINE,tuple(inv[:2,:].flat),Image.Resampling.BICUBIC)
    rgb=np.array(im);rgb[:,:,:3]=np.clip(rgb[:,:,:3]*shade,0,255).astype('uint8');im=Image.fromarray(rgb);canvas.alpha_composite(im)
    ix,iy=np.meshgrid((np.arange(canvas.width)+.5),(np.arange(canvas.height)+.5)); uu=(inv[0,0]*ix+inv[0,1]*iy+inv[0,2])/leaf.width
    # blade rolls away from midrib and under gravity; separate tangent-space normal, no light bake
    slope=(uu-.5)*.72+roll;nx=lx*slope;ny=-ly*slope;nz=np.ones_like(nx);nn=np.sqrt(nx*nx+ny*ny+nz*nz)
    ink=np.stack([nx/nn,ny/nn,nz/nn],axis=2);mask=rgb[:,:,3]>126;N[mask]=np.uint8(127.5+127.5*ink[mask])
def make_shoots(role,sp):
    # Each nonlinear compound tip is a branch hierarchy, NOT one oversized fern leaf.
    # 8–10 irregular short laterals, each with alternate small simple leaves and terminal blade.
    S=384;atlas=Image.new('RGBA',(2*S,2*S));outN=np.empty((2*S,2*S,3),dtype='uint8');outN[:]=[128,128,255]
    for n in range(4):
        canvas=Image.new('RGBA',(S,S));N=np.empty((S,S,3),dtype='uint8');N[:]=[128,128,255];rng=random.Random(917+137*n+34*sp)
        drive=rng.uniform(-.08,.08)
        def mid(t):return np.array([S*(.48+drive*t+.025*math.sin(t*5.7+n)), S*(.967-.88*t)])
        def line(path,w0,w1):
            dr=ImageDraw.Draw(canvas)
            for k in range(len(path)-1):dr.line([tuple(path[k]),tuple(path[k+1])],fill=(95,93,52,255),width=max(1,round(w0+(w1-w0)*k/(len(path)-1))))
        line([mid(k/22) for k in range(23)],2.35,.62)
        nlat=9+n%2
        for q in range(nlat):
            t=.07+.83*(q+.12*rng.random())/nlat
            side=1 if (q+n)%2 else -1
            rail=mid(t);xspan=(.14+.18*math.sin((t+.1)*math.pi))*rng.uniform(.88,1.12)
            dy=rng.uniform(-.22,-.04)*(.83+.17*math.sin(t*math.pi))
            dv=np.array([side*xspan,dy])*S;normal=np.array([-dv[1],dv[0]])/np.linalg.norm(dv)
            curl=rng.uniform(-.035,.035)*S
            def axis(u):return rail+u*dv+normal*curl*math.sin(u*math.pi)
            line([axis(k/10) for k in range(11)],1.55,.7)
            nblade=rng.randint(7,10);fwd=dv/np.linalg.norm(dv)
            for j in range(nblade):
                u=.10+.83*(j+rng.uniform(-.13,.13))/(nblade-1);pm=axis(u);sg=1 if (q+j)%2 else -1
                phi=rng.uniform(.77,1.43);d=fwd*math.cos(phi)+normal*sg*math.sin(phi)
                # Slightly downward/opposite-twisted projected petioles, no mirror-symmetric rows.
                ln=rng.uniform(.126,.195)*S*(.67+.35*math.sin((u+.12)*math.pi))*(.85 if sp==1 else 1.)
                e=pm+d*ln
                if min(e)<5 or max(e)>S-5:continue
                src=leaves[rng.choices([0,1],weights=[.72,.28])[0]] if sp==0 else leaves[2]
                bake_leaf(canvas,N,src,pm,e,rng.uniform(.43,.61),rng.uniform(.86,1.09),rng.uniform(-.47,.43))
            end=axis(.99);start=axis(.88);ex=end+fwd*rng.uniform(.047,.084)*S
            if min(ex)>4 and max(ex)<S-5:bake_leaf(canvas,N,leaves[0 if sp==0 else 2],start,ex,.49,rng.uniform(.93,1.04))
        x=n%2*S;y=n//2*S;atlas.paste(canvas,(x,y));outN[y:y+S,x:x+S]=N
    write(role,atlas,.56 if sp==0 else .64,outN)
make_shoots(180,0);make_shoots(182,1)
for role,idx,rough in [(181,0,.55),(183,3,.46),(184,4,.50),(185,2,.62)]:
    write(role,leaves[idx].resize((512,512),Image.Resampling.LANCZOS),rough)
print('Leaf maps: six cleaned albedo/coverage + normal + roughness layers; UV upper left, cutoff=128.')
