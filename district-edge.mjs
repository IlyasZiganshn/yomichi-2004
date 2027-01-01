// R16 individually reconstructed edge dwellings: separate, immutable mesh, not a sky/fog mask.
// The authored playable district, BVH, original baked irradiance/shadow evidence,
// colliders and NPC-free game logic remain untouched. Same scanned native maps
// and locally measured angular HDR sky. All shader loops bounded/explicit; no
// sampler2DShadow, dynamic index arrays or implicit texture gradient in a loop.
import {cascadeShadowGLSL} from './cascade-shadow.mjs?v=r22south';
import {townGLSL} from './town-field.mjs?v=r22south';
import {mixedSunGLSL} from './mixed-sun.mjs?v=r22south';
import {normalize,look,mul,ortho} from './math.js';
import {constEdgeSky} from './edge-light-coeff.mjs';
const HEAD='#version 300 es\nprecision highp float; precision highp int;\n';
const VS=HEAD+`
layout(location=0)in vec3 aPos;
layout(location=1)in vec3 aNormal;
layout(location=2)in vec2 aUv;
layout(location=3)in vec4 aTintTile;
layout(location=4)in vec4 aData;
uniform mat4 mvp;uniform float edgeTime;
out vec3 p;out vec3 n;out vec3 tint;out vec2 uv;flat out int tile;out vec2 meta;flat out int edgeKind;
void main(){
 p=aPos;n=aNormal;uv=aUv;tint=aTintTile.rgb;tile=int(round(aTintTile.w));meta=aData.xy;edgeKind=int(round(aData.w));
 // Tiny measured scale sway: only source-like leaf cards, never houses/roads.
 p.x+=aData.z*(.052*sin(aPos.x*.34+aPos.z*.21+edgeTime*.83)+.024*sin(aPos.y*.7-edgeTime*1.19));
 p.z+=aData.z*.032*sin(aPos.z*.57+aPos.x*.21+edgeTime*.91);
 gl_Position=mvp*vec4(p,1.);
}`;
const FSInputs=`in vec3 p;in vec3 n;in vec3 tint;in vec2 uv;flat in int tile;in vec2 meta;flat in int edgeKind;
uniform highp sampler2DArray edgeColor;uniform highp sampler2DArray edgeSurface;`;
const depthFS=HEAD+FSInputs+`void main(){if(tile==1||(tile==7&&n.y>.85))discard;if(tile==8||tile==10||tile==23){vec4 texel=texture(edgeColor,vec3(uv,float(tile)));if(texel.a<.50)discard;}}`;
function shader(skyGLSL){return HEAD+FSInputs+skyGLSL+`vec2 yLatlong(vec3 d){return vec2(fract(atan(d.z,d.x)*.1591549431+.5),asin(clamp(d.y,-1.,1.))*.3183098862+.5);}`+cascadeShadowGLSL+townGLSL+mixedSunGLSL("edgeMeasuredSun",true)+`
uniform highp sampler2D edgeShadow;uniform highp sampler2DArray archColor;uniform highp sampler2DArray archSurface;
uniform mat4 edgeLM,edgeNativeLM;uniform vec3 eye,sunDir,sunRGB;
uniform highp sampler2D edgeNativeShadow,yDFG;uniform highp sampler2DArray edgeDiffuseSH;
uniform vec3 e0,e1,e2,e3,e4,e5,e6,e7,e8;
uniform vec4 edgeClip;uniform float edgeTexel,edgeLamp;
out vec4 outColor;
vec3 toLinear(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));}
vec3 diffuseField(vec3 N){return max(vec3(0.0),e0+e1*N.x+e2*N.y+e3*N.z+e4*(N.x*N.y)+e5*(N.y*N.z)+e6*(3.*N.y*N.y-1.)+e7*N.x*N.z+e8*(N.x*N.x-N.z*N.z));}
float shadowAt(vec3 P,vec3 N){
 vec4 v=edgeLM*vec4(P+N*.027,1.);
 vec3 q=v.xyz*.5+.5;
 if(q.x<=0.||q.x>=1.||q.y<=0.||q.y>=1.||q.z<=0.||q.z>=1.)return 1.0;
 float z=q.z-.00055-.00032*(1.-max(0.,dot(N,sunDir)));vec2 o=vec2(edgeTexel*.85);
 return .25*(yDepthCompare(edgeShadow,vec3(q.xy+o,z))+yDepthCompare(edgeShadow,vec3(q.xy-o,z))+yDepthCompare(edgeShadow,vec3(q.xy+vec2(-o.x,o.y),z))+yDepthCompare(edgeShadow,vec3(q.xy+vec2(o.x,-o.y),z)));
}
float physicalEdgeWeight(vec3 P){
  // Measured probe coverage of the now physically accessible southern district.
  return iTownActive?smoothstep(-52.,-47.,P.x)*(1.-smoothstep(15.5,20.,P.x))*smoothstep(9.,14.,P.z)*(1.-smoothstep(61.,65.,P.z)):0.;
 }
 float nativeEdgeVisible(vec3 P,vec3 N){vec3 q=(edgeNativeLM*vec4(P+N*.016,1.)).xyz*.5+.5;
  if(min(min(q.x,q.y),q.z)<0.||max(max(q.x,q.y),q.z)>1.)return 1.;
  float z=q.z-.00022-.00029*(1.-max(dot(N,sunDir),0.));return yDepthCompare(edgeNativeShadow,vec3(q.xy,z));}
 void main(){
  if(dot(edgeClip,vec4(p,1.))<0.)discard;
 vec2 gx=dFdx(uv),gy=dFdy(uv);vec4 texel=tile<24?textureGrad(edgeColor,vec3(uv,float(tile)),gx,gy):textureGrad(archColor,vec3(uv,float(tile-24)),gx,gy);
 bool foliage=tile==8||tile==10||tile==23;
 if(foliage&&texel.a<.5)discard;
 vec3 C=toLinear(clamp(texel.rgb*tint,vec3(.008),vec3(1.)));
 vec3 N=normalize(n),V=normalize(eye-p);if(dot(N,V)<0.)N=-N;vec3 Ng=N;float local=physicalEdgeWeight(p);
 vec3 matData=(tile<24?textureGrad(edgeSurface,vec3(uv,float(tile)),gx,gy):textureGrad(archSurface,vec3(uv,float(tile-24)),gx,gy)).rgb;
 if(edgeKind==1){
  float F=.04258+.95742*pow(1.-max(dot(N,V),0.),5.),R=2.*F/(1.+F);
  vec3 rd=reflect(-V,N);vec3 env=textureLod(yAngularSky,vec2(fract(atan(rd.z,rd.x)*.1591549431+1.),clamp(rd.y,0.,1.)),1.).rgb;
  // Window is one sheet over individually modelled reveals/interior shades;
  // two-interface Fresnel reflection and neutral transmission. No opaque
  // fake-blue facade. Backing geometry is depth tested in the opaque pass.
  if(rd.y<0.)env=diffuseField(rd)*.36;
  if(local>.001){TownBlend field=iWeights(p+Ng*.08,Ng);env=mix(env,iSpec(field,p,rd,.18),local);}
  float opacity=clamp(R+.035,.07,.98);
  outColor=vec4(max(vec3(0.),env*R/opacity*tint),opacity);return;
 }
 vec3 dp1=dFdx(p),dp2=dFdy(p);vec2 du=dFdx(uv),dv=dFdy(uv);float det=du.x*dv.y-du.y*dv.x;vec3 T=dp1*dv.y-dp2*du.y;T-=N*dot(N,T);
 if(abs(det)>1e-7&&dot(T,T)>1e-12&&tile!=0&&!foliage){T=normalize(T)*sign(det);vec3 B=normalize(cross(N,T))*sign(det);vec2 xy=(matData.rg*2.-1.)*.57;N=normalize(T*xy.x+B*xy.y+N*sqrt(max(.03,1.-dot(xy,xy))));}
 float nl=max(dot(N,sunDir),0.),nv=max(dot(N,V),.001),vis=shadowAt(p,N);
  if(local>.001){float allStatic=vis*nativeEdgeVisible(p,Ng)*importedVisibility(p,Ng);vis=mix(vis,allStatic,local);}
  vec2 disk=foliage?vec2(1.,0.):yMixedSun(p,Ng);
  vis=mix(vis,disk.x,disk.y);
 float metal=edgeKind==3?.82:0.;float rough=foliage?.82:clamp(matData.b,metal>0.?.24:.38,.96);vec3 H=normalize(sunDir+V);
 float nh=max(dot(N,H),0.),vh=max(dot(V,H),0.),a=rough*rough,a2=a*a,denom=nh*nh*(a2-1.)+1.;
 float D=a2/max(3.14159265*denom*denom,1e-7);
 float G=2.*nl/max(.001,nl+sqrt(a2+(1.-a2)*nl*nl))*2.*nv/max(.001,nv+sqrt(a2+(1.-a2)*nv*nv));
 vec3 F0=mix(vec3(.038),C,metal);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
 vec3 E=diffuseField(N)*meta.x,back=diffuseField(-N),ambientSpec=vec3(0.);
  if(local>.001){TownBlend field=iWeights(p+Ng*.08,Ng);
    E=mix(E,iDiffuse(edgeDiffuseSH,field,N),local); if(foliage)back=mix(back,iDiffuse(edgeDiffuseSH,field,-N),local);
    vec2 ab=textureLod(yDFG,vec2(nv,rough),0.).rg;ambientSpec=iSpec(field,p,reflect(-V,N),rough)*(F0*ab.x+ab.y)*local;
  }
  vec3 L=(C*E+C*sunRGB*nl*vis)*(1.-F0)*(1.-metal)+ambientSpec;
 L+=sunRGB*3.14159265*nl*vis*D*G*F/max(.002,4.*nl*nv);
 if(foliage)L+=.07*C*(back+sunRGB*max(dot(-N,sunDir),0.)*vis);
 // Low-level domestic light behind glazed source-like window panels; no NPCs.
 L+=meta.y*edgeLamp*vec3(1.,.67,.34);
 // Existing scene's physical distance coefficient; not a blanket fog hide.
 L=mix(L,ySky(normalize(p-eye)),1.-exp(-length(p-eye)*.00085));
 outColor=vec4(max(L,vec3(0.)),1.);
}`}
export async function createDistrictEdge(g,{program,arrays,profile,optics,dielectric,edgeField,skyGLSL,bytes}){
 // The 23 exact geometry ranges are independently frustum culled by AABB,
 // no distance LOD or replacement silhouette. Original non-house infill
 // remains a distinct unchanged draw. All static opaque objects cast depth.
 const lots=[[32334,51351,979593,138,-49.29899978637695,-0.035999998450279236,21.618000030517578,-42.500999450683594,6.993000030517578,30.14299964904785],[83685,60159,979731,78,-35.41899871826172,-0.22599999606609344,44.30699920654297,-26.7810001373291,4.507999897003174,53.939998626708984],[143844,47421,979809,174,-45.78799819946289,-0.1809999942779541,45.768001556396484,-38.21200180053711,6.900000095367432,54.792999267578125],[191265,50835,979983,210,-11.642999649047852,-0.2460000067949295,57.262001037597656,-3.436000108718872,6.817999839782715,66.73799896240234],[242100,23607,980193,174,-53.487998962402344,-0.057999998331069946,33.518001556396484,-44.512001037597656,6.888999938964844,43.84299850463867],[265707,52473,980367,150,73.53299713134766,0.48899999260902405,27.149999618530273,81.4280014038086,7.5960001945495605,34.849998474121094],[318180,44451,980517,204,82.86199951171875,0.7009999752044678,29.56599998474121,90.13800048828125,7.619999885559082,38.51300048828125],[362631,32205,980721,162,91.54199981689453,0.7689999938011169,33.97700119018555,98.45800018310547,7.540999889373779,42.86199951171875],[394836,40749,980883,204,70.40699768066406,-0.09099999815225601,13.711999893188477,77.9739990234375,7.000999927520752,21.88800048828125],[435585,18291,981087,150,80.81800079345703,0.878000020980835,16.16200065612793,87.54299926757812,7.535999774932861,23.437999725341797],[453876,41781,981237,180,-29.54800033569336,-0.09399999678134918,-83.54299926757812,-22.45199966430664,7.060999870300293,-75.13600158691406],[495657,55857,981417,150,-39.8489990234375,-0.1899999976158142,-77.64299774169922,-32.1510009765625,6.5289998054504395,-69.23600006103516],[551514,49755,981567,234,21.36199951171875,-0.14800000190734863,-79.61399841308594,29.63800048828125,6.728000164031982,-70.50700378417969],[601269,48327,981801,78,31.33099937438965,-0.0860000029206276,-82.13999938964844,38.66899871826172,4.568999767303467,-72.70700073242188],[649596,53439,981879,204,-47.24300003051758,-0.11900000274181366,-66.63800048828125,-38.63600158691406,6.7870001792907715,-57.36199951171875],[703035,13443,982083,78,-50.14799880981445,-0.019999999552965164,-75.88300323486328,-42.80500030517578,4.74399995803833,-68.51699829101562],[716478,66009,982161,174,29.167999267578125,-0.22599999606609344,-61.76900100708008,38.19300079345703,6.692999839782715,-52.23099899291992],[782487,29697,982335,150,41.652000427246094,-0.03999999910593033,-64.14299774169922,48.74800109863281,6.827000141143799,-55.61800003051758],[812184,21513,982485,84,-14.173999786376953,-0.11999999731779099,33.89099884033203,-9.425999641418457,4.281000137329102,40.62799835205078],[833697,20835,982569,54,-16.347000122070312,-0.23800000548362732,47.65700149536133,-11.253000259399414,4.139999866485596,53.59000015258789],[854532,20295,982623,114,-8.75,-0.25099998712539673,48.74300003051758,-4.150000095367432,6.514999866485596,54.79499816894531],[874827,16041,982737,78,80.31099700927734,0.8420000076293945,7.809000015258789,85.18900299072266,5.548999786376953,14.23799991607666],[890868,30945,982815,138,87.35299682617188,0.9850000143051147,7.560999870300293,92.84700012207031,7.814000129699707,14.678000450134277]];
 const prefix=32334,suffix=921813;
 const path=new URL('./edge-scene-indexed.bin.gz',import.meta.url).href;
 const raw=await bytes(path),dv=new DataView(raw);
 // YEI1 stores only exact unique interleaved 64-byte vertex tuples, followed
 // by the original ordered triangle corner stream as little-endian uint32.
 // Original YED2 remains the unchanged physical-GI authoring source.
 if(raw.byteLength<20||dv.getUint32(0,true)!==0x31494559||dv.getUint32(8,true)!==16)throw Error('Invalid indexed district infill data');
 const count=dv.getUint32(4,true),opaqueCount=dv.getUint32(12,true),storedVertices=dv.getUint32(16,true);
 if(count!==982953||opaqueCount!==979593||storedVertices!==676064||count%3||opaqueCount%3||raw.byteLength!==20+storedVertices*64+count*4)throw Error('Invalid indexed district mesh length');
 if(storedVertices-1>g.getParameter(g.MAX_ELEMENT_INDEX))throw Error('Unsupported indexed district vertex range');
 const data=new Float32Array(raw,20,storedVertices*16),indices=new Uint32Array(raw,20+storedVertices*64,count),vao=g.createVertexArray(),buf=g.createBuffer(),indexBuf=g.createBuffer();
 // WebGL2 stores ELEMENT_ARRAY_BUFFER binding in the VAO; never reassign
 // vertex and index data to the same WebGLBuffer.
 g.bindVertexArray(vao);g.bindBuffer(g.ARRAY_BUFFER,buf);g.bufferData(g.ARRAY_BUFFER,data,g.STATIC_DRAW);
 for(let i=0;i<indices.length;i++)if(indices[i]>=storedVertices)throw Error('Invalid indexed district corner index');
 g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,indexBuf);g.bufferData(g.ELEMENT_ARRAY_BUFFER,indices,g.STATIC_DRAW);
 const drawRange=(start,n)=>g.drawElements(g.TRIANGLES,n,g.UNSIGNED_INT,start*4);
 [[0,3,0],[1,3,12],[2,2,24],[3,4,32],[4,4,48]].forEach(([i,n,o])=>{g.enableVertexAttribArray(i);g.vertexAttribPointer(i,n,g.FLOAT,false,64,o)});
 // The two texture arrays preserve independent sRGB colour and raw linear
 // normal/roughness channels. Sequential uploads bound decode memory.
 const materialNames=['plaster','white','agedWood','cedar','yakisugi','roof','paintedMetal','flatMetal'];
 async function loadArch(channel){
  const t=g.createTexture();g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D_ARRAY,t);
  g.texStorage3D(g.TEXTURE_2D_ARRAY,10,g.RGBA8,512,512,8);
  for(const [i,name] of materialNames.entries()){
   const url=new URL('./edge-materials/'+name+'-'+channel+'.webp',import.meta.url);
   const response=await fetch(url);if(!response.ok)throw Error('District facade material '+response.status+' '+name);
   const img=await createImageBitmap(await response.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none'});
   if(img.width!==512||img.height!==512){img.close();throw Error('District facade texture size '+name)}
   g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,i,512,512,1,g.RGBA,g.UNSIGNED_BYTE,img);img.close();
  }
  g.generateMipmap(g.TEXTURE_2D_ARRAY);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MAG_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_WRAP_S,g.REPEAT);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_WRAP_T,g.REPEAT);
  return t;
 }
 const archColor=await loadArch('base'),archSurface=await loadArch('packed');
 const lit=program(g,VS,shader(skyGLSL)),depth=program(g,VS,depthFS),sun=normalize(profile.solarDirection);
 // Standalone depth atlas – it cannot invalidate or contaminate existing baked
 // optical fields. It is a directional cast shadow within the added geometry.
 const size=Math.min(1024,g.getParameter(g.MAX_TEXTURE_SIZE)),tex=g.createTexture(),fbo=g.createFramebuffer();
 g.bindTexture(g.TEXTURE_2D,tex);g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,size,size);
 for(const[k,v]of [[g.TEXTURE_COMPARE_MODE,g.NONE],[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
 const center=[0,0,1],sunPos=center.map((v,i)=>v+sun[i]*205),lm=mul(ortho(166,166,1,430),look(sunPos,sun.map(v=>-v)));
 const set=(p,n,v)=>g.uniform1i(g.getUniformLocation(p,n),v),vec=(p,n,v)=>g.uniform3fv(g.getUniformLocation(p,n),v);
 const bindArrays=(p)=>{g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D_ARRAY,arrays[0]);set(p,'edgeColor',0);g.activeTexture(g.TEXTURE1);g.bindTexture(g.TEXTURE_2D_ARRAY,arrays[1]);set(p,'edgeSurface',1);};
 g.bindFramebuffer(g.FRAMEBUFFER,fbo);g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,tex,0);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);
 if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('District infill depth framebuffer incomplete');
 g.viewport(0,0,size,size);g.enable(g.DEPTH_TEST);g.depthMask(true);g.disable(g.CULL_FACE);g.disable(g.BLEND);g.clear(g.DEPTH_BUFFER_BIT);
 if(profile.solarElevationDegrees>0){g.useProgram(depth);g.bindVertexArray(vao);bindArrays(depth);g.uniformMatrix4fv(g.getUniformLocation(depth,'mvp'),false,lm);g.uniform1f(g.getUniformLocation(depth,'edgeTime'),0);drawRange(0,opaqueCount)}
 g.bindFramebuffer(g.FRAMEBUFFER,null);g.bindVertexArray(null);g.useProgram(null);
 const cols=constEdgeSky[profile.kind]||constEdgeSky.day,uniforms=new Map();const U=n=>{if(!uniforms.has(n))uniforms.set(n,g.getUniformLocation(lit,n));return uniforms.get(n)};
 let visibleLots=0,visibleTriangles=0;
 function inFrustum(m,b){
  // Six homogeneous clip half-spaces; select the AABB support vertex of
  // each plane. A house that intersects the plane is always retained.
  for(let k=0;k<3;k++)for(const sign of [-1,1]){
   const x=m[3]+sign*m[k],y=m[7]+sign*m[k+4],z=m[11]+sign*m[k+8],w=m[15]+sign*m[k+12];
   if(x*(x<0?b[4]:b[7])+y*(y<0?b[5]:b[8])+z*(z<0?b[6]:b[9])+w<0)return false;
  }
  return true;
 }
 return {
   draw(vM,P,clip,time,glassOnly=false){
    g.enable(g.DEPTH_TEST);g.depthMask(true);g.disable(g.CULL_FACE);g.disable(g.BLEND);g.useProgram(lit);g.bindVertexArray(vao);bindArrays(lit);optics.bindSky(lit);g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D_ARRAY,archColor);g.uniform1i(U("archColor"),4);g.activeTexture(g.TEXTURE8);g.bindTexture(g.TEXTURE_2D_ARRAY,archSurface);g.uniform1i(U("archSurface"),8);dielectric.bind(lit);edgeField(lit);
    g.activeTexture(g.TEXTURE2);g.bindTexture(g.TEXTURE_2D,tex);g.uniform1i(U('edgeShadow'),2);
    g.uniformMatrix4fv(U('mvp'),false,vM);g.uniformMatrix4fv(U('edgeLM'),false,lm);g.uniform3fv(U('eye'),P);g.uniform3fv(U('sunDir'),sun);g.uniform3fv(U('sunRGB'),profile.solarEoverPi);
    g.uniform4fv(U('edgeClip'),clip);g.uniform1f(U('edgeTime'),time);g.uniform1f(U('edgeTexel'),1/size);g.uniform1f(U('edgeLamp'),profile.kind==='day'?0:.008*profile.radianceScale);
    for(let i=0;i<9;i++)g.uniform3fv(U('e'+i),cols[i]);
    const visible=lots.filter(b=>inFrustum(vM,b));
    if(!glassOnly){drawRange(0,prefix);drawRange(suffix,opaqueCount-suffix);
     visibleLots=visible.length;visibleTriangles=(prefix+opaqueCount-suffix)/3;
     for(const b of visible){drawRange(b[0],b[1]);visibleTriangles+=(b[1]+b[3])/3;}
     g.bindVertexArray(null);return;}

    // All glass sheets are separate geometry and exactly depth-tested
    // against opaque backing. Sort per lot, no depth writes, restore state.
    if(visible.length){visible.sort((a,b)=>{
     const d=r=>(P[0]-(r[4]+r[7])*.5)**2+(P[1]-(r[5]+r[8])*.5)**2+(P[2]-(r[6]+r[9])*.5)**2;return d(b)-d(a)});
     g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);g.depthMask(false);for(const b of visible)drawRange(b[2],b[3]);g.depthMask(true);g.disable(g.BLEND);}
    g.bindVertexArray(null);
   },stats:()=>({triangles:count/3,vertices:count,shadow:size,kind:profile.kind,visibleLots,visibleTriangles,lots:lots.length,vertexBytes:storedVertices*64,indexBytes:count*4,geometryBytes:storedVertices*64+count*4,storedVertices,expandedVertexBytes:count*64,indexed:true,textureBytes:22369600})
 };
}
