// Exact expanded physical field, no fallback to old corridor light.
// Static shader source constants only from validated pinned metadata.
const req=(v,m)=>{if(!v)throw Error(m)},sha=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
const hash=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const same=(a,b)=>Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>v===b[i]);
const SOURCE='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266',REG='b4ea05053d89f3b9bb7643166f135cae0b912749956ee1f4616698465d04014a';
const ROOMS=['hinata','w4','e5','w6-g','w7-g','w7-u','w8-g','w9-g','w9-u','w10-g','w10-u','w11-g'];
const COUNTS=[30,18,18,8,8,8,8,8,8,8,8,8];
const finite3=a=>Array.isArray(a)&&a.length===3&&a.every(v=>Number.isFinite(v)&&Math.abs(v)<1000);
const dim3=a=>finite3(a)&&a.every(v=>Number.isInteger(v)&&v>=2&&v<=2048);
export function verifyWestMeta(m,b){
 req(hash(b?.metadataSHA256)&&hash(b?.inputDigest)&&hash(b?.canonicalGeometry)&&Array.isArray(b?.artSHA256)&&b.artSHA256.length===8&&b.artSHA256.every(hash),'No exact expanded physical binding');
 req(m.schema==='yomichi/west-neighborhood-candidate-lightfield/1'&&m.sourceManifestSHA256===SOURCE&&m.sourceRegistrySHA256===REG&&same(m.sourceArtSHA256,b.artSHA256)&&m.sourceTriangles===6327907&&m.probeCount===234&&m.inputDigest===b.inputDigest&&m.canonicalGeometry===b.canonicalGeometry&&m.runtimeApproval===false,'Expanded field source identity');
 req(same(m.roomOrder,ROOMS)&&Object.keys(m.domains).length===13&&Object.keys(m.roomBounds).length===12,'Expanded domain coverage');
 const o=m.domains.outdoor;req(same(o.origin,[-82,-.15,-46])&&same(o.dim,[101,35,73])&&o.stepM===1&&same(o.stepXYZ,[1,.25,1])&&o.probeCount===96,'Expanded outdoor domain identity');
 let z=0,nx=0,ny=0;
 for(const [i,name]of ROOMS.entries()){
  const q=m.domains[name],a=m.roomBounds[name];req(finite3(q.origin)&&dim3(q.dim)&&q.stepM===.25&&q.probeCount===COUNTS[i]&&Array.isArray(a)&&a.length===2&&finite3(a[0])&&finite3(a[1])&&a[0].every((v,j)=>v<a[1][j]),'Expanded room identity '+name);
  req(q.origin.every((v,j)=>Math.abs(v-a[0][j]-.025)<1e-7)&&q.dim.every((v,j)=>v===Math.ceil((a[1][j]-.025-q.origin[j])/.25)+1),'Expanded room grid identity '+name);
  req(q.irrZ===7*z&&q.selZ===z,'Expanded atlas offset '+name);z+=q.dim[2];nx=Math.max(nx,q.dim[0]);ny=Math.max(ny,q.dim[1]);
 }
 req(z*7<=2048&&same(m.indoorAtlas.irrDim,[nx,ny,z*7])&&same(m.indoorAtlas.selDim,[nx,ny,z]),'Expanded atlas dimension identity');
 req(m.specularMips.length===6&&m.probeInfo.count===234&&m.probeInfo.height===8,'Expanded probe ABI');return true;
}
async function bytes(url){let r=await fetch(url);req(r.ok,'Expanded field HTTP '+r.status+' '+url);return new Uint8Array(await r.arrayBuffer());}
async function decode(d){return d[0]===31&&d[1]===139?new Uint8Array(await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()):d;}
export async function readWestMeta(base,b){
 req(hash(b?.metadataSHA256),'Expanded field not physically bound');const raw=await bytes(new URL('west-neighborhood-lightfield.json',base));req(await sha(raw)===b.metadataSHA256,'Expanded field exact metadata SHA changed');const m=JSON.parse(new TextDecoder().decode(raw));verifyWestMeta(m,b);return m;
}
function fmt(g,target,t,min=g.NEAREST,mag=g.NEAREST,wrap=g.CLAMP_TO_EDGE){g.bindTexture(target,t);g.texParameteri(target,g.TEXTURE_MIN_FILTER,min);g.texParameteri(target,g.TEXTURE_MAG_FILTER,mag);g.texParameteri(target,g.TEXTURE_WRAP_S,wrap);g.texParameteri(target,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);if(target===g.TEXTURE_3D)g.texParameteri(target,g.TEXTURE_WRAP_R,g.CLAMP_TO_EDGE);}
export async function loadWestField(g,base,b,m){
 verifyWestMeta(m,b);const N=m.probeCount;
 async function file(q,n){req(q&&hash(q.packedSHA256)&&hash(q.rawSHA256)&&q.rawBytes===n&&Number.isInteger(q.packedBytes)&&q.packedBytes>0&&/^[a-z0-9-]+\.bin\.gz$/.test(q.path),'Expanded binary metadata');const z=await bytes(new URL(q.path,base));req(z.length===q.packedBytes&&await sha(z)===q.packedSHA256,'Expanded packed SHA '+q.path);const u=await decode(z);req(u.length===n&&await sha(u)===q.rawSHA256,'Expanded raw SHA '+q.path);return u;}
 const o=m.domains.outdoor.dim,irDim=m.indoorAtlas.irrDim,selDim=m.indoorAtlas.selDim;
 req(g.getParameter(g.MAX_3D_TEXTURE_SIZE)>=Math.max(...irDim,...o.slice(0,2),o[2]*7)&&g.getParameter(g.MAX_ARRAY_TEXTURE_LAYERS)>=N&&g.getParameter(g.MAX_TEXTURE_IMAGE_UNITS)>=16,'Insufficient expanded 3D texture limits');
 async function volume(q,r,dim,sd){const [w,h,d]=dim,[x,y,z]=sd,ir=await file(q,w*h*d*8),sel=await file(r,x*y*z*4);req(sel.every(v=>v<=N),'Expanded invalid probe IDs');const it=g.createTexture(),st=g.createTexture();fmt(g,g.TEXTURE_3D,it,g.LINEAR,g.LINEAR);g.texImage3D(g.TEXTURE_3D,0,g.RGBA16F,w,h,d,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(ir.buffer,ir.byteOffset,ir.byteLength/2));fmt(g,g.TEXTURE_3D,st);g.texImage3D(g.TEXTURE_3D,0,g.RGBA8UI,x,y,z,0,g.RGBA_INTEGER,g.UNSIGNED_BYTE,sel);return {irr:it,selection:st};}
 const d=m.domains.outdoor,domains={outdoor:await volume(d.irradiance,d.selection,[o[0],o[1],o[2]*7],o),indoor:await volume(m.indoorAtlas.irradiance,m.indoorAtlas.selection,irDim,selDim)};
 const spec=g.createTexture();fmt(g,g.TEXTURE_2D_ARRAY,spec,g.LINEAR_MIPMAP_LINEAR,g.LINEAR,g.REPEAT);g.texStorage3D(g.TEXTURE_2D_ARRAY,6,g.RGBA16F,64,32,N);
 for(let i=0;i<6;i++){const q=m.specularMips[i],w=64>>i,h=32>>i;req(q.width===w&&q.height===h&&q.layers===N&&Math.abs(q.roughness-i/5)<1e-7,'Expanded roughness ABI');const a=await file(q,w*h*N*8);g.texSubImage3D(g.TEXTURE_2D_ARRAY,i,0,0,0,w,h,N,g.RGBA,g.HALF_FLOAT,new Uint16Array(a.buffer,a.byteOffset,a.byteLength/2));}
 const lut=g.createTexture(),br=await file(m.brdf,96*96*4);req(m.brdf.width===96&&m.brdf.height===96,'Expanded BRDF ABI');fmt(g,g.TEXTURE_2D,lut,g.LINEAR,g.LINEAR);g.texImage2D(g.TEXTURE_2D,0,g.RG16F,96,96,0,g.RG,g.HALF_FLOAT,new Uint16Array(br.buffer,br.byteOffset,br.byteLength/2));
 const p=await file(m.probeInfo,N*8*16),pp=g.createTexture();fmt(g,g.TEXTURE_2D,pp);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,N,8,0,g.RGBA,g.FLOAT,new Float32Array(p.buffer,p.byteOffset,p.byteLength/4));req(g.getError()===0&&!g.isContextLost(),'Expanded field GPU allocation failed');
 return {metadata:m,domains,spec,lut,positions:pp,metadataSHA256:b.metadataSHA256};
}
// GLSL static branches generated only after exact metadata verification;
// no variable-sized arrays or dynamic loops for the domain mapping.
const f=x=>{req(Number.isFinite(x)&&Math.abs(x)<4096,'Invalid static GLSL constant');return Number(x).toFixed(9);};
const v=a=>'vec'+a.length+'('+a.map(f).join(',')+')';
export function expandedShader(source,m,b){
 verifyWestMeta(m,b);
 const o=m.domains.outdoor,[nx,ny,nz]=m.indoorAtlas.irrDim;
 let code='int roomIndex(vec3 p){\n';
 for(const [i,n]of ROOMS.entries()){let q=m.roomBounds[n];code+='if(insideBox(p,'+v(q[0])+','+v(q[1])+'))return '+(i+1)+';\n';}
 code+='return 0;}\nvec3 fieldCoord(vec3 p,int rid){\n';
 for(const [i,n]of ROOMS.entries()){let q=m.domains[n];code+='if(rid=='+(i+1)+')return clamp((p-'+v(q.origin)+')/.25,vec3(0.),'+v(q.dim.map(x=>x-1))+');\n';}
 code+='return (p-'+v(o.origin)+')/'+v(o.stepXYZ)+';}\nvec4 candidateBand(vec3 q,int rid,float band){\n';
 for(const [i,n]of ROOMS.entries()){let q=m.domains[n];code+='if(rid=='+(i+1)+')return texture(roomVolume,vec3((q.xy+.5)/'+v([nx,ny])+',(q.z+.5+'+f(q.irrZ)+'+band*'+f(q.dim[2])+')/'+f(nz)+'));\n';}
 code+='return texture(pilotVolume,vec3((q.xy+.5)/'+v(o.dim.slice(0,2))+',(q.z+.5+band*'+f(o.dim[2])+')/'+f(o.dim[2]*7)+'));}\nuvec4 selectedProbeIDs(vec3 q,int rid){ivec3 c=ivec3(floor(q+.5));\n';
 for(const [i,n]of ROOMS.entries()){let q=m.domains[n];code+='if(rid=='+(i+1)+'){c.z+='+q.selZ+';return texelFetch(roomSelection,c,0);}\n';}
 code+='return texelFetch(outerSelection,c,0);}\n';
 const start=source.indexOf('int roomIndex(vec3 p){'),end=source.indexOf('vec2 probeUV(vec3 d){');req(start>=0&&end>start&&source.indexOf('int roomIndex(vec3 p){',start+1)<0,'Expanded shader source ABI changed');
 const rest=source.slice(end);req(rest.split('vec3(36.,8.,72.)').length===3,'Expanded exterior bounds ABI changed');
 return source.slice(0,start)+code+rest.replaceAll('vec3(36.,8.,72.)',v(o.dim.map(x=>x-1)));
}
