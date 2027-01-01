from bark_probe import *
from collections import Counter

def cross_surface(T,bi):
 lo=T.min((0,1))-.001;hi=T.max((0,1))+.001;B,bm=triangles(bi,lo,hi);mn=B.min(1);mx=B.max(1);rows=[]
 for i,a in enumerate(T):
  ll=a.min(0);hh=a.max(0);k=np.where(((mn<=hh+1e-7)&(mx>=ll-1e-7)).all(1))[0]
  if not len(k):continue
  cr=segment_triangles(a,B[k])+segment_triangles_reverse(a,B[k]);by={}
  for b,p in cr:by.setdefault(b,[]).append(p)
  for b,pts in by.items():
   if len(pts)<2:continue
   pts=np.array(pts);length=max(np.linalg.norm(pts[:,None]-pts[None,:],axis=2).ravel())
   if length<.0005:continue
   rows.append((i,str(bm[k[b]]),float(length),pts.mean(0).tolist()))
 return rows
if __name__=='__main__':
 T,ids=tree_bark(6);r={}
 for b in [523,522,525]:
  rs=cross_surface(T,b);r[b]=rs;print('building',b,'cross pairs',len(rs),'source bark faces',len(set(x[0] for x in rs)),Counter(x[1] for x in rs),flush=True)
 Path('aki-bark-r17/bark-exact-original.json').write_text(json.dumps(r))
