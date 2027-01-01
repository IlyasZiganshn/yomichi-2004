"""Tree6: exact branch ring/collar pruning, no trunk deformation; root translated +0.30m only to clear foundation. Merge with separately verified shifted alpha-leaf GLB."""
from rings import *
from pathlib import Path
import math, struct,gzip,json,hashlib,copy,io,sys
from PIL import Image
from bark_probe import tree_bark,occupied,instances
from cross_audit import cross_surface
O=Path('aki-bark-r17');plan=json.load(open(O/'plan.json'));OUT=O/'nature-yamazakura-far-pruned-i6-combined.glb.gz';tree_original=G

def sh(b):return hashlib.sha256(b).hexdigest()
def make_cut_texture():
 # Original growth-ring wood micro-surface, deliberately weathered muted new pruning cut; 128px only, physically plausible endgrain not longitudinal board pattern.
 yy,xx=np.mgrid[0:128,0:128].astype(float);x=(xx-64)/64;y=(yy-63)/64;th=np.arctan2(y,x);r=np.sqrt((x*.98)**2+(y*1.025)**2);r+=.025*np.sin(th*3+.8)+.012*np.sin(th*7+x*7)+.009*np.sin(y*18+x*10)
 rings=(np.sin(r*43+1.8*np.sin(r*11))*.5+.5)**5;fine=np.sin(x*102+y*37)*np.sin(y*117-x*11);noise=np.random.default_rng(606).normal(0,2.2,r.shape);weather=10*np.exp(-r*r*8);dark=11*np.clip((r-.80)/.20,0,1);crack=np.exp(-(np.sin(th*2.5+.7)**2)/.0005)*np.clip((r-.55)/.35,0,1)*11
 RGB=np.stack([147-weather-16*rings-dark-crack+fine*2+noise,114-weather*.8-13*rings-dark-crack+fine*2+noise,82-weather*.6-9*rings-dark*.8-crack+fine+noise],axis=-1);im=Image.fromarray(np.clip(RGB,0,255).astype(np.uint8),'RGB');buf=io.BytesIO();im.save(buf,format='PNG',optimize=True);return buf.getvalue()

retained=[];caps=[];cap_records=[];removed=[]
for g,pl in zip(groups,plan):
 _,_,_,ids=g;k=pl['cutLevel'];U,F,L,R,C=ringtop(ids);M=L[F].max(1);good=M<=k;retained.extend(np.array(ids)[good].tolist());removed.extend(np.array(ids)[~good].tolist())
 if k<0 or k==len(R)-1:continue
 if k==0:
  # Complete collar removal on still retained parent: source base ring already exactly the junction. Cap at base, no floating branch stub.
  ring=R[0].tolist()
 else:
  # Boundary of retained surface is actual source cut ring; find exactly welded surface edges. No guessed disk overlapping bark.
  Fk=F[good]; E=np.sort(np.concatenate([Fk[:,[0,1]],Fk[:,[1,2]],Fk[:,[0,2]]],axis=0),axis=1);ed,ct=np.unique(E,axis=0,return_counts=True);outer=ed[ct==1];outer=outer[(L[outer]>0).all(1)];ring=np.unique(outer).tolist()
  assert set(ring)==set(R[k]),(pl['component'],k,ring,R[k].tolist())
  # Validate single closed boundary cycle.
  assert len(outer)==len(ring) and all((outer==x).sum()==2 for x in ring),(pl['component'],outer)
 vertices=U[ring].astype(float);C=np.asarray(C);center=vertices.mean(0);tangent=C[min(k+1,len(C)-1)]-C[k];tangent=tangent/np.linalg.norm(tangent)
 _,_,v=np.linalg.svd(vertices-center);normal=v[-1];normal*=1 if normal@tangent>0 else -1
 u=vertices[0]-center;u-=normal*(u@normal);u/=np.linalg.norm(u);v=np.cross(normal,u)
 rel=vertices-center;angles=np.arctan2(rel@v,rel@u);vertices=vertices[np.argsort(angles)];rel=vertices-center;rr=max(np.linalg.norm(rel,axis=1));uv=np.column_stack([.50+.47*(rel@u)/rr,.50-.47*(rel@v)/rr]);tris=[];normals=[];UV=[]
 for j in range(len(vertices)):
  a,b=vertices[j],vertices[(j+1)%len(vertices)];q=np.array([center,a,b]);Q=np.array([[.5,.5],uv[j],uv[(j+1)%len(uv)]])
  n=np.cross(q[1]-q[0],q[2]-q[0]);n/=np.linalg.norm(n)
  if n@normal<0:q=q[[0,2,1]];Q=Q[[0,2,1]];n=-n
  caps.append((q,np.tile(n,(3,1)),Q));tris.append(q)
 cap_records.append({'component':pl['component'],'ringLevel':k,'ringVertexCount':len(vertices),'localCenter':center.tolist(),'radiusLocal':float(rr),'triangleCount':len(vertices),'mode':'collar removal' if k==0 else 'retained source ring'})

