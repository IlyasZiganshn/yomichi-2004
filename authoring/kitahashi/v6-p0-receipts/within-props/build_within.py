"""Exact source-aware within-owner contacts on three licensed R3 GLBs.
Preserve all source texture/PBR bindings, gameplay coordinates and materials.
Only local contact topology or proven outward closed-component culling."""
from examine_pairs import *
from collections import defaultdict,Counter
import struct,hashlib,copy
from pathlib import Path
P=Path(__file__).resolve().parent;OUT=P/'export';SHA=lambda b:hashlib.sha256(b).hexdigest()
def pack(j,b):
 j['buffers'][0]['byteLength']=len(b);raw=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();raw+=b' '*((-len(raw))%4);bb=bytes(b)+b'\0'*((-len(b))%4)
 return struct.pack('<4sIIII',b'glTF',2,28+len(raw)+len(bb),len(raw),0x4e4f534a)+raw+struct.pack('<II',len(bb),0x004e4942)+bb
def append(j,b,A,atype,component,target,extents=False):
 x=np.asarray(A);b.extend(b'\0'*((-len(b))%4));off=len(b);raw=x.tobytes();b.extend(raw)
 l=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(raw),'target':target})
 a={'bufferView':l,'componentType':component,'count':len(x),'type':atype}
 if extents:q=x.reshape(len(x),-1);a['min']=q.min(0).astype(float).tolist();a['max']=q.max(0).astype(float).tolist()
 i=len(j['accessors']);j['accessors'].append(a);return i
def index(j,b,I):
 dt=np.dtype('<u2' if I.max()<65536 else '<u4');return append(j,b,I.astype(dt).ravel(),'SCALAR',5123 if dt.itemsize==2 else 5125,34963)
def decoded(j,b,i):
 q=j['accessors'][i];x=acc(j,b,i);dt=x.dtype;x=x.astype('f8')
 if q.get('normalized') and np.issubdtype(dt,np.integer):x=np.clip(x/np.iinfo(dt).max,-1,1)
 return x
def dedup(poly):
 if len(poly)<2:return poly
 return poly[np.linalg.norm(poly-np.roll(poly,1,axis=0),axis=1)>1e-10]
def half(poly,T,a,b,inside):
 if len(poly)==0:return poly
 e=b-a;xy=poly@T;d=e[0]*(xy[:,1]-a[1])-e[1]*(xy[:,0]-a[0]);d=d if inside else -d
 out=[]
 for i in range(len(poly)):
  j=(i+1)%len(poly);x,y=poly[i],poly[j];u,v=d[i],d[j];aok=u>=-1e-12;bok=v>=-1e-12
  if aok:out.append(x)
  if aok!=bok:out.append(x+(y-x)*(u/(u-v)))
 return dedup(np.array(out)) if out else np.empty((0,3))
def cut(poly,T,C):
 # C already lies inside projected target face and near-plane band. Make CCW.
 if signed(C)<0:C=C[::-1].copy()
 C=dedup(C)
 if len(C)<3 or poly_area(C)<1e-11:return [poly],0.
 inter=poly
 for a,b in zip(C,np.roll(C,-1,axis=0)):
  inter=half(inter,T,a,b,True)
  if len(inter)<3:return [poly],0.
 area=poly_area(inter@T)
 if area<1e-11:return [poly],0.
 pieces=[];rem=poly
 for a,b in zip(C,np.roll(C,-1,axis=0)):
  outside=half(rem,T,a,b,False)
  if len(outside)>=3 and poly_area(outside@T)>1e-11:pieces.append(outside)
  rem=half(rem,T,a,b,True)
  if len(rem)<3:break
 assert abs(poly_area(poly@T)-area-sum(poly_area(x@T) for x in pieces))<1e-8
 return pieces,area
