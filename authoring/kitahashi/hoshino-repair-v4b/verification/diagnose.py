from pathlib import Path
import json, numpy as np,gzip,sys,argparse
from collections import Counter
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'authoring'));from model_parts import MGLB,rmat
A=argparse.ArgumentParser();A.add_argument('--baseline',type=Path,required=True);A.add_argument('--semantic',type=Path,required=True);A.add_argument('--mounted',type=Path,required=True);A.add_argument('--glb',type=Path,required=True);A.add_argument('--out',type=Path,required=True);A.add_argument('--before',action='store_true');a=A.parse_args();D=a.semantic;N=json.loads((D/'names.json').read_text());rm=set(json.loads((a.mounted/'manifests/architecture-removals.json').read_text())['objectNames'])
if not a.before:rm.update([N[i]for i in [243,*range(297,304)]])
ids=np.frombuffer(gzip.decompress((D/'ids.u16.gz').read_bytes()),'<u2');gt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);W=np.array([3.67,0,7.3]);R=rmat(-90);native=[];L=[];G=[];raw=MGLB(a.glb)
def add(t,name,mode=0):
 if len(t):L.append(name);native.append(np.full(len(t),len(L)-1,'i4'));G.append(t)
with gzip.open(a.baseline/'scene.bin.gz','rb')as f:
 for j in range(0,len(ids),4096):
  ix=ids[j:j+4096];data=f.read(84*len(ix));v=np.frombuffer(data,gt).reshape(-1,3);mask=np.isin(ix,[k for k,n in enumerate(N)if n.startswith('E1 Hoshino')and n not in rm])
  for i in np.unique(ix[mask]):
   g=v[ix==i];ok=g['flag'][:,0]>=0
   if ok.any():y=g['p'][ok];add((y-W)@R,'native-'+str(i)+'/'+N[i])
for q in raw.meshes():
 m=raw.j['materials'][q['m']];name=m.get('name');add(q['P'][q['I']],'new/'+name)
T=np.concatenate(G);labs=np.concatenate(native);V=T[:,0];B=T[:,1]-V;C=T[:,2]-V;mn=T.min(1);mx=T.max(1)
L=np.asarray(L,dtype=object)
def trace(p,q):
 d=np.array(q)-p;lo=np.minimum(p,q)-.00001;hi=np.maximum(p,q)+.00001;k=np.array([0,1,2]);axis=int(np.argmax(abs(d)));ks=k[k!=axis];m=(mn[:,ks[0]]<=hi[ks[0]])&(mx[:,ks[0]]>=lo[ks[0]])&(mn[:,ks[1]]<=hi[ks[1]])&(mx[:,ks[1]]>=lo[ks[1]])&(mn[:,axis]<=hi[axis])&(mx[:,axis]>=lo[axis]);ix=np.flatnonzero(m);bb=B[ix];cc=C[ix];ac=V[ix];v=np.cross(np.broadcast_to(d,bb.shape),cc);det=(v*bb).sum(1);r=np.divide(1,det,out=np.full(len(det),np.nan),where=abs(det)>1e-10);os=p-ac;h=np.cross(os,bb);u=(v*os).sum(1)*r;w=(h@d)*r;t=(h*cc).sum(1)*r;s=(u>-1e-5)&(w>-1e-5)&(u+w<=1.00001)&(t>1e-8)&(t<1.000001)
 return [(float(t[x]),L[labs[ix[x]]])for x in sorted(np.flatnonzero(s),key=lambda x:t[x])]
def count(k,rays):
 first=Counter();close8=Counter();close16=Counter();ng=Counter();glassDouble=0;ceilingFirst=0;eg=[]
 for p,q in rays:
  hits=trace(p,q);seen=[]
  for t,n in hits:
   if seen and seen[-1][1]==n and abs(t-seen[-1][0])<.00002:continue
   seen.append((t,n))
  h=seen;d=np.linalg.norm(np.array(q)-p);f=h[0][1]if h else 'clear';first[f]+=1
  if len(h)>1 and (h[1][0]-h[0][0])*d<.008:close8[f+' || '+h[1][1]]+=1
  for i,(t,n)in enumerate(h):
   if i and (t-h[i-1][0])*d<.0016:close16[h[i-1][1]+' || '+n]+=1
  fronts=[x for x in h if 'glass'in x[1].lower()or 'dielectric'in x[1].lower()];ng[len(fronts)]+=1
  if len(fronts)>1 and (fronts[1][0]-fronts[0][0])*d<.008:glassDouble+=1
 return {'samples':len(rays),'first':first,'first_pair_closer_than_8mm':close8,'pairs_sub1p6mm':close16,'glassLayerHistogram':ng,'glassPairsSeparatedByUnder8mm':glassDouble}
def ceiling():
 return [(np.array([x,2.98,z]),np.array([x,3.50,z]))for x in np.linspace(-3.84,3.85,47)for z in np.linspace(-5.40,-.24,45)]
def facade():
 return [(np.array([x,y,.080]),np.array([x,y,-.23]))for x in np.linspace(-4.10,.82,140)for y in np.linspace(.43,3.44,111)]
def window():
 return [(np.array([x,y,.255]),np.array([x,y,-.22]))for x in np.linspace(-3.52,.40,26)for y in np.linspace(.78,1.99,16)]
def doors():
 return [(np.array([x,y,.83]),np.array([x,y,-.41]))for x in np.linspace(1.08,1.85,7)for y in [.36,.91,1.56,1.83]]
out={k:count(k,f())for k,f in [('ceiling',ceiling),('visible_ground_copper',facade),('main_display',window),('ordinary_entrance',doors)]};a.out.write_text(json.dumps(out,indent=2,sort_keys=True,ensure_ascii=False))
for k,v in out.items():print(k,v['samples'],v['glassPairsSeparatedByUnder8mm'],sum(v['first_pair_closer_than_8mm'].values()),v['glassLayerHistogram'],list(v['first'].items())[:6],flush=True)
if not a.before:assert out['main_display']['glassPairsSeparatedByUnder8mm']==0 and out['main_display']['first'].get('clear',0)<=4 and out['main_display']['glassLayerHistogram'].get(1,0)>=300 and out['ordinary_entrance']['first']=={'clear':28}