assert len(retained)==1023
retained=np.array(sorted(retained));removed=np.array(sorted(removed));assert len(np.intersect1d(retained,removed))==0 and len(retained)+len(removed)==len(I)
# Verify actual source triangle geometry after edit including new caps, against all nearby building surfaces.
T,_=tree_bark(6);T+=np.array([.30,0,0]);from cross_owner import transform,imatrix
inst=copy.deepcopy(instances[6]);inst['position']=[-3.89,.0269,-20.48];capT=np.concatenate([x[0][None]for x in caps]);capTw=transform(capT.reshape(-1,3),imatrix(inst)).reshape(-1,3,3)
allT=np.concatenate([T[retained],capTw]);verification={}
for bi in [522,523,525]:
 cross=cross_surface(allT,bi);body=occupied(bi,allT,True);verification[str(bi)]={'strictCrossingPairs':len(cross),'insideSurfaceArea':body['surfaceArea'],'insideTriangles':body['triangles'],'examples':cross[:6]};print('actual after woody cuts',bi,len(cross),body['surfaceArea'],flush=True)
assert all(r['strictCrossingPairs']==0 and r['insideSurfaceArea']<1e-8 for r in verification.values()),verification
# Static cap checks
Pcap,Ncap,Ucap=[np.concatenate([c[i]for c in caps],axis=0).astype('<f4')for i in range(3)];tri=Pcap.reshape(-1,3,3);area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5;UV=Ucap.reshape(-1,3,2);det=np.cross(UV[:,1]-UV[:,0],UV[:,2]-UV[:,0]);assert area.min()>1e-10 and np.abs(det).min()>1e-8 and np.max(np.abs(np.linalg.norm(Ncap,axis=1)-1))<1e-5
# The external input is the leaf agent's per-instance variant freshly clipped at shifted transform. Fail if bark input isn't exact original.
if len(sys.argv)>1:
 src=GLB(sys.argv[1]);j=copy.deepcopy(src.j);B=bytearray(src.b);origp=src.j['meshes'][0]['primitives'][0];assert origp==p
 for d,i in p['attributes'].items():assert np.array_equal(src.read(i),G.read(i)),d
 assert np.array_equal(src.read(p['indices']),G.read(p['indices']))
 def view(a,target=None):
  data=a if isinstance(a,bytes) else a.tobytes();B.extend(b'\0'*((-len(B))%4));v={'buffer':0,'byteOffset':len(B),'byteLength':len(data)};B.extend(data)
  if target:v['target']=target
  j['bufferViews'].append(v);return len(j['bufferViews'])-1
 def accessor(a,typ,ct=5126,target=34962,bounds=False):
  a=np.asarray(a,dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[ct]);idx=view(a,target);d={'bufferView':idx,'componentType':ct,'count':len(a),'type':typ}
  if bounds:d['min']=a.min(0).tolist();d['max']=a.max(0).tolist()
  j['accessors'].append(d);return len(j['accessors'])-1
 bark=j['meshes'][0]['primitives'][0];old_bark_position_access=bark['attributes']['POSITION'];new_indices=I[retained].ravel();bark['indices']=accessor(new_indices,'SCALAR',5123,34963)
 # Endgrain is small wholly original 128px texture, embedded no network. Material physically matte non-metal.
 png=make_cut_texture();img=len(j['images']);j['images'].append({'name':'Original muted cherry endgrain for measured collar cuts','mimeType':'image/png','bufferView':view(png)});tex=len(j['textures']);j['textures'].append({'sampler':1,'source':img});mat=len(j['materials']);j['materials'].append({'name':'R17 | natural exposed cherry wood collar cuts','pbrMetallicRoughness':{'baseColorTexture':{'index':tex},'metallicFactor':0,'roughnessFactor':.89}})
 q={'attributes':{'POSITION':accessor(Pcap,'VEC3',bounds=True),'NORMAL':accessor(Ncap,'VEC3'),'TEXCOORD_0':accessor(Ucap,'VEC2')},'indices':accessor(np.arange(len(Pcap)),'SCALAR',5123,34963),'material':mat};j['meshes'][0]['primitives'].append(q);j['buffers'][0]['byteLength']=len(B)
 # Original and leaf variant all GLB buffers untouched: new data appended. Bark accessors remain exact and unchanged, only new selection index.
 assert bytes(B[:len(src.b)])==src.b;assert j['meshes'][0]['primitives'][1]==src.j['meshes'][0]['primitives'][1]
 J=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();J+=b' '*((-len(J))%4);B+=b'\0'*((-len(B))%4);raw=struct.pack('<III',0x46546c67,2,12+8+len(J)+8+len(B))+struct.pack('<II',len(J),0x4e4f534a)+J+struct.pack('<II',len(B),0x004e4942)+B;OUT.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));re=GLB(OUT);assert re.raw==raw
 # exact original trunk subset retained with same original ordered POSITION/NORMAL/UV/index arrays.
 trunks=groups[0][3];assert set(trunks)<=set(retained);actual=re.read(re.j['meshes'][0]['primitives'][0]['indices']).reshape(-1,3);assert np.array_equal(actual,I[retained]);
 new_receipt={'instanceIndex':6,'originalPosition':instances[6]['position'],'finalPosition':inst['position'],'originalScale':inst['scale'],'originalYaw':0,'colliderIndex':168,'oldCollider':[-4.19,-20.4799995,.380422,.400001,4.78,.11,'Aug04 retained root collider 6'],'newCollider':[-3.89,-20.4799995,.380422,.400001,4.78,.11,'Aug04 retained root collider 6'],'rawSourceSha256':sh(raw),'decodedBytes':len(raw),'gzipSha256':sh(OUT.read_bytes()),'transferBytes':OUT.stat().st_size,'inputLeafVariantRawSha256':sh(src.raw),'originalTreeRawSha256':sh(G.raw),'barkOriginalTriangles':len(I),'barkRetainedTriangles':len(retained),'barkRemovedTriangles':len(removed),'fullTrunkComponentFacesPreserved':len(trunks),'fullTrunkOrderedIndicesSha256':sh(I[trunks].tobytes()),'capTriangles':len(caps),'caps':cap_records,'crc':verification,'allOriginalBarkVertexAccessorsPreservedExact':True,'leafPrimitiveAndBufferPrefixPreservedExact':True,'capMinTriangleAreaLocal':float(area.min()),'capMinUVArea':float(np.abs(det).min()/2),'originalEndgrainTextureSha256':sh(png),'sourceBuildPlan':str(O/'plan.json')}
 (O/'combined-receipt.json').write_text(json.dumps(new_receipt,indent=2));print('COMBINED',OUT,new_receipt['rawSourceSha256'],len(raw),OUT.stat().st_size,flush=True)
else:
 print('DRY RUN woody geometry only, cap count',len(caps),'retained',len(retained),'all branch postcheck clear')
