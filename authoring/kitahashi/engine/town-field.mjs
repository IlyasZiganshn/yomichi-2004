// Mixed-geometry, depth-aware irradiance and parallax-corrected GGX radiance.
// 3D index volume holds four *local* captures (including inside buildings).
// Texture units 3 and 10 are private to the glTF pass and restored by the
// native geometry pass. Still a single linear HDR scene and WebGL context.
export const townGLSL=`
uniform highp usampler3D iCandidates;
uniform highp sampler2DArray iCaptured;
uniform sampler2D iCenters;
vec3 iCenter(int id){return texelFetch(iCenters,ivec2(id,0),0).xyz;}uniform vec3 iGridLo;uniform vec3 iGridScale;
uniform float iMaxLod;uniform bool iTownActive;
vec4 iWeights(vec3 P,vec3 N,out ivec4 ids){
 ivec3 size=textureSize(iCandidates,0);
 ids=ivec4(texelFetch(iCandidates,clamp(ivec3(floor((P-iGridLo)*iGridScale)),ivec3(0),size-1),0));
 vec4 d2,w,v;for(int j=0;j<4;j++){
  vec3 q=P-iCenter(ids[j]);float r2=max(.03,dot(q,q));vec3 dir=q*inversesqrt(r2);float r=sqrt(r2);
  // The native ray's alpha is the physical range to first geometry. The
  // small world-space tolerance avoids mistaking the receiver itself for an
  // intervening object, particularly in relatively coarse angular captures.
  float limit=textureLod(iCaptured,vec3(yLatlong(dir),float(ids[j])),0.).a;
  float eps=clamp(.14+.075*r,.2,.68);
  float open=1.-smoothstep(eps,eps+.6,r-limit);
  float hemi=clamp(.50-.50*dot(N,dir),.1,1.);
  d2[j]=r2;w[j]=hemi/(.7+r2);v[j]=open;
 }
 // Gentle compact support keeps equal-distance neighbours from popping.
 float outer=max(max(d2.x,d2.y),max(d2.z,d2.w));vec4 shape=smoothstep(vec4(0.),vec4(1.),max(vec4(0.),1.-d2/(outer+2.25)));
 vec4 a=w*shape;float visible=dot(a*v,vec4(1.));a*=mix(vec4(1.),.02+.98*v,smoothstep(.001,.025,visible));return a/max(.0000001,dot(a,vec4(1.)));
}
vec3 iDiffuse(highp sampler2DArray t,ivec4 ids,vec4 weights,vec3 N){vec3 sum=vec3(0.);vec2 u=yLatlong(N);for(int j=0;j<4;j++)sum+=weights[j]*texture(t,vec3(u,float(ids[j]))).rgb;return sum;}
vec3 iSpec(ivec4 ids,vec4 w,vec3 P,vec3 R,float rough){
 vec3 sum=vec3(0.);for(int j=0;j<4;j++){if(w[j]<.003)continue;int id=ids[j];vec3 d=P-iCenter(id),L=R;
  if(rough<.48){for(int k=0;k<2;k++){float range=textureLod(iCaptured,vec3(yLatlong(L),float(id)),0.).a;
    if(range>125.)break;float b=dot(d,R),dis=b*b-dot(d,d)+range*range;if(dis<.002)break;float t=-b+sqrt(dis);if(t<.025)break;L=normalize(d+R*t);}}
  sum+=w[j]*textureLod(iCaptured,vec3(yLatlong(L),float(id)),rough*iMaxLod).rgb;
 }return sum;
}`;
function assert(ok,why){if(!ok)throw Error('District light: '+why);}
export async function createTownField(g,base,irr){
 const d=irr.radiance,p=irr.positions,active=!!d;
 let atlas=g.createTexture(),grid=g.createTexture(),gridLo=[-32,-2,-82],cell=[2.,2.,2.],dims=[53,10,66],levels=d?.levels||[[1,1]],np=active?p.length:1;
 assert(np>=1&&np<=252&&np<=g.getParameter(g.MAX_ARRAY_TEXTURE_LAYERS),'invalid site count');g.bindTexture(g.TEXTURE_2D_ARRAY,atlas);g.texStorage3D(g.TEXTURE_2D_ARRAY,levels.length,g.RGBA16F,...levels[0],np);
 if(active){
  const u=new URL(d.bin,base);assert(u.origin===location.origin,'expected local radiance data');const r=await fetch(u);assert(r.ok,'capture unavailable');let a=await r.arrayBuffer();
  if(new Uint8Array(a)[0]===31)a=await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  g.bindTexture(g.TEXTURE_2D_ARRAY,atlas);let off=0;
  for(let i=0;i<levels.length;i++){let [w,h]=levels[i],len=w*h*np*4;assert(w===Math.max(1,levels[0][0]>>i)&&h===Math.max(1,levels[0][1]>>i)&&off+len*2<=a.byteLength,'invalid GGX pyramid');g.texSubImage3D(g.TEXTURE_2D_ARRAY,i,0,0,0,w,h,np,g.RGBA,g.HALF_FLOAT,new Uint16Array(a,off,len));off+=len*2;}assert(off===a.byteLength,'extra radiance bytes');
 }else{g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,0,1,1,1,g.RGBA,g.HALF_FLOAT,new Uint16Array(4));dims=[1,1,1];}
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,active?g.LINEAR_MIPMAP_LINEAR:g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,v);
 const raw=new Uint8Array(dims[0]*dims[1]*dims[2]*4);let at=0;
 if(active)for(let z=0;z<dims[2];z++)for(let y=0;y<dims[1];y++)for(let x=0;x<dims[0];x++){
  const X=gridLo[0]+(x+.5)*cell[0],Y=gridLo[1]+(y+.5)*cell[1],Z=gridLo[2]+(z+.5)*cell[2];let dd=[Infinity,Infinity,Infinity,Infinity],ix=[0,0,0,0];
  for(let k=0;k<p.length;k++){let q=p[k],dist=(q[0]-X)**2+(q[2]-Z)**2+(q[1]-Y)**2;
   if(dist<dd[3]){let j=3;while(j&&dist<dd[j-1]){dd[j]=dd[j-1];ix[j]=ix[j-1];j--;}dd[j]=dist;ix[j]=k;}}
  raw.set(ix,at);at+=4;
 }
 g.bindTexture(g.TEXTURE_3D,grid);g.texStorage3D(g.TEXTURE_3D,1,g.RGBA8UI,...dims);g.texSubImage3D(g.TEXTURE_3D,0,0,0,0,...dims,g.RGBA_INTEGER,g.UNSIGNED_BYTE,raw);
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_R,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_3D,k,v);
 let flat=new Float32Array(np*4),scale=cell.map(v=>1/v);if(active)p.forEach((q,i)=>flat.set([...q,1],i*4));let centers=g.createTexture();g.bindTexture(g.TEXTURE_2D,centers);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,np,1,0,g.RGBA,g.FLOAT,flat);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);
 return {active,sites:np,bind(U){g.activeTexture(g.TEXTURE3);g.bindTexture(g.TEXTURE_3D,grid);g.uniform1i(U('iCandidates'),3);g.activeTexture(g.TEXTURE10);g.bindTexture(g.TEXTURE_2D_ARRAY,atlas);g.uniform1i(U('iCaptured'),10);g.uniform1i(U('iTownActive'),active?1:0);g.uniform1f(U('iMaxLod'),levels.length-1);g.uniform3fv(U('iGridScale'),scale);g.uniform3fv(U('iGridLo'),gridLo);g.activeTexture(g.TEXTURE14);g.bindTexture(g.TEXTURE_2D,centers);g.uniform1i(U('iCenters'),14);}};
}
