"""Generate and bake exact-world imported per-instance receiver texture.
Move this pair of files into a v4 kitahashi/native authoring folder to run.
Input targets are explicitly chosen modelId / instanceIndex entries, never all
background foliage/traffic. The actual static authored GLBs and source IDs match
runtime glTF primitive draws. No edits to source models at this step.
"""
from pathlib import Path
from collections import defaultdict,Counter
import argparse,hashlib,json,gzip,struct,math,subprocess,time,sys
import numpy as np
from scipy.spatial.transform import Rotation
D=Path(__file__).resolve().parent
# Portable isolated design: locate the neighboring native code when installed.
NATIVE=next((p for p in (D.parent/'native',D) if (p/'pack_mixed.py').is_file() and (p/'mixed_bsdf.inc').is_file()),None)
if NATIVE is None:raise RuntimeError('Surface GI requires the sibling kitahashi/native authoring sources.')
sys.path.insert(0,str(NATIVE));from geometry_lock import optical_lock,data
sys.path.insert(0,str(NATIVE.parent/'infra'));from models import av

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def trs(doc):
 if 'matrix'in doc:return np.asarray(doc['matrix'],float).reshape(4,4).T
 y=doc.get('yaw',0)*.5;s=doc.get('scale',1.);scale=[s]*3 if isinstance(s,(int,float))else s;t=doc.get('position',doc.get('translation',[0,0,0]));q=doc.get('quaternion',doc.get('rotation',[0,math.sin(y),0,math.cos(y)]));m=np.eye(4);m[:3,:3]=Rotation.from_quat(q).as_matrix()@np.diag(scale);m[:3,3]=t;return m

def decode(p):
 b=data(p);n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),memoryview(b)[28+n:]

def triangle_indices(j,b,p):
 ids=av(j,b,p['indices']).reshape(-1).astype('i8') if 'indices'in p else np.arange(j['accessors'][p['attributes']['POSITION']]['count']);mode=p.get('mode',4)
 if mode==4:return ids.reshape(-1,3)
 if mode==5:
  t=np.stack([ids[:-2],ids[1:-1],ids[2:]],axis=1);t[1::2,:2]=t[1::2,1::-1].copy();return t
 if mode==6:return np.stack([np.full(len(ids)-2,ids[0]),ids[1:-1],ids[2:]],axis=1)
 raise ValueError('unsupported primitive mode')

def normalise(x):return x/np.maximum(1e-20,np.linalg.norm(x,axis=-1,keepdims=True))

def select(doc,target):
 models={m['id'] for m in doc['models']};allowed=set(target.get('models',[]));indices=set(target.get('instances',[]));assert allowed<=models and all(isinstance(i,int)and 0<=i<len(doc['instances'])for i in indices);return [(i,r)for i,r in enumerate(doc['instances'])if r['model'] in allowed or i in indices]

