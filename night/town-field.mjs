// Mixed-geometry, depth-aware irradiance and parallax-corrected GGX radiance.
// 3D index volume holds four *local* captures (including inside buildings).
// Texture units 3 and 10 are private to the glTF pass and restored by the
// native geometry pass. Still a single linear HDR scene and WebGL context.
// D3D11 FXC rejects the dynamic compaction loop in iWeights (X3511).
// Each candidate now keeps its original fixed slot; zero-weight slots are
// skipped by consumers. Generated constant indices avoid local-array dynamic
// writes and shader loop unrolling, without changing the sampled probe set.
const I_SLOTS=24, I_BLOCKS=6;
const slots=Array.from({length:I_SLOTS},(_,j)=>j);
const candidateCode=Array.from({length:I_BLOCKS},(_,b)=>`
 if(iGridBlocks>${b}){
  uvec4 rawIDs=texelFetch(iCandidates,ivec3(cell.x*iGridBlocks+${b},cell.y,cell.z),0);
  ${['x','y','z','w'].map((c,i)=>{const j=b*4+i;return `if(rawIDs.${c}!=255u){
   int id=int(rawIDs.${c});vec3 C=iCenter(id);float d2=dot(S-C,S-C);nearestActual=min(nearestActual,dot(P-C,P-C));
   result.ids[${j}]=id;centers[${j}]=C;dist[${j}]=sqrt(max(0.,d2));result.count++;
   iInsertNearest(d2,n0,n1,n2,n3,n4);
  }`;}).join('\n')}
 }`).join('\n');
