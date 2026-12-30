"""Compile scanned, metre-scaled asphalt and authored civil surface masks.
No photographic backgrounds, embedded light, random screen effects or CDN.
Input public CC0 Poly Haven scan maps; only generated game maps go in Pages.
"""
from pathlib import Path
import json,math,hashlib
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;SRC=HERE/'source';DST=HERE/'pack';DST.mkdir(exist_ok=True)
scans=[('asphalt_04',4.,'Jenelle van Heerden, Sergej Majboroda'),('asphalt_02',3.,'Rob Tuytel')]
out=[]
for i,(name,meters,author) in enumerate(scans):
 maps=[Image.open(SRC/(name+'-'+k+'.jpg')).convert('RGB') for k in ['Diffuse','nor_gl','Rough']]
 target=1024
 maps[0].resize((target,target),Image.Resampling.LANCZOS).save(DST/f'surface{i}-color.webp',quality=88,method=6)
 # Renormalize tangent normal after area resampling rather than interpolating only R/G independently.
 normal=np.asarray(maps[1].resize((target,target),Image.Resampling.BOX),dtype=np.float32)/127.5-1
 normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-6)
 outMap=np.empty((target,target,3),np.uint8);outMap[:,:,:2]=np.clip(np.rint((normal[:,:,:2]*.5+.5)*255),0,255).astype(np.uint8)
 outMap[:,:,2]=np.asarray(maps[2].convert('L').resize((target,target),Image.Resampling.BOX))
 Image.fromarray(outMap).save(DST/f'surface{i}-nrough.webp',lossless=True,method=6)
 meta=json.loads((SRC/(name+'.json')).read_text())
 out.append({'id':name,'author':author,'license':'CC0 1.0 Universal','url':'https://polyhaven.com/a/'+name,'real_width_metres':meters,
             'source':[{'channel':t,**meta[t]['2k']['jpg'],'sha256':hashlib.sha256((SRC/(name+'-'+t+'.jpg')).read_bytes()).hexdigest()}for t in ('Diffuse','nor_gl','Rough')]})
# The mask is a ground-space civil plan, NOT a baked photograph or lightmap.
# R stores metric signed distance to actual utility patch polygon edges;
# G admits aged fractured aggregate near road shoulders/separate settlements;
# B stores directionless field variation from the *measured* scan's coarse albedo.
n=1024;X0,Z0=-23,-76;W,H=46,112
z,x=np.meshgrid(np.arange(n),np.arange(n),indexing='ij');x=X0+(x+.5)/n*W;z=Z0+(z+.5)/n*H
def polygon_distance(poly):
    dist=np.full(x.shape,1e8);odd=np.zeros(x.shape,bool)
    for a,b in zip(poly,poly[1:]+poly[:1]):
        x0,z0=a;x1,z1=b;dx,dz=x1-x0,z1-z0
        p=np.clip(((x-x0)*dx+(z-z0)*dz)/max(1e-7,dx*dx+dz*dz),0,1)
        dist=np.minimum(dist,(x-x0-p*dx)**2+(z-z0-p*dz)**2)
        if dz:odd^=((z0>z)!=(z1>z))&(x<(x0+dx*(z-z0)/dz))
    return np.where(odd,-np.sqrt(dist),np.sqrt(dist))
# Typical rather than mechanically uniform: a later house utility trench with
# hand-sawn ends; repaired edge at shop frontage; a small mill-and-fill cut.
cuts=[[(.82,9.18),(.92,8.98),(2.89,8.95),(2.91,7.93),(.39,7.96),(.28,8.15),(.25,13.57),(.82,13.56)],
      [(-2.96,-1.8),(-1.93,-1.73),(-1.99,-6.25),(-2.9,-6.33)],
      [(-2.92,-20.48),(-.86,-20.46),(-.78,-21.5),(-2.92,-21.58)],
      [(-.55,-34.51),(2.86,-34.55),(2.85,-35.34),(-.55,-35.33)],
      [(-1.95,-43.38),(-.28,-43.64),(.14,-42.37),(-1.64,-42.01)],
      [(-13.74,-52.6),(-13.03,-52.66),(-12.78,-48.38),(-13.56,-48.35)],
      [(-5.97,-63.1),(-5.43,-63.13),(-5.41,-60.43),(-5.98,-60.39)]]
d=np.minimum.reduce([polygon_distance(p) for p in cuts])
def ss(a,b,t): t=np.clip((t-a)/(b-a),0,1);return t*t*(3-2*t)
old=np.zeros_like(x)
for cx,cz,sx,sz,angle in [(-1.68,8.2,2.75,7.3,-.17),(1.52,-3.3,1.5,5.4,.21),(-1.02,-16.3,1.7,4.,0),(1.8,-27.4,2.65,5.45,-.27),(-.32,-40.57,2.35,3.7,.4),(1.8,-54.5,2.9,7.5,.31),(-12.5,-50.2,2.35,6.7,0),(-7.8,-62.,7.,1.75,0),(-.6,20.1,3.,5.,0)]:
 dx=x-cx;dz=z-cz;u=(math.cos(angle)*dx+math.sin(angle)*dz)/sx;v=(-math.sin(angle)*dx+math.cos(angle)*dz)/sz;old=np.maximum(old,1-ss(.45,1,u*u+v*v))
# Fine tonal variation from actual asphalt 04 low spatial frequency field;
# allow its metre-scale color structure to read at street scale, not white noise.
B=np.asarray(Image.open(SRC/'asphalt_04-Diffuse.jpg').convert('L').resize((45,45),Image.Resampling.BOX).resize((n,n),Image.Resampling.BICUBIC),dtype=float)
B=np.clip(.5+(B-np.mean(B))/54,0,1)
mask=np.stack([.5+np.clip(d,-.75,.75)/1.5,old,B],-1)
Image.fromarray(np.rint(np.clip(mask,0,1)*255).astype(np.uint8)).save(DST/'civil-field.webp',lossless=True,method=6)
(DST/'MATERIAL-SOURCES.json').write_text(json.dumps({'sources':out,'license':'https://creativecommons.org/publicdomain/zero/1.0/','notes':'Area resampled from 2k to 1k, normal vectors renormalized, roughness packed with XY. Ages/utility reinstatements authored separately in world space. Attribution is courtesy; all source scans CC0.'},indent=2)+'\n')
print([(p.name,p.stat().st_size)for p in DST.iterdir()])