def jobs(dist,out,target):
 dist,out=Path(dist),Path(out);out.mkdir(exist_ok=True,parents=True);doc=json.loads((dist/'imports/placements.json').read_text());chosen=select(doc,target);models={m['id']:m for m in doc['models']};assert chosen,'No approved target receiver instances';cache={};hashes={};unique=[];lookup={};rowToSite=[];rows=[];physicalEdges=[];heldout=[];stats=defaultdict(int);posTol=5e-5;normTol=1e-4;maxjob=int(target.get('receiverBudget',400000));maxedge=float(target.get('maxRecommendedWorldEdge',.65));metrics=[]
 def register(pos,norm):
  # The grouping is deliberately in WORLD coordinates and normal. Separate
  # geometry placed elsewhere is not shared; a hard normal discontinuity is
  # never rounded together. 50um positions and ~.01° normals are well below
  # a vertex's optical accuracy. Exact duplicate positions use one canonical
  # emitter-free hemisphere measurement across UV/material charts.
  key=tuple(np.rint(pos/posTol).astype('i8'))+tuple(np.rint(norm/normTol).astype('i8'))
  if key not in lookup:
   lookup[key]=len(unique);unique.append(np.r_[pos,norm]);
   if len(unique)>maxjob:raise RuntimeError(f'Vertex jobs exceed explicit budget {maxjob}')
  return lookup[key]
 for idx,ob in chosen:
  name=ob['model'];model=models[name];key=name
  if key not in cache:cache[key]=decode(dist/'imports'/model['url']);hashes[key]=hashlib.sha256(data(dist/'imports'/model['url'])).hexdigest()
  j,b=cache[key];M=trs(ob)
  def traverse(i,parent):
   nd=j['nodes'][i];X=parent@trs(nd)
   if 'skin'in nd:raise ValueError('dynamic skin cannot receive static light')
   if 'mesh'in nd:
    for pi,p in enumerate(j['meshes'][nd['mesh']]['primitives']):
     at=p['attributes'];P=av(j,b,at['POSITION']).astype(float);inds=triangle_indices(j,b,p);m=j['materials'][p['material']]if 'material'in p else {};opaque=m.get('alphaMode','OPAQUE')=='OPAQUE' and 'KHR_materials_unlit'not in m.get('extensions',{});
     if not opaque:stats['excludedTransparentOrUnlitPrimitives']+=1;continue
     exactExclusions=target.get('excludeMaterialsByModel',{}).get(name,[]);exactInclusions=target.get('includeMaterialsByModel',{}).get(name,None);label=m.get('name','')
     if label in exactExclusions or(exactInclusions is not None and label not in exactInclusions):stats['unselectedMaterialPrimitives']+=1;continue
     N=av(j,b,at['NORMAL']).astype(float)if 'NORMAL'in at else np.zeros_like(P)
     if 'NORMAL'not in at:
      gn=np.cross(P[inds[:,1]]-P[inds[:,0]],P[inds[:,2]]-P[inds[:,0]]);
      for s in range(3):np.add.at(N,inds[:,s],gn)
      N=normalise(N)
     A=X[:3,:3];W=P@A.T+X[:3,3];WN=normalise(N@np.linalg.inv(A));bounds=np.stack([W.min(0),W.max(0)]);enabled=np.unique(inds);valid=(np.linalg.norm(WN,axis=-1)>.97);offset=len(rowToSite);pair=np.full((len(W),2),-1,dtype='i4');edges=np.concatenate([W[inds[:,k]]-W[inds[:,(k+1)%3]] for k in range(3)],axis=0);lengths=np.linalg.norm(edges,axis=1);large=int((lengths>maxedge).sum());longest=float(lengths.max(initial=0));metrics.append({'model':name,'instanceIndex':idx,'node':i,'mesh':nd['mesh'],'primitive':pi,'vertexCount':len(W),'beyondRecommendedEdge':large,'maxEdgeMeters':longest})
     for u in enabled:
      if not valid[u]:continue
      pair[u,0]=register(W[u],WN[u]);stats['frontVertices']+=1
      if m.get('doubleSided',False):pair[u,1]=register(W[u],-WN[u]);stats['backVertices']+=1
     # Audit the actual *draw-side* shared edge interpolation rather than
     # just reporting the inevitable equality of two accesses to one job.
     # Vectorized edge receipts keep the same exhaustive shared-edge gate
     # without a multi-million-object Python dictionary of triangle edges.
     for side in (0,1):
      if side and not m.get('doubleSided',False):continue
      ab=np.concatenate([inds[:,[0,1]],inds[:,[1,2]],inds[:,[2,0]]],axis=0);edgeKey=pair[ab,side];keep=(edgeKey[:,0]>=0)&(edgeKey[:,1]>=0)&(edgeKey[:,0]!=edgeKey[:,1]);ab=ab[keep];edgeKey=edgeKey[keep];ordered=edgeKey[:,0]>edgeKey[:,1];edgeKey[ordered]=edgeKey[ordered,::-1];ab[ordered]=ab[ordered,::-1];slot=(offset+2*ab+side).astype('i4');physicalEdges.append(np.hstack([edgeKey.astype('i4'),slot]))
     # Spatially distributed, independent interior hold-outs on large faces.
     # A true vertex field can still be too coarse away from an exact seam.
     area=np.linalg.norm(np.cross(W[inds[:,1]]-W[inds[:,0]],W[inds[:,2]]-W[inds[:,0]]),axis=1)*.5;sel=np.flatnonzero(area>.04);step=max(1,math.ceil(len(sel)/12))
     for k in sel[::step]:
      tri=inds[k];pn=W[tri].mean(0);nn=normalise(WN[tri].mean(0));offs=(offset+2*tri).tolist()
      if np.linalg.norm(nn)>.98:heldout.append((float(area[k]),np.r_[pn,nn],offs,[name,idx,i,nd['mesh'],pi]))
     rowToSite.extend(pair.reshape(-1));rows.append({'modelId':name,'instanceIndex':idx,'nodeIndex':i,'meshIndex':nd['mesh'],'primitiveIndex':pi,'positionCount':len(W),'offsetTexels':offset,'texels':len(W)*2,'doubleSided':bool(m.get('doubleSided',False)),'sourceGLBSHA256':hashes[name]});stats['draws']+=1;stats['bakedVertices']+=len(enabled)
   for c in nd.get('children',[]):traverse(c,X)
  for n in j['scenes'][j.get('scene',0)]['nodes']:traverse(n,M)
 assert unique and rows;u=np.asarray(unique,dtype='<f4');lut=np.asarray(rowToSite,dtype='<i4');u.tofile(out/'jobs.bin');lut.tofile(out/'vertex-sites.bin');counts=Counter(lut[lut>=0]);
 # Save exact shared geometric edges with endpoint slot indices and coefficients.
 # A held-out physical point is separately ray-traced, never copied from its vertices.
 edgePairs=[]
 if physicalEdges:
  E=np.concatenate(physicalEdges,axis=0);physicalEdges.clear();order=np.lexsort((E[:,1],E[:,0]));z=E[order];del E,order;key=z[:,:2];breaks=np.r_[0,np.flatnonzero(np.any(key[1:]!=key[:-1],axis=1))+1,len(z)];size=np.diff(breaks);two=breaks[:-1][size==2];duplicate=two[np.any(z[two,2:]!=z[two+1,2:],axis=1)];edgePairs=np.stack([z[duplicate,2:],z[duplicate+1,2:]],axis=1).tolist();del z,key,breaks,size,two,duplicate
 # A few large faces from every physically distinct draw, rather than a global
 # largest-area sample that neglects whole source rooms. Still independent rays.
 groups=defaultdict(list)
 for h in heldout:groups[tuple(h[-1])].append(h)
 for g in groups.values():g.sort(key=lambda h:h[0],reverse=True)
 budget=int(target.get('heldoutMax',256));q=[]
 for rank in range(12):
  for k,g in sorted(groups.items(),key=lambda pair:pair[1][0][0],reverse=True):
   if rank<len(g) and len(q)<budget:q.append(g[rank])
 heldout=q;hcoords=np.asarray([x[1] for x in heldout],'<f4').reshape(-1,6);hcoords.tofile(out/'heldout-jobs.bin');(out/'heldout.json').write_text(json.dumps([{'triangleArea':a,'worldSite':b.tolist(),'vertexTexels':c,'sourceDraw':d}for a,b,c,d in heldout],separators=(',',':')));(out/'edge-pairs.json').write_text(json.dumps(edgePairs,separators=(',',':')));summary={'selectedInstances':len(chosen),'uniqueReceiverSides':len(unique),'drawOffsets':len(rows),'atlasTexels':len(lut),'weldedReceiverGroups':sum(v>1 for v in counts.values()),'sharedReferences':sum(v-1 for v in counts.values()),'pairedDuplicateEdges':len(edgePairs),'heldoutSites':len(heldout),'worldPositionWeldToleranceMeters':posTol,'worldNormalWeldTolerance':normTol,'geometry':optical_lock(dist),'selection':target,'details':dict(stats),'edgeAudit':{'recommendedMaxMeters':maxedge,'primitivesWithLongEdges':sum(x['maxEdgeMeters']>maxedge for x in metrics),'largestProcessedEdge':max(x['maxEdgeMeters'] for x in metrics),'byPrimitive':metrics},'entries':rows};(out/'jobs.json').write_text(json.dumps(summary,indent=1));print('Prepared exact imported receiver jobs', {k:summary[k]for k in ['selectedInstances','uniqueReceiverSides','drawOffsets','atlasTexels','weldedReceiverGroups','sharedReferences']},flush=True);return summary