def clip_face(world,entries):
 axes=entries[0]['uv'];assert all(tuple(v['uv'])==tuple(axes) for v in entries)
 T=world[:,axes].astype('f8');pieces=[np.eye(3)];removed=0
 for r in entries:
  C=np.array(r['nearPoly'],'f8');pp=[]
  for x in pieces:
   y,d=cut(x,T,C);removed+=d;pp.extend(y)
  pieces=pp
  if not pieces:break
 if removed<1e-11:return None,0
 ws=[]
 for x in pieces:
  for i in range(1,len(x)-1):
   q=x[[0,i,i+1]]
   if poly_area(q@T)>1e-10:ws.append(q)
 loss=poly_area(T)-removed-sum(poly_area(q@T) for q in ws)
 assert abs(loss)<1e-8,(loss,removed)
 n=cross(world[None])[0][0];area=removed/abs(n[entries[0]['ax']])
 return ws,area
def emit_fragments(j,b,original,mesh,q,I,frags):
 if not frags:return
 fs=np.array([f for f,w in frags]);W=np.array([w for f,w in frags]);assert W.min()>-1e-7 and abs(W.sum(2)-1).max()<1e-8
 A={}
 for k,x in q['attributes'].items():
  data=decoded(j,original,x);a=np.einsum('nij,njk->nik',W,data[I[fs]])
  if k=='NORMAL':a/=np.maximum(np.linalg.norm(a,axis=2,keepdims=True),1e-15)
  a=a.reshape(-1,a.shape[-1]).astype('<f4');A[k]=append(j,b,a,j['accessors'][x]['type'],5126,34962,k=='POSITION')
 p={k:copy.deepcopy(v) for k,v in q.items() if k not in ('attributes','indices')};p['attributes']=A;p['indices']=index(j,b,np.arange(len(frags)*3).reshape(-1,3));j['meshes'][mesh]['primitives'].append(p)
def make_clips(mid,j,b,d,pairs):
 selected=defaultdict(lambda:defaultdict(list));logs=[]
 for key in pairs:
  g=pairs[key]
  if g['model']!=mid:continue
  a=g['matA'];c=g['matB']
  for r in g['rows']:
   # Authentic decal / placard layers: resolve entire measured near overlap,
   # not only the exact portion, while retaining original textured owner.
   if mid=='ky-capsule' or key=='45':
    if not r['same']:continue
    target=c if mid=='ky-capsule' else a;face=r['j'] if mid=='ky-capsule' else r['i']
   elif key=='38':
    # Same winding bottle texture priority trims underlying shelf; opposing
    # contacts remove only downward bottle underside where real opaque shelf
    # occupies the shared area. Shelf itself remains continuous.
    if r['exactArea']<1e-10:continue
    target=a if r['same'] else c;face=r['i'] if r['same'] else r['j']
    if not r['same']:assert r['nA'][1]>.9999 and r['nB'][1]<-.9999
   else:continue
   selected[target][face].append(r)
 original=bytes(b);m0=copy.deepcopy(j['materials']);img=copy.deepcopy(j.get('images'));pp=list(prims(j,original))
 for n,me,pi,q,P0,I,T,M in pp:
  midx=q['material'];faces=selected.get(midx)
  if not faces:continue
  gone=np.zeros(len(I),bool);frags=[];area=0.
  for i,entries in sorted(faces.items()):
   ws,ar=clip_face(d[midx]['T'][i],entries)
   if ws is None:continue
   gone[i]=True;frags.extend((i,w) for w in ws);area+=ar
  assert gone.any()
  q['indices']=index(j,b,I[~gone]);emit_fragments(j,b,original,me,q,I,frags)
  logs.append({'material':midx,'label':m0[midx]['name'],'sourceFaces':len(I),'removedSourceFaces':int(gone.sum()),'retainedFragments':len(frags),'cutAreaM2':float(area)})
 assert j['materials']==m0 and j.get('images')==img and bytes(b[:len(original)])==original
 return logs
