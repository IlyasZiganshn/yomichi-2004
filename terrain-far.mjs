import {constEdgeSky} from './edge-light-coeff.mjs';
const ROOT=new URL('.',import.meta.url),HEAD='#version 300 es\nprecision highp float;precision highp int;\n';
const hashes={'imports/r24-ground-maps/7799b935d201abab09c1d47107a0d63a460ff5912dc1e3898fc63df8bcbf91d8.png':'7799b935d201abab09c1d47107a0d63a460ff5912dc1e3898fc63df8bcbf91d8','terrain-far.bin':'cc92ac52e5bdef574d6e32f908cd08bcbb92ba2328c77ad65021c562196b3d34','terrain-far-day-sun.bin':'cba06a679e340d1e478a53ee49a24af4714a95f2076c49a2d3e279f96bb3b378','terrain-far-evening-sun.bin':'5bbce68a66e99c934171ba4abb1cc3595d07a6a85dc8c76f911389b98d1baeb0'};
async function exact(path){const r=await fetch(new URL(path,ROOT));if(!r.ok)throw Error('Terrain '+r.status+' '+path);const b=await r.arrayBuffer(),h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');if(h!==hashes[path])throw Error('Terrain source SHA mismatch '+path);return b;}
const VS=HEAD+`layout(location=0)in vec3 pos;layout(location=1)in vec3 normal;layout(location=2)in vec3 macroSRGB;layout(location=3)in float disk;
uniform mat4 mvp;out vec3 p,n,c;out float visible;
void main(){p=pos;n=normal;c=macroSRGB;visible=disk;gl_Position=mvp*vec4(pos,1.);}`;
function fs(sky){return HEAD+sky+`in vec3 p,n,c;in float visible;out vec4 outColor;
uniform vec3 eye,sunDir,sunRGB,e[9];uniform vec4 clipPlane;uniform sampler2D turf;
vec3 toLinear(vec3 v){return mix(v/12.92,pow((v+.055)/1.055,vec3(2.4)),step(vec3(.04045),v));}
vec3 diffuse(vec3 N){return max(vec3(0.),e[0]+e[1]*N.x+e[2]*N.y+e[3]*N.z+e[4]*N.x*N.y+e[5]*N.y*N.z+e[6]*(3.*N.y*N.y-1.)+e[7]*N.x*N.z+e[8]*(N.x*N.x-N.z*N.z));}
void main(){
 if(dot(clipPlane,vec4(p,1.))<0.)discard;
 vec3 N=normalize(n),v=p-eye;float depth=length(v),r=length(p.xz);
 // Physically sized scanned CC0 turf fades into the actual 2004 MODIS
 // landscape macro-color, not arbitrary per-face color or a billboard.
 vec3 grass=texture(turf,p.xz/1.4).rgb,macro=toLinear(c);
 float blend=smoothstep(850.,1500.,r);
 vec3 alb=mix(grass,macro,blend);
 vec3 L=alb*(diffuse(N)+sunRGB*max(dot(N,sunDir),0.)*visible);
 // Aerial scattering is only for measured distant land, consistent at
 // the near pass boundary and declining outside the local humid valley.
 float tau=min(depth,180.)*.00085+max(depth-180.,0.)*.00014;
 vec3 direction=normalize(v);vec3 air=ySky(vec3(direction.x,max(direction.y,.018),direction.z));
 outColor=vec4(max(vec3(0.),mix(L,air,1.-exp(-tau))),1.);
}`;}
export async function createFarTerrain(g,{program,profile,optics,skyGLSL}){
 const b=await exact('terrain-far.bin');let h=new DataView(b),n=h.getUint32(4,true),ni=h.getUint32(8,true),stride=h.getUint32(12,true);if(h.getUint32(0,true)!==0x315a4859||stride!==9||n!==74015||ni!==439920||b.byteLength!==16+36*n+4*ni)throw Error('Terrain source header');
 const vis=profile.kind==='night'?new Uint8Array(n):new Uint8Array(await exact('terrain-far-'+profile.kind+'-sun.bin'));if(vis.length!==n)throw Error('Terrain solar source count');
 const va=g.createVertexArray();g.bindVertexArray(va);const vb=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,vb);g.bufferData(g.ARRAY_BUFFER,new Float32Array(b,16,n*9),g.STATIC_DRAW);
 for(let k=0;k<3;k++){g.enableVertexAttribArray(k);g.vertexAttribPointer(k,3,g.FLOAT,false,36,k*12);};const sb=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,sb);g.bufferData(g.ARRAY_BUFFER,vis,g.STATIC_DRAW);g.enableVertexAttribArray(3);g.vertexAttribPointer(3,1,g.UNSIGNED_BYTE,true,1,0);
 // Conservative actual world-space sector packets. Exact index set and
 // source vertices retained; skip only entire AABBs beyond a clip plane.
 const original=new Uint32Array(b,16+36*n,ni),vertices=new Float32Array(b,16,n*9),NS=24,parts=Array.from({length:NS},()=>({arr:[],lo:[Infinity,Infinity,Infinity],hi:[-Infinity,-Infinity,-Infinity]}));
 for(let i=0;i<ni;i+=3){let x=0,z=0;for(let q=0;q<3;q++){let k=original[i+q]*9;x+=vertices[k];z+=vertices[k+2];}let a=(Math.atan2(x,-z)+Math.PI*2)%(Math.PI*2),o=parts[Math.min(NS-1,Math.floor(NS*a/(Math.PI*2)))];for(let q=0;q<3;q++){let ix=original[i+q],k=ix*9;o.arr.push(ix);for(let j=0;j<3;j++){o.lo[j]=Math.min(o.lo[j],vertices[k+j]-.01);o.hi[j]=Math.max(o.hi[j],vertices[k+j]+.01);}}}
 const reordered=new Uint32Array(ni);let off=0;for(let o of parts){o.offset=off;o.count=o.arr.length;reordered.set(o.arr,off);off+=o.count;delete o.arr;}if(off!==ni)throw Error('Terrain sector coverage');
 const ib=g.createBuffer();g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,ib);g.bufferData(g.ELEMENT_ARRAY_BUFFER,reordered,g.STATIC_DRAW);g.bindVertexArray(null);
 function sectorVisible(o,M){for(let a=0;a<3;a++)for(let sign of [-1,1]){let h=M[15]+sign*M[12+a];for(let k=0;k<3;k++){let f=M[k*4+3]+sign*M[k*4+a];h+=f*(f<0?o.lo[k]:o.hi[k]);}if(h<0)return false;}return true;}
 const tr=g.createTexture();g.activeTexture(g.TEXTURE5);g.bindTexture(g.TEXTURE_2D,tr);const resp=await exact('imports/r24-ground-maps/7799b935d201abab09c1d47107a0d63a460ff5912dc1e3898fc63df8bcbf91d8.png');const bitmap=await createImageBitmap(new Blob([resp],{type:'image/png'}),{colorSpaceConversion:'none',premultiplyAlpha:'none'});g.texImage2D(g.TEXTURE_2D,0,g.SRGB8_ALPHA8,g.RGBA,g.UNSIGNED_BYTE,bitmap);bitmap.close();g.generateMipmap(g.TEXTURE_2D);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.REPEAT);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.REPEAT);
 const pr=program(g,VS,fs(skyGLSL)),U=k=>g.getUniformLocation(pr,k);let draws=0,submitted=0,lastSectors=0;
 return {draw(m,eye,clip){
  // Keep exactly the reflected/main view mapping; alter only the depth
  // row. Render real distant relief before ordinary .07–180m near pass.
  const far=15000,near=1,M=new Float32Array(m),k=(far+near)/(far-near),j=-2*far*near/(far-near);for(let i=0;i<4;i++)M[i*4+2]=k*M[i*4+3];M[14]+=j;
  g.depthMask(true);g.enable(g.DEPTH_TEST);g.disable(g.CULL_FACE);g.useProgram(pr);g.bindVertexArray(va);optics.bindSky(pr);g.activeTexture(g.TEXTURE5);g.bindTexture(g.TEXTURE_2D,tr);g.uniform1i(U('turf'),5);g.uniform3fv(U('e[0]'),constEdgeSky[profile.kind].flat());g.uniform3fv(U('sunDir'),profile.solarDirection);g.uniform3fv(U('sunRGB'),profile.solarEoverPi);g.uniform3fv(U('eye'),eye);g.uniform4fv(U('clipPlane'),clip);g.uniformMatrix4fv(U('mvp'),false,M);lastSectors=0;submitted=0;for(let o of parts){if(!o.count||!sectorVisible(o,M))continue;g.drawElements(g.TRIANGLES,o.count,g.UNSIGNED_INT,o.offset*4);lastSectors++;submitted+=o.count/3;}g.clear(g.DEPTH_BUFFER_BIT);draws++;
 },stats:()=>({triangles:ni/3,vertices:n,draws,submittedTriangles:submitted,submittedSectors:lastSectors,sectorCount:NS,wireSHA256:hashes['terrain-far.bin'],profile:profile.kind})};
}
