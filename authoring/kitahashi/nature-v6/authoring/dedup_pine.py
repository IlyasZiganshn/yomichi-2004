"""Remove exclusively exact stacked, coincident or zero-area SOURCE wood faces.
Choose existing oriented UV seam from the downloaded author geometry, no re-sculpting, no vertex deformation and no missing needles."""
import numpy as np,json
from collections import defaultdict,Counter

def cleanup(parts,pivot):
 V=[];UV=[];N=[];M=[];PR=[];local=[];k=0
 for i,(a,f,m,*_)in enumerate(parts):
  idx=f.reshape(-1,3);V.append(a['POSITION'][idx]);UV.append(a.get('TEXCOORD_0',np.zeros((len(a['POSITION']),2)))[idx]);N.append(a['NORMAL'][idx]);M.extend([m['name']]*len(idx));PR.extend([i]*len(idx));local.extend(range(len(idx)))
 T=(np.concatenate(V)-np.asarray(pivot)).astype('<f4');U=np.concatenate(UV);norm=np.concatenate(N);PR=np.array(PR);local=np.array(local);M=np.array(M);raw_area=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);area=np.linalg.norm(raw_area,axis=1);deg=area<1e-12;G=raw_area/np.maximum(area[:,None],1e-20)
 # Repeated faces are exactly coincident in original world coordinates. Never merge merely close faces.
 geom=T.astype('<f4');Q,invv=np.unique(geom.reshape(-1,3),axis=0,return_inverse=True);corners=invv.reshape(-1,3);keys=np.sort(corners,axis=1);uk,first,grp,cnt=np.unique(keys,axis=0,return_index=True,return_inverse=True,return_counts=True);ix=np.argsort(grp,kind='stable');st=np.r_[0,np.cumsum(cnt)]
 dup=np.flatnonzero(cnt>1);dupfaces=np.isin(grp,dup);assert len(dup)==4662
 need=set()
 for h in dup:
  a,b,c=uk[h]
  need|={(a,b),(a,c),(b,c)}
 neighbors=defaultdict(list)
 def edgepair(i,a,b):
  return (min(corners[i,a],corners[i,b]),max(corners[i,a],corners[i,b]))
 def UVN(i,a,b):
  if corners[i,a]>corners[i,b]:a,b=b,a
  return U[i,[a,b]],norm[i,[a,b]]
 def add_neigh(i):
  for a,b in [(0,1),(1,2),(2,0)]:
   key=edgepair(i,a,b)
   if key in need:neighbors[key].append((i,*UVN(i,a,b)))
 for i in np.flatnonzero(~dupfaces&~deg):add_neigh(i)
 chosen=~dupfaces&~deg;report=Counter();scores=[]
 def score(i):
  # The source has explicit dark bark normals. Do not keep a flipped duplicate shell on top of its actual intended source wall.
  nscore=float(np.mean(norm[i]@G[i]));uv_cost=0.;ncost=0.;ns=0
  for a,b in [(0,1),(1,2),(2,0)]:
   E=edgepair(i,a,b);u,n=UVN(i,a,b);candidate=[]
   for j,nu,nn in neighbors.get(E,[]):
    if grp[j]==grp[i] or M[j]!=M[i]:continue
    # Repeat wrapping: same UV offset at both edge endpoints is equivalent.
    d=u-nu;off0=np.round(d.mean(0));uv=float(np.linalg.norm(d-off0,axis=1).mean());nd=float(np.maximum(0.,1-(n*nn).sum(1)).mean())
    candidate.append((uv+nd*.075,uv,nd))
   if candidate:
    _,uv,nd=min(candidate);uv_cost+=uv;ncost+=nd;ns+=1
  # Orient against actual vertex normal first; then prefer existing coherent source UV seam and crease normals.
  return (30*max(-nscore,0.)+(uv_cost+.075*ncost)/max(ns,1),-nscore, -ns, i)
 # Groups with source-connected singletons first, propagate actual retained neighbors into wholly duplicated rings.
 order=sorted(dup,key=lambda h:-sum(bool(neighbors.get(tuple(v)))for v in [(uk[h,0],uk[h,1]),(uk[h,0],uk[h,2]),(uk[h,1],uk[h,2])]))
 for h in order:
  subset=ix[st[h]:st[h+1]];s=subset[~deg[subset]]
  if not len(s):continue
  assert len(set(M[s]))==1 and 'Standardmaterial'in M[s[0]],(h,M[s]);best=min((score(i),int(i))for i in s);i=best[1];chosen[i]=True;add_neigh(i);report['sourceDuplicateGroupsWithVisibleFaces']+=1;report['duplicateConflictingUV']+=int(any(np.max(np.abs(U[i]-U[j]))>1e-5 for j in s if j!=i));report['chosenFaceConsistentWithAuthoredNormal']+=int(np.mean(norm[i]@G[i])>=0);scores.append(float(best[0][0]))
 # Every unique nonzero-area actual SOURCE face survives; all source needle/leaf face geometry untouched.
 expected=np.unique(grp[~deg]);actual=grp[chosen];assert len(actual)==len(expected)and np.array_equal(np.sort(actual),expected);assert not np.any(dupfaces&(np.char.find(M,'wire_143')>=0))
 out=[];proof=[]
 for i,(a,f,m,s,node)in enumerate(parts):
  ids=f.reshape(-1,3);sel=chosen[PR==i];new=ids[sel];u,iv=np.unique(new,return_inverse=True);iv=iv.reshape(-1);assert np.array_equal(u[iv],new.reshape(-1));attrs={k:v[u]for k,v in a.items()};assert all(np.array_equal(v[iv],a[k][new.reshape(-1)])for k,v in attrs.items());out.append((attrs,iv,m,s,node));proof.append(dict(material=m['name'],sourceFaces=len(ids),retainedFaces=len(new),sameSourceFaceCornerValues=True,beforeVertices=len(a['POSITION']),afterVertices=len(u)))
 rec=dict(sourceFaceCount=len(T),zeroAreaFaces=int(sum(deg)),exactCoincidentSourceFaceExtras=int(sum(cnt[cnt>1]-1)),uniqueNondegenerateSourceFaceCount=int(sum(chosen)),retainedTriangles=int(sum(chosen)),allUniqueWorldFaceCoordinatesPreserved=True,allSourceNeedleTrianglesPreserved=int(sum(chosen[np.char.find(M,'wire_143')>=0]))==19008,onlyExactDuplicatesAndZeroAreaRemoved=True,selection='Existing source face with correct face-to-vertex normal orientation, matching adjacent UV repeat seam and smooth crease; no new geometry/UV interpolation',selectionFacts=dict(report),sourcePrimitiveProof=proof,selectionScoreQuantile=np.quantile(scores,[0,.5,.95,1]).tolist())
 return out,rec
