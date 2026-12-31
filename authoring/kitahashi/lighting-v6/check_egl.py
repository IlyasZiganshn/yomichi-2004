#!/usr/bin/env python3
"""Low-memory independent actual GLES3 shader compile/link with Mesa surfaceless EGL.
Not a browser/gameplay, not hardware performance or WebGL validation claim."""
from pathlib import Path
import ctypes as C,os,sys,json
os.environ.setdefault('EGL_PLATFORM','surfaceless');os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1');os.environ.setdefault('LP_NUM_THREADS','1')
E=C.CDLL('libEGL.so.1');G=C.CDLL('libGLESv2.so.2');I=C.c_int;U=C.c_uint;P=C.c_void_p

def sig(lib,n,ret,*args):f=getattr(lib,n);f.restype=ret;f.argtypes=args;return f
getDisplay=sig(E,'eglGetDisplay',P,P);initialize=sig(E,'eglInitialize',U,P,C.POINTER(I),C.POINTER(I));choose=sig(E,'eglChooseConfig',U,P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I));bind=sig(E,'eglBindAPI',U,U);create=sig(E,'eglCreateContext',P,P,P,P,C.POINTER(I));pbuffer=sig(E,'eglCreatePbufferSurface',P,P,P,C.POINTER(I));makeCurrent=sig(E,'eglMakeCurrent',U,P,P,P,P);err=sig(E,'eglGetError',U);term=sig(E,'eglTerminate',U,P)
d=getDisplay(None);major=I();minor=I();assert d and initialize(d,C.byref(major),C.byref(minor)),hex(err());assert bind(0x30A0)
attrs=(I*13)(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3025,24,0x3038);config=P();num=I();assert choose(d,attrs,C.byref(config),1,C.byref(num)) and num.value==1,hex(err());ctx=create(d,config,None,(I*3)(0x3098,3,0x3038));surface=pbuffer(d,config,(I*5)(0x3057,4,0x3056,4,0x3038));assert ctx and surface and makeCurrent(d,surface,surface,ctx),hex(err())
shader=sig(G,'glCreateShader',U,U);source=sig(G,'glShaderSource',None,U,I,C.POINTER(C.c_char_p),C.POINTER(I));compile_=sig(G,'glCompileShader',None,U);sinfo=sig(G,'glGetShaderiv',None,U,U,C.POINTER(I));slog=sig(G,'glGetShaderInfoLog',None,U,I,C.POINTER(I),C.c_char_p);program=sig(G,'glCreateProgram',U);attach=sig(G,'glAttachShader',None,U,U);link=sig(G,'glLinkProgram',None,U);pinfo=sig(G,'glGetProgramiv',None,U,U,C.POINTER(I));plog=sig(G,'glGetProgramInfoLog',None,U,I,C.POINTER(I),C.c_char_p);delete=sig(G,'glDeleteProgram',None,U);deleteS=sig(G,'glDeleteShader',None,U);string=sig(G,'glGetString',C.c_char_p,U);geti=sig(G,'glGetIntegerv',None,U,C.POINTER(I));act=sig(G,'glGetActiveUniform',None,U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p)

def sh(path,kind):
 data=path.read_bytes();s=shader(kind);src=C.c_char_p(data);length=I(len(data));source(s,1,C.byref(src),C.byref(length));compile_(s);status=I();sinfo(s,0x8B81,C.byref(status));n=I();sinfo(s,0x8B84,C.byref(n));log=C.create_string_buffer(max(1,n.value));slog(s,len(log),None,log);assert status.value,f'{path.name}: {log.value.decode()}';return s
out={'version':1,'renderer':string(0x1F01).decode(),'versionGL':string(0x1F02).decode(),'checks':[]};root=Path(sys.argv[1]);maxTex=I();geti(0x8872,C.byref(maxTex));out['maxFragmentUnits']=maxTex.value
# GL types sampler2D, shadow, array/int etc
sampler={0x8B5E,0x8B5F,0x8B60,0x8B62,0x8DC1,0x8DC4,0x8DC5,0x8DCA,0x8DCB,0x8DCF,0x8DD2,0x8DD3,0x8DD4,0x8DD7}
for v in sorted(root.glob('*.vert')):
 f=v.with_suffix('.frag');a=sh(v,0x8B31);b=sh(f,0x8B30);p=program();attach(p,a);attach(p,b);link(p);status=I();pinfo(p,0x8B82,C.byref(status));n=I();pinfo(p,0x8B84,C.byref(n));log=C.create_string_buffer(max(1,n.value));plog(p,len(log),None,log);assert status.value,f'{v.name}: {log.value.decode()}'
 n=I();pinfo(p,0x8B86,C.byref(n));uniforms=[]
 for j in range(n.value):
  buf=C.create_string_buffer(512);size=I();type_=U();act(p,j,len(buf),None,C.byref(size),C.byref(type_),buf)
  if type_.value in sampler:uniforms.append(buf.value.decode())
 out['checks'].append({'program':v.stem,'status':'PASS','activeSamplers':uniforms,'samplerCount':len(uniforms)});delete(p);deleteS(a);deleteS(b)
term(d);print(json.dumps(out,indent=2))
