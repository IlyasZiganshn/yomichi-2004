"""Compare sky only at identical eye orientations/fov/exposure. No game render,
no geometry or after-effects. The light is the same procedure/position as the
runtime, and lower hemisphere intentionally masked in the sky proof only.
"""
import argparse,numpy as np,gzip,json,math
from PIL import Image,ImageDraw
from pathlib import Path
S=np.array([-.5919413,.7631466,.2592542]);WHITE=np.array([3.791770896,3.4980663,2.849058445]);L=np.array([.2126,.7152,.0722]);S/=np.linalg.norm(S);RADS=.00464257581
P=argparse.ArgumentParser();P.add_argument('old',type=Path);P.add_argument('new',type=Path);P.add_argument('out',type=Path);a=P.parse_args();r=json.loads((a.new/'sky-radiance.json').read_text())
def field(p,w,h):return np.frombuffer(gzip.decompress(p.read_bytes()),'<f2').reshape(h,w,4)[:,:,:3].astype('f4')
old=field(a.old,96,48);new=field(a.new/'sky-display.bin.gz',*r['detail']['size'])
def img(C,gain):
 c=np.maximum(C*gain,0);y=c@L;t=np.maximum(0,y-.48);v=np.where(y<=.48,y,.48+t/(1+t/.52));rgb=c*v[...,None]/np.maximum(1e-8,y[...,None]);mx=rgb.max(-1);f=np.clip((1-v)/np.maximum(1e-8,mx-v),0,1);rgb=np.where((mx>1)[...,None],v[...,None]+(rgb-v[...,None])*f[...,None],rgb);srgb=np.where(rgb>.0031308,1.055*np.power(np.maximum(0,rgb),1/2.4)-.055,12.92*rgb);return np.clip(np.round(srgb*255),0,255).astype('u1')
def sampler(A,n):
 H,W=A.shape[:2];u=((np.arctan2(n[:,:,2],n[:,:,0])/(2*np.pi))%1)*W-.5;v=np.clip(n[:,:,1]*H-.5,0,H-1);i=np.floor(u).astype(int);j=np.floor(v).astype(int);x=(u-i)[...,None];y=(v-j)[...,None];b=np.minimum(H-1,j+1);out=(A[j,i%W]*(1-x)+A[j,(i+1)%W]*x)*(1-y)+(A[b,i%W]*(1-x)+A[b,(i+1)%W]*x)*y;out=np.where((n[:,:,1]>=0)[...,None],out,0.0);dp=n@S;disk=np.clip((dp-math.cos(RADS))/max(1e-8,(1-math.cos(RADS))),0,1);out=out+disk[...,None]*WHITE/(RADS**2);return out
W,H=560,315
p0=[('Aki opening',.035,.051),('Kitahashi gate',1.5685,.044),('Aki reverse',3.16,.064),('Sky proof facing calibrated sun',math.atan2(S[0],-S[2]),math.radians(20))]
out=Image.new('RGB',(W*2,36+len(p0)*(H+22)+45),'#16191e');dr=ImageDraw.Draw(out);dr.text((8,9),'Legacy analytic sky — same camera / 14:30 / fixed EV',fill='white');dr.text((W+8,9),'Measured CC0 sky after solar isolation — same fixed EV',fill='white')
y=np.arange(H);x=np.arange(W);q=math.tan(math.radians(66)/2);gx=(2*(x+.5)/W-1)*q*W/H;gy=(1-2*(y+.5)/H)*q;gain=r['manualGainOld']*1.028;stats=[]
for i,(name,yaw,pitch) in enumerate(p0):
 fw=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]);rt=np.cross(fw,[0,1,0]);rt/=np.linalg.norm(rt);up=np.cross(rt,fw);d=fw+gx[None,:,None]*rt+gy[:,None,None]*up;d=d/np.linalg.norm(d,axis=2,keepdims=True);values=[]
 for j,A in enumerate([old,new]):
  c=sampler(A,d);b=img(c,gain);b[d[:,:,1]<0]=[32,34,38];out.paste(Image.fromarray(b),(j*W,36+i*(H+22)));rad=c[d[:,:,1]>.02];lum=rad@L;values.append({'displayRGBStd':float(b[d[:,:,1]>.02].astype(float).mean(1).std()),'luminanceMedian':float(np.median(lum)),'luminance20_80':np.percentile(lum,[20,80]).tolist()})
 dr.text((9,36+i*(H+22)+H+4),name,fill='#ddd');stats.append({'pose':name,'yaw':yaw,'pitch':pitch,'sameEV':gain,'legacy':values[0],'measured':values[1]})
dr.text((8,out.height-34),'SKY-ONLY comparison; gray lower hemisphere is a mask, not game scene. No browser/gameplay validation.',fill='#ddd');out.save(a.out);(a.out.with_suffix('.json')).write_text(json.dumps(stats,indent=1));print('Sky-only matched swatches',a.out)
