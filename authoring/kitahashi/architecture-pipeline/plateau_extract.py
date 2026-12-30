"""Decode MLIT/City of Kyoto 2025 Kyoto 3D tile source into individual *pre-2004* buildings for adaptation. Source positions may not match August 2004 facades. Preserve all license and attribution. No address or other unrelated data is retained."""
from adapt import *
from PIL import ImageDraw
from scipy.spatial import ConvexHull
PS=SRC/'plateau';PD=HOME/'survey';PD.mkdir(exist_ok=True);(PD/'picks').mkdir(exist_ok=True)
def data(f):
 g=GLB(f);j=g.j;decode=f.with_name(f.stem+'-decoded');b=f.with_suffix('.b3dm').read_bytes();V,L,F,FB,B,BB=struct.unpack_from('<6I',b,4);ft=json.loads(b[28:28+F]);bt=json.loads(b[28+F+FB:28+F+FB+B]);bl=b[28+F+FB+B:28+F+FB+B+BB];Z=ft['BATCH_LENGTH'];year=np.frombuffer(bl,'<i2',Z,bt['bldg:yearOfConstruction']['byteOffset']);td=json.loads((PS/(f.stem+'-tile.json')).read_text());lat,lon=np.deg2rad([td['lat'],td['lon']]);sl,cl=np.sin(lon),np.cos(lon);st,ct=np.sin(lat),np.cos(lat)
 # glTF y up -> tile ECEF z up; then to local east/up/south.
 C=np.array([[1.,0,0],[0,0,-1],[0,1,0]]);M=np.array([[-sl,cl,0],[ct*cl,ct*sl,st],[st*cl,st*sl,-ct]])@C
 D={}
 for i,m in enumerate(json.loads((decode/'primitives.json').read_text())):
  a={k:np.fromfile(decode/(str(i)+'-'+k+'.bin'),'<f4').reshape(-1,m['sizes'][k]) for k in m['sizes']};I=np.fromfile(decode/(str(i)+'-I.bin'),'<u4').reshape(-1,3);bid=a['_BATCHID'][:,0].astype('i4');part=bid[I[:,0]];assert np.all(bid[I]==part[:,None]);ids=np.unique(part)
  for tag in ids:
   if not 1850<=year[tag]<=2004:continue
   ii=I[part==tag];av,im=np.unique(ii,return_inverse=True);P=a['POSITION'][av]@M.T;N=a.get('NORMAL',np.zeros((len(bid),3)))[av]@M.T;N/=np.maximum(.0001,np.linalg.norm(N,axis=1))[:,None];mat=j['materials'][m['material']];uv=a['TEXCOORD_0'][av] if 'TEXCOORD_0'in a else np.zeros((len(P),2));co=a['COLOR_0'][av,:3] if 'COLOR_0'in a else None
   if co is not None and co.max()>1.1:co=co/255.
   primitive=dict(P=P.astype('f4'),N=N.astype('f4'),uv=uv.astype('f4'),I=im.reshape(-1,3).astype('i4'),col=co,m=m['material']);D.setdefault(int(tag),[]).append(primitive)
 return g,D,year,bt,td
def items(f):
 g,D,Y,bt,t=data(f);out=[]
 for b,m in D.items():
  lo,hi=bounds(m);dy=hi[1]-lo[1];sz=hi-lo;nt=sum(len(q['I'])for q in m);ntx=sum(len(q['I'])for q in m if 'baseColorTexture'in g.j['materials'][q['m']].get('pbrMetallicRoughness',{}));ix=sum(len(q['I']) for q in m if g.j['materials'][q['m']].get('name','').startswith('gion')); 
  if not 3.6<dy<18 or not 5<max(sz[0],sz[2])<37 or not 15<nt<8700 or ntx/nt<.57:continue
  # axes of the principal roof/eaves normal form the rectangular street grid, avoid arbitrary PCA for asymmetrical houses. Collapse equivalent 90-degree rotations.
  acc=0j
  for q in m:
   V=q['P'][q['I']];Ns=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]);area=np.linalg.norm(Ns,axis=1);Ns/=np.maximum(.0001,area)[:,None];v=np.abs(Ns[:,1])<.45;angi=np.arctan2(Ns[:,0],Ns[:,2]);acc+=(area[v]*np.exp(4j*angi[v])).sum()
  angle=float(np.rad2deg(np.angle(acc))/4)
  out.append(dict(id=f.stem+'__'+str(b),file=f.name,tag=int(b),gml_id=bt['gml_id'][b],year=int(Y[b]),size=sz.tolist(),nt=nt,ntx=ntx,gion=ix,angle=round(angle,3),url=t['url'],source=f.stem.split('_')[0],score=round(math.log(ntx+1)+math.log(ix+300)*.3,3)))
 return out
if __name__=='__main__':
 import concurrent.futures
 files=[f for f in PS.glob('kyo*.glb') if (PS/(f.stem+'-decoded')/'primitives.json').exists()]
 with concurrent.futures.ThreadPoolExecutor(3)as e:allm=sum(e.map(items,files),[])
 allm=sorted(allm,key=lambda r:-r['score']);(PD/'catalog.json').write_text(json.dumps(allm,indent=2,ensure_ascii=False));print('catalog',len(allm));print(*[(r['id'],r['year'],r['nt'],np.round(r['size'],1),r['gion'])for r in allm[:24]],sep='\n')
