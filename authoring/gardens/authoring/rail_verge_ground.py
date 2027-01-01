"""Ground contact evaluator for the actual curve and rail service scene. Metres, Y up."""
import json,math,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent.parent
BR=(P.parent/'branch5/sources') if (P.parent/'branch5/sources').exists() else P/'geometry-source'
def pose(s):
    sign=-1 if s<0 else 1;t=max(0.,abs(s)-34.);a=min(t/150.,math.radians(55));b=max(0.,t-150*math.radians(55))
    return np.array([sign*(34.+150*math.sin(a)+b*math.cos(a)) if t else s,-29.95+sign*(150*(1-math.cos(a))+b*math.sin(a))]),np.array([math.cos(a),math.sin(a)])
def xz(s,q):
    p,d=pose(s);return p+q*np.array([-d[1],d[0]])
def loadscene():
    sources=[BR/'rail-service.json',BR/'northlane.json']
    gg=[]
    for p in sources:gg+=json.load(open(p))['geo']
    vs=[];nm=[];nn=[]
    for q in gg:
        n=np.array(q[1])
        if abs(n[1])<.025:continue
        p=np.array(q[0])
        for tri in [p[:3],p[[0,2,3]]]:
            a,b,c=tri;u=b-a;v=c-a;den=u[0]*v[2]-u[2]*v[0]
            if abs(den)<1e-8:continue
            vs.append(tri);nm.append(q[3]);nn.append(n)
    return np.array(vs),np.array(nm),np.array(nn)
TR,NAMES,NOR=loadscene();A=TR[:,0];U=TR[:,1]-A;V=TR[:,2]-A;DEN=U[:,0]*V[:,2]-U[:,2]*V[:,0]
LO=TR[:,:,[0,2]].min(1);HI=TR[:,:,[0,2]].max(1)
def hits(point):
    point=np.array(point);valid=np.where(np.all(point>=LO-1e-7,axis=1)&np.all(point<=HI+1e-7,axis=1))[0]
    if not len(valid):return []
    dx=point[0]-A[valid,0];dz=point[1]-A[valid,2];a=(dx*V[valid,2]-dz*V[valid,0])/DEN[valid];b=(U[valid,0]*dz-U[valid,2]*dx)/DEN[valid]
    m=(a>=-.00001)&(b>=-.00001)&(a+b<=1.00001);ids=valid[m];ys=A[ids,1]+a[m]*U[ids,1]+b[m]*V[ids,1]
    return sorted([(float(y),str(NAMES[i]),abs(float(NOR[i,1])))for y,i in zip(ys,ids)],reverse=True)
if __name__=='__main__':
 for side in (1,-1):
  for s in [37,44,53,60,68,76,84,94,106,119,134,153,170,181]:
    ss=side*s;out=[]
    for q in [-16,-11,-7,-4,-3,3,4,7,11,16]:
        h=hits(xz(ss,q));y,n,dy=h[0] if h else (-999,'none',0)
        k='terr' if n.startswith('West goods loading terrace')else 'soil' if n.startswith('Higashi soil')else 'land' if n.startswith('Far land')else n.split(' | ')[0][:9]
        out.append(f'{q}:{y:.1f}/{k}/{dy:.1f}')
    print(ss,' '.join(out))
