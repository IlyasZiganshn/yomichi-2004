from rings import *
from bark_probe import *
from cross_audit import cross_surface
from terrain import sample
from copy import deepcopy
C=GLB('aki-bark-r17/nature-yamazakura-far-pruned-i6-combined.glb.gz');r=json.load(open('aki-bark-r17/combined-receipt.json'));inst=deepcopy(instances[6]);inst['position']=r['finalPosition'];M=imatrix(inst);results=[];allT=[]
for i,p in enumerate(C.j['meshes'][0]['primitives']):
 V,I=C.faces(p);T=transform(V[I].reshape(-1,3),M).reshape(-1,3,3);allT.append(T);A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)*.5;U=C.read(p['attributes']['TEXCOORD_0'])[I];u=U[:,1]-U[:,0];v=U[:,2]-U[:,0];UV=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])*.5;N=C.read(p['attributes']['NORMAL']);row={'primitive':i,'triangles':len(T),'degenerateWorld':int(np.count_nonzero(A<=1e-10)),'uv0Degenerate':int(np.count_nonzero(UV<=1e-10)),'nonunitNormals':int(np.count_nonzero(abs(np.linalg.norm(N,axis=1)-1)>.001)),'cross':{}}
 for b in [522,523,525]:
  cr=cross_surface(T,b);o=occupied(b,T,True);row['cross'][b]={'actualStrictCrossings':len(cr),'insideSurfaceArea':o['surfaceArea'],'insideTriangles':o['triangles']}
 results.append(row);print(row,flush=True)
# Main corridor clearance bounded by head-height y=1.75; actual woody mesh only excluding canopy masks.
wood=np.concatenate([allT[0],allT[2]]);pl=np.array([[-1,0,0,2.2],[1,0,0,2.2],[0,1,0,1.75],[0,-1,0,-.15]]);pathArea=sum(area(clip_poly(q,pl)) for q in wood);W=json.load(open('r16-final/world.json'));row=r['newCollider'];coll=[]
for i,s in enumerate(W['solids']):
 if i==r['colliderIndex']:continue
 if abs(row[0]-s[0])<(row[2]+s[2])/2 and abs(row[1]-s[1])<(row[3]+s[3])/2 and min(row[4],s[4])>max(row[5],s[5]):coll.append((i,s))
# exact root soil samples center and 4 exterior flare points; original ground height at center same as new.
x,y,z=inst['position'];soil=[(x+dx,z+dz,sample(x+dx,z+dz)) for dx,dz in [(0,0),(-.28,0),(.28,0),(0,-.25),(0,.25)]]
print('wood corridor area',pathArea,'root collider overlap',coll,'soil',soil,flush=True)
q={'rawSourceSha256':r['rawSourceSha256'],'primitiveAudits':results,'headHeightMainCorridorCrossSurfaceArea':pathArea,'rootColliderPositiveAABBOverlaps':coll,'newRootSoilWitnesses':soil,'oldRootSoilWitness':sample(-4.19,-20.48)};Path('aki-bark-r17/combined-post-audit.json').write_text(json.dumps(q,indent=2))
assert all(v['actualStrictCrossings']==0 for s in results for v in s['cross'].values());assert pathArea<1e-8 and not coll;assert all(s[2] and s[2][1]==6 for s in soil)