const initCode=slots.map(j=>`result.ids[${j}]=0;result.w[${j}]=0.;centers[${j}]=vec3(0.);dist[${j}]=1e30;op[${j}]=0.;`).join('\n');
const weightCode=slots.map(j=>`if(${j}<result.count){result.w[${j}]=iRawWeight(P,N,centers[${j}],dist[${j}],radius,span,result.ids[${j}],op[${j}]);visible+=result.w[${j}]*op[${j}];}`).join('\n');
const adjustCode=slots.map(j=>`if(${j}<result.count){result.w[${j}]*=mix(1.,.02+.98*op[${j}],conf);total+=result.w[${j}];}`).join('\n');
const normCode=slots.map(j=>`if(${j}<result.count)result.w[${j}]/=max(1e-12,total);`).join('\n');
const diffuseCode=slots.map(j=>`if(field.w[${j}]>0.)sum+=field.w[${j}]*textureLod(t,vec3(u,float(field.ids[${j}])),0.).rgb;`).join('\n');
const specCode=slots.map(j=>`if(field.w[${j}]>0.)sum+=field.w[${j}]*iSpecOne(field.ids[${j}],P,R,rough);`).join('\n');
export const townGLSL=`
uniform highp usampler3D iCandidates;
uniform highp sampler2DArray iCaptured;
uniform sampler2D iCenters;
vec3 iCenter(int id){return texelFetch(iCenters,ivec2(id,0),0).xyz;}uniform vec3 iGridLo;uniform vec3 iGridScale;
uniform float iMaxLod;uniform bool iTownActive;
uniform int iGridBlocks;
const int I_MAX=24;
const float I_MARGIN=.25;
struct TownBlend{int count;int ids[I_MAX];float w[I_MAX];float nearest;};
void iInsertNearest(float d,inout float n0,inout float n1,inout float n2,inout float n3,inout float n4){
 float t=min(d,n0);d=max(d,n0);n0=t;
 t=min(d,n1);d=max(d,n1);n1=t;
 t=min(d,n2);d=max(d,n2);n2=t;
 t=min(d,n3);d=max(d,n3);n3=t;
 n4=min(d,n4);
}
float iRawWeight(vec3 P,vec3 N,vec3 C,float dist,float radius,float span,int id,out float open){
 float support=clamp((radius-dist)/span,0.,1.);open=0.;
 if(support<=0.)return 0.;
 float shape=support*support*(3.-2.*support);
 vec3 q=P-C;float r2=max(.03,dot(q,q));vec3 dir=q*inversesqrt(r2);float r=sqrt(r2);
 float limit=textureLod(iCaptured,vec3(yLatlong(dir),float(id)),0.).a;
 float eps=clamp(.14+.075*r,.2,.68);open=1.-smoothstep(eps,eps+.6,r-limit);
 float hemi=clamp(.50-.50*dot(N,dir),.1,1.);
 return hemi*shape/(.7+r2);
}
TownBlend iWeights(vec3 P,vec3 N){
 ivec3 sz=textureSize(iCandidates,0);ivec3 cells=ivec3(sz.x/iGridBlocks,sz.y,sz.z);
 vec3 S=clamp(P,iGridLo,iGridLo+vec3(cells)/iGridScale);
 ivec3 cell=clamp(ivec3(floor((S-iGridLo)*iGridScale)),ivec3(0),cells-1);
 TownBlend result;result.count=0;float dist[I_MAX],op[I_MAX];vec3 centers[I_MAX];
 float n0=1e30,n1=1e30,n2=1e30,n3=1e30,n4=1e30,nearestActual=1e30;
 ${initCode}
 ${candidateCode}
 float radius=sqrt(n4)+I_MARGIN,span=max(I_MARGIN*.999,radius-sqrt(n0)),visible=0.;
 ${weightCode}
 float conf=smoothstep(.001,.025,visible),total=0.;
 ${adjustCode}
 ${normCode}
 result.nearest=sqrt(nearestActual);return result;
}
vec3 iDiffuse(highp sampler2DArray t,TownBlend field,vec3 N){
 vec3 sum=vec3(0.);vec2 u=yLatlong(N);
 ${diffuseCode}
 return sum;
}
bool iSpecStep(int id,vec3 d,vec3 R,inout vec3 L){
 float range=textureLod(iCaptured,vec3(yLatlong(L),float(id)),0.).a;
 if(range>125.)return false;
 float b=dot(d,R),dis=b*b-dot(d,d)+range*range;
 if(dis<.002)return false;float t=-b+sqrt(dis);
 if(t<.025)return false;L=normalize(d+R*t);return true;
}
vec3 iSpecOne(int id,vec3 P,vec3 R,float rough){
 vec3 d=P-iCenter(id),L=R;
 if(rough<.48){if(iSpecStep(id,d,R,L))iSpecStep(id,d,R,L);}
 return textureLod(iCaptured,vec3(yLatlong(L),float(id)),rough*iMaxLod).rgb;
}
vec3 iSpec(TownBlend field,vec3 P,vec3 R,float rough){
 vec3 sum=vec3(0.);
 ${specCode}
 return sum;
}`;
function assert(ok,why){if(!ok)throw Error('District light: '+why);}
export async function createTownField(g,base,irr){
 const d=irr.radiance,p=irr.positions,active=!!d;
 let atlas=g.createTexture(),grid=g.createTexture(),gridLo=[-48,-2,-82],cell=[2.,2.,2.],dims=[61,10,72],levels=d?.levels||[[1,1]],np=active?p.length:1;
 assert(np>=1&&np<=252&&np<=g.getParameter(g.MAX_ARRAY_TEXTURE_LAYERS),'invalid site count');g.bindTexture(g.TEXTURE_2D_ARRAY,atlas);g.texStorage3D(g.TEXTURE_2D_ARRAY,levels.length,g.RGBA16F,...levels[0],np);
 if(active){
  const u=new URL(d.bin,base);u.searchParams.set('v','r34physical');assert(u.origin===location.origin,'expected local radiance data');const r=await fetch(u);assert(r.ok,'capture unavailable');let a=await r.arrayBuffer();
  const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
  if(new Uint8Array(a)[0]===31){assert(await hash(a)===d.sha256,'radiance compressed SHA mismatch');a=await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
  if(d.rawHash)assert(await hash(a)===d.rawHash,'radiance decoded SHA mismatch');
  else throw Error('District light: missing decoded radiance identity');
  g.bindTexture(g.TEXTURE_2D_ARRAY,atlas);let off=0;
  for(let i=0;i<levels.length;i++){let [w,h]=levels[i],len=w*h*np*4;assert(w===Math.max(1,levels[0][0]>>i)&&h===Math.max(1,levels[0][1]>>i)&&off+len*2<=a.byteLength,'invalid GGX pyramid');g.texSubImage3D(g.TEXTURE_2D_ARRAY,i,0,0,0,w,h,np,g.RGBA,g.HALF_FLOAT,new Uint16Array(a,off,len));off+=len*2;}assert(off===a.byteLength,'extra radiance bytes');
 }else{g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,0,1,1,1,g.RGBA,g.HALF_FLOAT,new Uint16Array(4));dims=[1,1,1];}
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,active?g.LINEAR_MIPMAP_LINEAR:g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,v);
 // Bound nearest five for every point in each source cell, not only its centre.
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
 let flat=new Float32Array(np*4),scale=cell.map(v=>1/v);if(active)p.forEach((q,i)=>flat.set([...q,1],i*4));let centers=g.createTexture();g.bindTexture(g.TEXTURE_2D,centers);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,np,1,0,g.RGBA,g.FLOAT,flat);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);
 return {active,sites:np,continuousCandidateMax:maxCandidates,continuousGridBlocks:blocks,bind(U){g.activeTexture(g.TEXTURE3);g.bindTexture(g.TEXTURE_3D,grid);g.uniform1i(U('iCandidates'),3);g.uniform1i(U('iGridBlocks'),blocks);g.activeTexture(g.TEXTURE10);g.bindTexture(g.TEXTURE_2D_ARRAY,atlas);g.uniform1i(U('iCaptured'),10);g.uniform1i(U('iTownActive'),active?1:0);g.uniform1f(U('iMaxLod'),levels.length-1);g.uniform3fv(U('iGridScale'),scale);g.uniform3fv(U('iGridLo'),gridLo);g.activeTexture(g.TEXTURE14);g.bindTexture(g.TEXTURE_2D,centers);g.uniform1i(U('iCenters'),14);}};
}
