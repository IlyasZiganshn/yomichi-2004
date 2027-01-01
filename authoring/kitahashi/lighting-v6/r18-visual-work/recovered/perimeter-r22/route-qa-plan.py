import numpy as np,json,heapq,math,collections
from pathlib import Path
P=np.load('perimeter-r22/navigation-source.npz');Q=np.load('perimeter-r22/height-graph.npz');lo=P['lo'];pitch=float(P['pitch']);H,W=P['height'].shape;h=P['height'];free=Q['reach']|(P['old']&P['free']);road=Q['road'];step=.16
# Candidate normal-input waypoints based on exact source road geometry; old
# core start and transfer are kept on its known public street, no QA pose.
sections=[
 ('market crossing old boundary',[[10.6,23.95],[10.625,25.60],[10.625,26.5],[10.625,28.08]]),
 ('southern rear lane loop',[[10.625,28.925],[9.725,28.925],[2.825,36.875],[1.025,48.725],[-1,45.4],[-9.2,44.6],[-19.5,44.2],[-20.24,44.2],[-20.1,38.5],[-18.8,31],[-18.8,28.85],[-10.4,28.85],[-3.4,28.85],[0.75,28.85]]),
 ('central previous stop return and reenter',[[.75,25.85],[.75,24.95],[.75,26.9],[0.75,28.85]]),
 ('west public full loop',[[ -10.4,28.85],[-18.8,28.85],[-18.8,31],[-20.1,38.5],[-20.3,47],[-23.725,55.475],[-35.275,56.375],[-36.775,54.125],[-37.075,44.825],[-40.975,40.625],[-41.275,19.175],[-36.775,19.775],[-33.925,21.275],[-29.275,18.575],[-27.4,18.2],[-26,18.2],[-24.8,18],[-17,18],[-15.2,18]]),
 ('ordinary old-core return',[[-14,18],[-8,18],[-1,18],[1,23.95],[10.6,23.95]])
]
def cell(p):
 x,z=np.floor((np.array(p)-lo)/pitch).astype(int);return int(z),int(x)
def pt(p):return [float(lo[0]+(p[1]+.5)*pitch),float(lo[1]+(p[0]+.5)*pitch)]
def nearest(q):
 a=cell(q)
 if 0<=a[0]<H and 0<=a[1]<W and free[a]:return a
 z,x=a
 opts=[(math.dist(pt((i,j)),q),(i,j))for i in range(max(0,z-8),min(H,z+9))for j in range(max(0,x-8),min(W,x+9))if free[i,j]]
 if not opts:raise RuntimeError(('no physical body-clear cell',q))
 m,k=min(opts);assert m<.85,(q,m);return k
def can(a,b):
 i,j=b;return 0<=i<H and 0<=j<W and free[b] and abs(float(h[a]-h[b]))<=step
def path(a,b):
 g={a:0.};parent={};pq=[(math.dist(a,b),0.,a)]
 while pq:
  _,v,u=heapq.heappop(pq)
  if v!=g[u]:continue
  if u==b:break
  for dy,dx in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
   w=(u[0]+dy,u[1]+dx)
   if not can(u,w):continue
   if dy and dx and not(can(u,(u[0]+dy,u[1])) and can(u,(u[0],u[1]+dx))):continue
   cost=math.hypot(dy,dx)*(1 if road[w] else 1.6);cand=v+cost
   if cand<g.get(w,1e20):g[w]=cand;parent[w]=u;heapq.heappush(pq,(cand+math.dist(w,b),cand,w))
 else:raise RuntimeError(('not connected',pt(a),pt(b)))
 v=b;out=[b]
 while v!=a:v=parent[v];out.append(v)
 return out[::-1]
def straight(a,b):
 n=max(1,int(math.dist(a,b)*3));prev=a
 for t in np.linspace(0,1,n+1):
  q=(int(round(a[0]+t*(b[0]-a[0]))),int(round(a[1]+t*(b[1]-a[1]))))
  if not can(prev,q):return False
  prev=q
 return True
def simplify(Q):
 a=0;out=[Q[0]]
 while a<len(Q)-1:
  b=a+1
  while b+1<len(Q) and math.dist(Q[a],Q[b+1])*pitch<2.8 and straight(Q[a],Q[b+1]):b+=1
  out.append(Q[b]);a=b
 return out
goals=[];prev=None
for label,pts in sections:
 for i,q in enumerate(pts):
  a=nearest(q)
  if prev is None:prev=a;goals.append({'x':pt(a)[0],'z':pt(a)[1],'section':label});continue
  Pth=path(prev,a)
  for v in simplify(Pth)[1:]:
   x,z=pt(v);goals.append({'x':x,'z':z,'section':label})
  prev=a
print(len(goals),'waypoints physical path length',sum(math.dist([a['x'],a['z']],[b['x'],b['z']])for a,b in zip(goals,goals[1:])))
Path('perimeter-r22/ordinary-route-goals.json').write_text(json.dumps({'goals':goals,'sections':[x[0]for x in sections],'scope':'planned actual input control from source grid. Not proof of actual movement.'},indent=2))
