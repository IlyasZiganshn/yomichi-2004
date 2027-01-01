"""Physical enamel sign, five genuinely extruded, font-derived glyphs. Does not replace wall photographs or use a runtime canvas."""
import json,ctypes as C, ctypes.util as U
import numpy as np
from pathlib import Path
from fabricator import tx
def geosmesh(rings):
 L=C.CDLL(U.find_library('geos_c'));P=C.c_void_p;I=C.c_int;D=C.c_double;IP=C.POINTER(I);DP=C.POINTER(D);PP=C.POINTER(P)
 def fn(k,params,ret):g=getattr(L,k);g.argtypes=params;g.restype=ret;return g
 ini=fn('GEOS_init_r',[],P);fin=fn('GEOS_finish_r',[P],None);h=ini();rs=fn('GEOSWKTReader_create_r',[P],P)(h);read=fn('GEOSWKTReader_read_r',[P,P,C.c_char_p],P);dc=fn('GEOSConstrainedDelaunayTriangulation_r',[P,P],P);cnt=fn('GEOSGetNumGeometries_r',[P,P],I);get=fn('GEOSGetGeometryN_r',[P,P,I],P);ex=fn('GEOSGetExteriorRing_r',[P,P],P);cs=fn('GEOSGeom_getCoordSeq_r',[P,P],P);xy=fn('GEOSCoordSeq_getXY_r',[P,P,C.c_uint,DP,DP],I);destroy=fn('GEOSGeom_destroy_r',[P,P],None);rd=fn('GEOSWKTReader_destroy_r',[P,P],None)
 R=[np.asarray(q,'f8') for q in rings]
 def inside(p,r):
  x,y=p;Y=r[:,1];a=Y>y;b=np.roll(a,-1);valid=a!=b;x1=r[:,0];x2=np.roll(x1,-1);y2=np.roll(Y,-1)
  return np.count_nonzero(x< x1[valid]+(y-Y[valid])*(x2[valid]-x1[valid])/(y2[valid]-Y[valid]))%2==1
 containers=[[j for j,r in enumerate(R)if j!=i and inside(q[0],r)]for i,q in enumerate(R)]
 tri=[]
 for i,q in enumerate(R):
  if len(containers[i])%2!=0:continue
  ix=[i]+[j for j in range(len(R))if i in containers[j] and len(containers[j])==len(containers[i])+1];wkt='POLYGON ('+','.join('('+','.join(f'{p[0]} {p[1]}' for p in list(R[j])+[R[j][0]])+')' for j in ix)+')';a=read(h,rs,wkt.encode());assert a;ret=dc(h,a);assert ret
  for j in range(cnt(h,ret)):
   c=cs(h,ex(h,get(h,ret,j)));t=[]
   for v in range(3):
    x,y=D(),D();assert xy(h,c,v,C.byref(x),C.byref(y));t.append([x.value,y.value])
   tri.append(t)
  destroy(h,ret);destroy(h,a)
 rd(h,rs);fin(h);return np.array(tri)
def lettering(h):
 j=json.loads((Path(__file__).resolve().parent/'sign/komatsu-glyphs.json').read_text());w=h.w;mi=len(w.j['materials']);w.j['materials'].append({'name':'Komatsu / indigo-green raised stove-enamel lettering','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.020,.079,.062,1.0],'metallicFactor':.05,'roughnessFactor':.56}})
 for i,ch in enumerate(j['title']):
  rings=[np.asarray(r)*.000476+[.002+i*.560,3.108] for r in j['glyphs'][ch]];cap=geosmesh(rings);verts=[];ns=[]
  def face(t):
   t=np.asarray(t,'f8');n=np.cross(t[1]-t[0],t[2]-t[0]);n/=max(1e-9,np.linalg.norm(n));verts.extend(t.tolist());ns.extend([n.tolist()]*3)
  for t in cap:
   tri=np.column_stack([t,np.full(3,.096)]);tri=tri if np.cross(tri[1]-tri[0],tri[2]-tri[0])[2]>0 else tri[[0,2,1]];face(tri)
  for r in rings:
   for a,b in zip(r,np.roll(r,-1,axis=0)):
    p=[a[0],a[1],.092];q=[b[0],b[1],.092];v=[b[0],b[1],.096];u=[a[0],a[1],.096];face([p,q,v]);face([p,v,u])
  p=np.array(verts,'f4');role='Original 4 mm enamel relief spelling 小松青果店; derived from licensed font outlines';rec=['Noto Serif CJK JP Bold (SIL OFL 1.1)',role,ch];m={'P':p,'N':np.array(ns,'f4'),'uv':np.zeros((len(p),2),'f4'),'I':np.arange(len(p),dtype='i4').reshape(-1,3),'col':None,'_source':rec};h.raws[mi].append(m);h.record[(role,ch)]+=len(m['I'])
