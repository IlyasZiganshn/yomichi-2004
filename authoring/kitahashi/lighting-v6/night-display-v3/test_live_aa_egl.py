"""Small actual Mesa GLES3 shader readback (no browser). Synthetic controlled
coverage geometry; NOT town gameplay, not hardware performance or photo claim."""
from pathlib import Path
import argparse,sys,json,hashlib
import numpy as np
p=argparse.ArgumentParser();p.add_argument('egl_helper',type=Path);p.add_argument('shaders',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
# Reuse the existing independent GL loader/driver compiler, but retain context
# for real framebuffer draws instead of just compile/link.
src=a.egl_helper.read_text().split("out={'version':1",1)[0]
exec(compile(src,str(a.egl_helper),'exec'),globals())
getError=sig(G,'glGetError',U)
genTex=sig(G,'glGenTextures',None,I,C.POINTER(U));bindTex=sig(G,'glBindTexture',None,U,U);texParam=sig(G,'glTexParameteri',None,U,U,I)
texImage=sig(G,'glTexImage2D',None,U,I,I,I,I,I,U,U,P);activeTex=sig(G,'glActiveTexture',None,U)
genFbo=sig(G,'glGenFramebuffers',None,I,C.POINTER(U));bindFbo=sig(G,'glBindFramebuffer',None,U,U);attachTex=sig(G,'glFramebufferTexture2D',None,U,U,U,U,I);fboStatus=sig(G,'glCheckFramebufferStatus',U,U)
use=sig(G,'glUseProgram',None,U);location=sig(G,'glGetUniformLocation',I,U,C.c_char_p);ui=sig(G,'glUniform1i',None,I,I);uf=sig(G,'glUniform1f',None,I,C.c_float);u2=sig(G,'glUniform2f',None,I,C.c_float,C.c_float)
viewport=sig(G,'glViewport',None,I,I,I,I);draw=sig(G,'glDrawArrays',None,U,I,I);read=sig(G,'glReadPixels',None,I,I,I,I,U,U,P);disable=sig(G,'glDisable',None,U);genVAO=sig(G,'glGenVertexArrays',None,I,C.POINTER(U));bindVAO=sig(G,'glBindVertexArray',None,U)
T2=0x0DE1;RGBA=0x1908;U8=0x1401;R16F=0x881A;R8=0x8058;F=0x1406;FB=0x8D40
W,H=144,104
def synth(x,y):
 # Synthetic stage intentionally contains high-contrast inclined actual
 # coverage wires, bright one-pixel geometry detail and isolated sky points.
 sky=np.broadcast_to(np.array([.006,.009,.014]),x.shape+(3,)).copy()
 for xx,yy,intensity in [(14.5,88.5,.82),(27.5,94.5,.22),(43.5,91.5,.53),(7.5,73.5,.12)]:
  sky+=np.exp(-((x-xx)**2+(y-yy)**2)/(2*.30**2))[...,None]*intensity
 roof=(x>85)&(y>5)&(y<83-.27*(x-85))
 wire=((np.abs(y-(13+.57*x)) / np.sqrt(1+.57**2)<.46)&(x<73))|((np.abs(y-(65-.38*x))/np.sqrt(1+.38**2)<.62)&(x<69))|((np.abs(np.sqrt((x-43)**2+(y-6)**2)-34)<.50)&(x<78)&(y>10))
 preciseDetail=roof&(np.abs(((y+.68*x)%12)-6)<.52)
 c=sky;c[roof]=[.10,.065,.036];c[wire]=[1.13,.92,.61];c[preciseDetail]=[1.55,1.08,.61]
 return c,(roof|wire),preciseDetail,wire
yy,xx=np.mgrid[:H,:W];rgb,alpha,_,_=synth(xx+.5,yy+.5);img=np.concatenate([rgb,alpha[...,None]],axis=2).astype('f4')
def tex(internal,fmt,typ,wh,data=None):
 q=U();genTex(1,C.byref(q));bindTex(T2,q)
 for k,v in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(T2,k,v)
 texImage(T2,0,internal,*wh,0,fmt,typ,None if data is None else P(data.ctypes.data));assert getError()==0
 return q
activeTex(0x84C0);scene=tex(R16F,RGBA,F,(W,H),img)
activeTex(0x84C1);meter=tex(R8,RGBA,U8,(1,1),np.zeros((1,1,4),'u1'))
vao=U();genVAO(1,C.byref(vao));bindVAO(vao);disable(0x0B71);disable(0x0BE2)
programs={}
for n in ['v2-exact','shoulder','aa-exact','both']:
 root=a.shaders/('egl-'+n);v=sh(root/'tonemap.vert',0x8B31);f=sh(root/'tonemap.frag',0x8B30);prog=program();attach(prog,v);attach(prog,f);link(prog);status=I();pinfo(prog,0x8B82,C.byref(status));assert status.value
 programs[n]=prog
def render(n,ww,hh,aa):
 activeTex(0x84C2);target=tex(R8,RGBA,U8,(ww,hh));fbo=U();genFbo(1,C.byref(fbo));bindFbo(FB,fbo);attachTex(FB,0x8CE0,T2,target,0);assert fboStatus(FB)==0x8CD5
 prog=programs[n];use(prog);activeTex(0x84C0);bindTex(T2,scene);activeTex(0x84C1);bindTex(T2,meter)
 ui(location(prog,b'scene'),0);ui(location(prog,b'meter'),1);u2(location(prog,b'viewUV'),1.,1.);uf(location(prog,b'exposure'),1/129275.665282975970);uf(location(prog,b'yScreenAA'),aa)
 viewport(0,0,ww,hh);draw(4,0,3);out=np.empty((hh,ww,4),'u1');read(0,0,ww,hh,RGBA,U8,P(out.ctypes.data));assert getError()==0
 return out[:,:,:3].copy()
def tonemap(c,shoulder):
 y=c@np.array([.2126,.7152,.0722]);k=.48;s=np.maximum(y-k,0)
 Y=np.where(y<=k,y,k+(1-k)*(1-(1+s/(.25*(1-k)))**(-.25)) if shoulder else k+s/(1+s/(1-k)))
 rgb=c*(Y/np.maximum(y,1e-8))[...,None];mx=rgb.max(2);f=np.clip((1-Y)/np.maximum(.00001,mx-Y),0,1)
 rgb=np.where((mx>1)[...,None],Y[...,None]+f[...,None]*(rgb-Y[...,None]),rgb)
 return np.clip(np.where(rgb<=.0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055)*255,0,255)
results=[]
for ww,hh in [(W,H),(216,156)]:
 y,x=np.mgrid[:hh,:ww];ref=np.zeros((hh,ww,3));cov=np.zeros((hh,ww));bright=np.zeros_like(cov);wr=np.zeros_like(cov)
 # Physical ideal 12x12 coverage receiver integration at *display* pixel.
 for i in range(12):
  for j in range(12):
   rgb0,alpha0,bright0,wire0=synth((x+(i+.5)/12)*W/ww,(y+(j+.5)/12)*H/hh)
   ref+=rgb0;cov+=alpha0;bright+=bright0;wr+=wire0
 ref/=144;cov/=144;bright/=144;wr/=144
 # All sky points and nearby sky are far from any geometry coverage by construction.
 sky=(x*W/ww<55)&(y*H/hh>72)
 # Flat means every texture sample in the larger-than-filter footprint is
 # exactly the same opaque source RGBA, not a guessed geometric rectangle.
 ix=np.floor((x+.5)*W/ww-.5).astype(int);iy=np.floor((y+.5)*H/hh-.5).astype(int)
 center=img[np.clip(iy,0,H-1),np.clip(ix,0,W-1)]
 flat=center[...,3]==1
 for dx in range(-2,4):
  for dy in range(-2,4):
   flat&=np.all(img[np.clip(iy+dy,0,H-1),np.clip(ix+dx,0,W-1)]==center,axis=2)
 assert flat.any()
 wireedge=(wr>0)&(wr<1)
 brightedge=(bright>0)&(bright<1)
 geomedge=(cov>0)&(cov<1)
 # Use masks for subpixel physical boundaries; report each, not a selective pass claim.
 for aaName,baseName,shoulder in [('aa-exact','v2-exact',False),('both','shoulder',True)]:
  no=render(aaName,ww,hh,0);old=render(baseName,ww,hh,.45);new=render(aaName,ww,hh,.45);target=tonemap(ref,shoulder)
  assert np.array_equal(new[sky],no[sky]),'pure sky altered by AA'
  assert np.array_equal(new[flat],old[flat]),'flat surface altered'
  mae=lambda z,mask:float(abs(z.astype('f4')-target)[mask].mean())
  results.append({'dimensions':[ww,hh],'sourceDimensions':[W,H],'transfer':baseName,'pureSkyPixelCount':int(sky.sum()),'pureSkyAA0Exact':True,'oldSkyChangedVsAA0':int(np.any(old!=no,axis=2)[sky].sum()),'flatSurfaceCount':int(flat.sum()),'flatSurfaceExact':True,'actualRGBA8Readback':True,'wireBoundary':{'pixels':int(wireedge.sum()),'oldMAE':mae(old,wireedge),'newMAE':mae(new,wireedge),'noAAMAE':mae(no,wireedge)},'brightSurfaceBoundary':{'pixels':int(brightedge.sum()),'oldMAE':mae(old,brightedge),'newMAE':mae(new,brightedge),'noAAMAE':mae(no,brightedge)},'allGeometryBoundary':{'pixels':int(geomedge.sum()),'oldMAE':mae(old,geomedge),'newMAE':mae(new,geomedge),'noAAMAE':mae(no,geomedge)}})
r={'status':'SYNTHETIC_ACTUAL_GLES_READBACK','renderer':string(0x1F01).decode(),'GL':string(0x1F02).decode(),'note':'No actual town or browser visual claim; controlled synthetic geometry edge reconstruction, not added visibility. Reference 144 samples per target pixel; actual shader rendered RGBA8 from RGBA16F nearest geometry input, with same live AA uniforms.','results':results,'shaderSHA256':{n:hashlib.sha256((a.shaders/('egl-'+n)/'tonemap.frag').read_bytes()).hexdigest() for n in programs}}
a.out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));term(d)