def closed_components(T,selected):
 ed=defaultdict(list);parent=list(range(len(T)))
 def root(i):
  while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def join(i,j):
  i,j=root(i),root(j);parent[j]=i
 for i,t in enumerate(T):
  vv=[tuple(np.round(p.astype('f8'),6)) for p in t]
  for u,v in zip(vv,vv[1:]+vv[:1]):ed[tuple(sorted((u,v)))].append((i,u,v))
 for rr in ed.values():
  for o in rr[1:]:join(rr[0][0],o[0])
 comp=defaultdict(list);cert=[]
 for i in range(len(T)):comp[root(i)].append(i)
 for k in sorted(set(root(x) for x in selected)):
  f=comp[k];ed0=[rr for rr in ed.values() if root(rr[0][0])==k]
  assert all(len(rr)==2 and (rr[0][1],rr[0][2])==(rr[1][2],rr[1][1]) for rr in ed0)
  z=T[f];c=z.reshape(-1,3).mean(0);z=z-c;volume=float(np.sum(np.einsum('ij,ij->i',z[:,0],np.cross(z[:,1],z[:,2])))/6)
  assert volume>0
  cert.append({'faces':len(f),'twoSidedWeldedEdges':len(ed0),'positiveOutwardVolumeM3':volume,'selectedFaces':len(set(f)&selected)})
 return cert
def gate(j,b,d,pairs):
 g=pairs['14'];rows=[r for r in g['rows'] if r['exact']]
 assert len(rows)==60 and all(not r['same'] and np.dot(r['nA'],r['nB'])<-.999999 and abs(r['dA']+r['dB'])<1e-6 for r in rows)
 original=bytes(b);logs=[]
 for mi,key in [(1,'i'),(2,'j')]:
  ss={r[key] for r in rows};p=d[mi];cert=closed_components(p['localT'],ss)
  q=j['meshes'][0]['primitives'][p['prim']];I=p['indices'];sel=np.zeros(len(I),bool);sel[list(ss)]=True
  q0=copy.deepcopy(q);q['indices']=index(j,b,I[~sel]);m=copy.deepcopy(j['materials'][mi]);assert m.get('doubleSided') is True
  m['doubleSided']=False;m['name']=m['name']+' | exact closed contact face';midx=len(j['materials']);j['materials'].append(m)
  q0['material']=midx;q0['indices']=index(j,b,I[sel]);j['meshes'][0]['primitives'].append(q0)
  logs.append({'material':mi,'localizedMaterialIndex':midx,'selectedFaces':len(ss),'closedOutwardComponents':cert,'positionNormalUVAccUnchanged':True})
 assert bytes(b[:len(original)])==original
 return {'strictOpposedPairCount':len(rows),'maxPlaneDiffM':max(abs(r['dA']+r['dB']) for r in rows),'maxDot':float(max(np.dot(r['nA'],r['nB']) for r in rows)),'localized':logs}
if __name__=='__main__':
 pairs=json.load(open(P/'pairs.json'));proof=[]
 for mid in ('ky-capsule','ky-vending','kitahashi-gate'):
  j,b,d=data(mid);src=R/mods[mid];out=OUT/mods[mid];out.parent.mkdir(parents=True,exist_ok=True);m0=len(j['materials']);p0=sum(len(m['primitives']) for m in j['meshes'])
  decision=gate(j,b,d,pairs) if mid=='kitahashi-gate' else make_clips(mid,j,b,d,pairs)
  raw=pack(j,b);out.write_bytes(raw);proof.append({'model':mid,'path':mods[mid],'sourceSHA256':SHA(src.read_bytes()),'outputSHA256':SHA(raw),'bytes':len(raw),'sourcePrimitives':p0,'outputPrimitives':sum(len(m['primitives']) for m in j['meshes']),'sourceMaterials':m0,'outputMaterials':len(j['materials']),'decision':decision});print(mid,decision if mid!='kitahashi-gate' else {k:v for k,v in decision.items() if k!='localized'},SHA(raw),flush=True)
 (P/'build-proof.json').write_text(json.dumps({'assets':proof,'noPlacementMutation':True,'noGameplayMutation':True},indent=2)+'\n')
