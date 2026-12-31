"""Isolated mode-specific replacement for hard 2m nearest4 candidate lists.
Exact physical probe captures remain authoritative. Finite compact support
around true nearest5 radius +0.25m removes co-spherical zero denominator.
No new texture/sampler, no fake emitter, no field changes."""
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();S=a.source;O=a.out;O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
src=(S/'town-field.mjs').read_text();t=src
start=t.index('vec4 iWeights(');end=t.index('vec3 iSpec(',start)
# Keep same capture depth/visibility and inverse-square policy. Candidate
# distance selection happens at clamped grid P; for actual P use physical
# direction/range and smooth normal hemisphere. r5+margin > d1 even at
# exact equidistant site degeneracies. Candidate support weight is C1 zero.
new=r'''uniform int iGridBlocks;
const int I_MAX=24;
const float I_MARGIN=.25;
struct TownBlend{int count;int ids[I_MAX];float w[I_MAX];};
TownBlend iWeights(vec3 P,vec3 N){
 ivec3 sz=textureSize(iCandidates,0);ivec3 cells=ivec3(sz.x/iGridBlocks,sz.y,sz.z);
 vec3 S=clamp(P,iGridLo,iGridLo+vec3(cells)/iGridScale);
 ivec3 cell=clamp(ivec3(floor((S-iGridLo)*iGridScale)),ivec3(0),cells-1);
 int cand[I_MAX];float dist[I_MAX];vec3 centers[I_MAX];int nc=0;float near5[5];
 for(int k=0;k<5;k++)near5[k]=1e30;
 for(int b=0;b<6;b++){
  if(b>=iGridBlocks)break;
  uvec4 ids=texelFetch(iCandidates,ivec3(cell.x*iGridBlocks+b,cell.y,cell.z),0);
  for(int j=0;j<4;j++){
   if(ids[j]==255u)break;int id=int(ids[j]);vec3 C=iCenter(id);
   float d2=dot(S-C,S-C);cand[nc]=id;centers[nc]=C;dist[nc]=sqrt(max(0.,d2));nc++;
   for(int k=0;k<5;k++)if(d2<near5[k]){float tmp=near5[k];near5[k]=d2;d2=tmp;}
  }
  if(ids.w==255u)break;
 }
 float radius=sqrt(near5[4])+I_MARGIN,span=max(I_MARGIN*.999,radius-sqrt(near5[0]));
 TownBlend result;result.count=0;float op[I_MAX],visible=0.;
 for(int j=0;j<I_MAX;j++){
  if(j>=nc)break;float support=clamp((radius-dist[j])/span,0.,1.);
  if(support<=0.)continue;float shape=support*support*(3.-2.*support);
  vec3 q=P-centers[j];float r2=max(.03,dot(q,q));vec3 dir=q*inversesqrt(r2);float r=sqrt(r2);
  float limit=textureLod(iCaptured,vec3(yLatlong(dir),float(cand[j])),0.).a;
  float eps=clamp(.14+.075*r,.2,.68),open=1.-smoothstep(eps,eps+.6,r-limit);
  float hemi=clamp(.50-.50*dot(N,dir),.1,1.);
  int i=result.count;result.ids[i]=cand[j];result.w[i]=hemi*shape/(.7+r2);op[i]=open;visible+=result.w[i]*open;result.count++;
 }
 float conf=smoothstep(.001,.025,visible),total=0.;
 for(int j=0;j<I_MAX;j++){if(j>=result.count)break;result.w[j]*=mix(1.,.02+.98*op[j],conf);total+=result.w[j];}
 for(int j=0;j<I_MAX;j++){if(j>=result.count)break;result.w[j]/=max(1e-12,total);}
 return result;
}
vec3 iDiffuse(highp sampler2DArray t,TownBlend field,vec3 N){vec3 sum=vec3(0.);vec2 u=yLatlong(N);for(int j=0;j<I_MAX;j++){if(j>=field.count)break;sum+=field.w[j]*texture(t,vec3(u,float(field.ids[j]))).rgb;}return sum;}
'''
t=t[:start]+new+t[end:]
t=t.replace('vec3 iSpec(ivec4 ids,vec4 w,vec3 P,vec3 R,float rough){','vec3 iSpec(TownBlend field,vec3 P,vec3 R,float rough){')
t=t.replace('for(int j=0;j<4;j++){if(w[j]<.003)continue;int id=ids[j];','for(int j=0;j<I_MAX;j++){if(j>=field.count)break;if(field.w[j]<=0.)continue;int id=field.ids[j];')
t=t.replace('sum+=w[j]*textureLod(iCaptured,','sum+=field.w[j]*textureLod(iCaptured,')
# Runtime candidate proof: exclude only if 5 probes are guaranteed more
# than margin closer over the entire cell AABB. If not known, keep.
start=t.index(' const raw=new Uint8Array(dims[0]*dims[1]*dims[2]*4);')
end=t.index(' let flat=new Float32Array',start)
js=r''' // Bound nearest five for every point in each source cell, not only its centre.
 // Distance is 1-Lipschitz; pairwise squared distance difference is affine,
 // so AABB dominance is exact and conservatively expanded at float rounding.
 const margin=.25,eps=1e-5,delta=Math.hypot(...cell.map(v=>v*.5)),maxSlots=24;
 let blocks=1,lists=[],maxCandidates=1;
 if(active){
  if(np<5)throw Error('Continuous district transport requires five actual sites');
  const pair=new Float64Array(np*np);
  for(let i=0;i<np;i++)for(let j=0;j<np;j++)pair[i*np+j]=p[i].reduce((s,v,k)=>s+Math.abs(v-p[j][k])*cell[k],0);
  const d2=new Float64Array(np),dist=new Float64Array(np);
  for(let z=0;z<dims[2];z++)for(let y=0;y<dims[1];y++)for(let x=0;x<dims[0];x++){
   const P=[gridLo[0]+(x+.5)*cell[0],gridLo[1]+(y+.5)*cell[1],gridLo[2]+(z+.5)*cell[2]];
   let q=[Infinity,Infinity,Infinity,Infinity,Infinity];
   for(let i=0;i<np;i++){
    let a=p[i],d=(a[0]-P[0])**2+(a[1]-P[1])**2+(a[2]-P[2])**2;d2[i]=d;dist[i]=Math.sqrt(d);
    if(d<q[4]){let j=4;while(j>0&&d<q[j-1]){q[j]=q[j-1];j--;}q[j]=d;}
   }
   let near=[],keep=[],bound=Math.sqrt(q[4])+2*delta+margin+eps;
   for(let i=0;i<np;i++)if(dist[i]<=bound)near.push(i);
   for(let i of near){let dominated=0;
    for(let j of near){if(d2[i]-d2[j]-pair[i*np+j]>margin*(dist[i]+dist[j]+2*delta)+eps){dominated++;if(dominated>=5)break;}}
    if(dominated<5)keep.push(i);
   }
   keep.sort((i,j)=>d2[i]-d2[j]||i-j);
   if(keep.length<5||keep.length>maxSlots)throw Error('Exact continuous district candidate budget: '+keep.length);
   maxCandidates=Math.max(maxCandidates,keep.length);lists.push(keep);
  }
  blocks=Math.ceil(maxCandidates/4);
 }
 const raw=new Uint8Array(dims[0]*blocks*dims[1]*dims[2]*4);raw.fill(255);
 if(active)for(let i=0;i<lists.length;i++)raw.set(lists[i],i*blocks*4);else raw[0]=0;
 g.bindTexture(g.TEXTURE_3D,grid);g.texStorage3D(g.TEXTURE_3D,1,g.RGBA8UI,dims[0]*blocks,dims[1],dims[2]);g.texSubImage3D(g.TEXTURE_3D,0,0,0,0,dims[0]*blocks,dims[1],dims[2],g.RGBA_INTEGER,g.UNSIGNED_BYTE,raw);
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_R,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_3D,k,v);
'''
t=t[:start]+js+t[end:]
t=t.replace("g.uniform1i(U('iCandidates'),3);","g.uniform1i(U('iCandidates'),3);g.uniform1i(U('iGridBlocks'),blocks);")
t=t.replace('return {active,sites:np,bind(U)', 'return {active,sites:np,continuousCandidateMax:maxCandidates,continuousGridBlocks:blocks,bind(U)')
# Actual call sites stay identical for source materials, direct solar,
# normal maps, measured contact and sky. Diffuse and GGX both use blend.
orig=(S/'imports-render.mjs').read_text();r=orig
old='ivec4 ids=ivec4(0);vec4 weights=vec4(1.,0.,0.,0.);if(iTownActive)weights=iWeights(wp+Ng*.08,Ng,ids);'
assert r.count(old)==1
r=r.replace(old,'TownBlend townField;if(iTownActive)townField=iWeights(wp+Ng*.08,Ng);')
for old,new0 in [('iDiffuse(diffuseSH,ids,weights,N)','iDiffuse(diffuseSH,townField,N)'),('iDiffuse(diffuseSH,ids,weights,-N)','iDiffuse(diffuseSH,townField,-N)'),('iSpec(ids,weights,wp,reflect(-V,N),r)','iSpec(townField,wp,reflect(-V,N),r)')]:
 assert r.count(old)>=1,old;r=r.replace(old,new0)
assert 'iGridBlocks' in t and 'vec3 iSpec(TownBlend field' in t and 'vec4 iWeights(' not in t
# Keep original floor variant separate; caller explicitly chooses night
# physically nonnegative clamp for A/B after discontinuity correction.
(O/'town-field.mjs').write_text(t)
(O/'imports-render.mjs').write_text(r)
assert r.count('Math.max(.001,t)')==1
(O/'imports-render-night-floor0.mjs').write_text(r.replace('Math.max(.001,t)','Math.max(PROFILE.kind===\'night\'?0.:.001,t)'))
receipt={'scope':'Isolated continuous physical capture interpolation only; hard 2m candidate list replaced by exact conservative AABB local candidate proof, true r5+.25m compact support, same physical depth/hemi/visibility and source probes. Both diffuse and GGX share continuous weights. Optional night SH floor correction separate file. No runtime/source mutation.','sourceSHA256':{'town-field.mjs':sha(src.encode()),'imports-render.mjs':sha(orig.encode())},'overlaySHA256':{n:sha((O/n).read_bytes())for n in ['town-field.mjs','imports-render.mjs','imports-render-night-floor0.mjs']},'marginM':.25,'maxCandidates':24,'textureUnitsChanged':0}
(O/'source-receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt)
