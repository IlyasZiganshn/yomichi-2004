"""Small surfaceless Mesa GLES 3 linker only. Doesn't navigate, allocate scene textures, or render."""
import re,ctypes as C,os,sys,json
from pathlib import Path
E=C.CDLL('libEGL.so.1');G=C.CDLL('libGLESv2.so.2');V=C.c_void_p;I=C.c_int;U=C.c_uint;F=C.c_float;B=C.c_char_p
os.environ.setdefault('EGL_PLATFORM','surfaceless');os.environ.setdefault('LP_NUM_THREADS','1')
def fn(lib,name,out,*args):
 f=getattr(lib,name);f.restype=out;f.argtypes=args;return f
def arr(*x):return (I*len(x))(*x)
di=fn(E,'eglGetDisplay',V,V)(None);major,minor=I(),I();assert fn(E,'eglInitialize',I,V,V,V)(di,C.byref(major),C.byref(minor))
assert fn(E,'eglBindAPI',I,U)(0x30A0);cfg=V();count=I()
assert fn(E,'eglChooseConfig',I,V,V,V,I,V)(di,arr(0x3033,1,0x3040,0x40,0x3038),C.byref(cfg),1,C.byref(count))and count.value
ctx=fn(E,'eglCreateContext',V,V,V,V,V)(di,cfg,None,arr(0x3098,3,0x3038));assert ctx
assert fn(E,'eglMakeCurrent',I,V,V,V,V)(di,None,None,ctx)
def shader(source,typ):
 a=fn(G,'glCreateShader',U,U)(typ);q=B(source.encode());fn(G,'glShaderSource',None,U,I,V,V)(a,1,C.byref(q),None);fn(G,'glCompileShader',None,U)(a);status=I();fn(G,'glGetShaderiv',None,U,U,V)(a,0x8B81,C.byref(status))
 if not status.value:
  m=C.create_string_buffer(10000);fn(G,'glGetShaderInfoLog',None,U,I,V,V)(a,len(m),None,m);raise Exception(m.value)
 return a
def program(v,f):
 p=fn(G,'glCreateProgram',U)();attach=fn(G,'glAttachShader',None,U,U);attach(p,shader(v,0x8B31));attach(p,shader(f,0x8B30));fn(G,'glLinkProgram',None,U)(p);s=I();fn(G,'glGetProgramiv',None,U,U,V)(p,0x8B82,C.byref(s));m=C.create_string_buffer(10000);fn(G,'glGetProgramInfoLog',None,U,I,V,V)(p,len(m),None,m);assert s.value,m.value;return True

# Execute actual exported string expressions, not duplicated test shaders.
import subprocess
os.environ.setdefault('LP_NUM_THREADS','1')
src=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('shader-sources.mjs')),sys.argv[1]],text=True))
result={}
for name,(v,f) in src['programs'].items():
    names=[x.strip() for m in re.finditer(r'uniform\s+(?:highp\s+)?[iu]?sampler\w+\s+([^;]+);',f) for x in m.group(1).split(',')]
    assert len(names)<=16,(name,names)
    result[name]={'linked':program(v,f),'fragmentSamplers':len(names),'names':names}
print(json.dumps({'renderer':fn(G,'glGetString',B,U)(0x1F01).decode(),'vertexGI':src['vertexGI'],'programs':result,'scope':'GLES3 compiler/linker only. No drawing/browser.'},indent=2))