def pack(out,metadata,samples,geomSha):
 s=np.fromfile(out/'field.raw',dtype='<f4').reshape(-1,4);ids=np.fromfile(out/'vertex-sites.bin','<i4');assert len(s)==metadata['uniqueReceiverSides'] and np.isfinite(s).all() and s.min()>=0 and s.max()<65504 and np.all(s[:,3]==1);T=np.zeros((len(ids),4),'<f2');sel=ids>=0;T[sel]=s[ids[sel]].astype('<f2');W=min(2048,2**math.ceil(math.log2(max(2,min(2048,len(T))))));H=math.ceil(len(T)/W);assert H<=4096;A=np.zeros((W*H,4),'<f2');A[:len(T)]=T;p=out/'surface-gi.bin.gz';p.write_bytes(gzip.compress(A.tobytes(),compresslevel=6,mtime=0));counts=np.bincount(ids[sel],minlength=len(s));shared=int((counts>1).sum());part=sel.copy();part[sel]=counts[ids[sel]]>1;expected=s[ids[part]].astype('<f2');maxShared=float(np.abs(T[part].astype('f4')-expected.astype('f4')).max(initial=0));assert maxShared==0
 edges=json.loads((out/'edge-pairs.json').read_text());seam=[]
 for left,right in edges:
  for t in [.25,.5,.75]:
   a=(1-t)*T[left[0]].astype('f4')+t*T[left[1]].astype('f4');b=(1-t)*T[right[0]].astype('f4')+t*T[right[1]].astype('f4');seam.append(float(np.max(abs(a-b))))
 assert max(seam,default=0)==0,'interpolated duplicate UV/material edge seam'
 entries=metadata['entries'];offset=0
 for e in entries:assert e['offsetTexels']==offset and e['texels']==e['positionCount']*2;offset+=e['texels']
 assert offset==len(ids);runtimeEntries=[{'instanceIndex':e['instanceIndex'],'modelId':e['modelId'],'nodeIndex':e['nodeIndex'],'meshIndex':e['meshIndex'],'primitiveIndex':e['primitiveIndex'],'vertexCount':e['positionCount'],'baseTexel':e['offsetTexels'],'adaptedSourceSha256':e['sourceGLBSHA256']}for e in entries];d={'version':1,'texelsPerVertex':2,'bin':'surface-gi.bin.gz','width':W,'height':H,'encoding':'rgba16f-linear-irradiance-valid','samples':samples,'inputDigest':geomSha,'canonicalGeometry':metadata['geometry']['canonicalGeometry'],'entries':runtimeEntries,'sha256':sha(p),'rawHash':hashlib.sha256(A.tobytes()).hexdigest(),'vertexCountToShader':len(ids)//2,'uniqueReceivers':len(s),'sharedGroups':shared,'duplicateEdgeSamplePairs':len(seam),'duplicateEdgeMaxInterpolationError':float(max(seam,default=0)),'maxSharedSeamHalfFloatError':maxShared,'longEdgeAudit':metadata['edgeAudit'],'validFraction':float(sel.mean())};(out/'surface-gi.json').write_text(json.dumps(d,separators=(',',':')));
 if (out/'heldout.raw').exists():
  h=np.fromfile(out/'heldout.raw','<f4').reshape(-1,4);f=json.loads((out/'heldout.json').read_text());assert len(h)==len(f) and np.isfinite(h).all();L=np.array([.2126,.7152,.0722]);results=[]
  for i,site in enumerate(f):
   bv=T[site['vertexTexels']].astype(float);v=bv[:,:3].mean(0);expected=h[i,:3];rel=abs((v-expected)@L)/max(.025,abs(expected@L));results.append(dict(site,interpolatedRGB=v.tolist(),heldoutRGB=expected.tolist(),relativeLuminanceError=float(rel)))
  e=np.asarray([z['relativeLuminanceError']for z in results]);r={'samples':len(e),'relativeLumaErrorMedian':float(np.median(e)),'relativeLumaErrorP90':float(np.quantile(e,.9)),'notes':'Independent ray cast at actual triangle centroid, not either vertex. If poor near geometry refine source triangle tessellation before final bake.','points':results};(out/'heldout-report.json').write_text(json.dumps(r,indent=1));d['heldoutQA']={k:v for k,v in r.items()if k!='points'};(out/'surface-gi.json').write_text(json.dumps(d,separators=(',',':')))
 return d

def main():
 ap=argparse.ArgumentParser();ap.add_argument('dist',type=Path);ap.add_argument('capture',type=Path);ap.add_argument('target',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--jobs-only',action='store_true');ap.add_argument('--samples',type=int,default=64);ap.add_argument('--threads',type=int,default=3);a=ap.parse_args();dist,cap,out=[p.resolve()for p in (a.dist,a.capture,a.out)];m=jobs(dist,out,json.loads(a.target.read_text()));assert m['geometry']['canonicalGeometry']==json.loads((cap/'optical-lock.json').read_text())['canonicalGeometry'];
 if a.jobs_only:return
 # Compiled in installed authoring path beside mixed_bsdf.inc, so shared original
 # BSDF and geometry code is authoritative, not a copied approximate shader.
 assert (NATIVE/'mixed_bsdf.inc').is_file(),'Missing authoritative V4 mixed BSDF header'
 subprocess.run(['c++','-O3','-std=c++17','-pthread','-I',str(NATIVE),D/'surface_receivers.cpp','-o',out/'surface-receivers'],check=True);t=time.monotonic();subprocess.run(list(map(str,[out/'surface-receivers',cap,out/'jobs.bin',out/'field.raw',a.samples,a.threads])),check=True);
 if m['heldoutSites']:subprocess.run(list(map(str,[out/'surface-receivers',cap,out/'heldout-jobs.bin',out/'heldout.raw',max(128,a.samples*4),a.threads])),check=True)
 r=pack(out,m,a.samples,json.loads((cap/'capture-report.json').read_text())['geometryDigest']);print('Surface receivers packed',r['uniqueReceivers'],r['sha256'],round(time.monotonic()-t,2),'seconds; shared seam max',r['maxSharedSeamHalfFloatError'])
if __name__=='__main__':main()
