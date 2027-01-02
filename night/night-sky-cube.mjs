// Native low-angular sky and physical profile remain untouched. This texture is
// visible skybox only, with six exact spherical direction faces and solid-angle
// weighted mip levels. No extra fragment sampler on world/material programs.
export const nightSkyDisplayGLSL=`
uniform highp samplerCube yNightSkyCube;
vec3 yNightSky(vec3 d){return texture(yNightSkyCube,normalize(d)).rgb;}
`;
const check=(ok,why)=>{if(!ok)throw Error('Night sky cube: '+why)};
const sha=async u=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',u)),x=>x.toString(16).padStart(2,'0')).join('');
export async function loadNightSkyCube(g,profile,metaSHA){
 check(profile.kind==='night'&&globalThis.crypto?.subtle,'requires verified night profile/secure origin');
 const base=new URL('./',location.href),get=async name=>{const u=new URL(name,base);check(u.origin===location.origin,'foreign resource');const r=await fetch(u);check(r.ok,'missing '+name);return r.arrayBuffer()};
 const [jm,jp,ji]=await Promise.all([get('night-sky-cube.json?v=r50physical'),get('lighting-profile.json'),get('imports/irradiance.json?v=r50physical')]);check(await sha(jm)===metaSHA,'metadata content mismatch');const td=new TextDecoder(),m=JSON.parse(td.decode(jm)),irr=JSON.parse(td.decode(ji));
 check(m.version===1&&m.kind==='night'&&m.encoding==='rgba16f-linear-cube-level-major'&&m.displayOnly&&m.nativeTransportUnchanged&&m.bin==='night-sky-cube.bin.gz','invalid ABI');
 check(await sha(jp)===m.profileSHA256&&m.sourceNativeSkyAngularSHA256===profile.skyAngularSHA256&&m.sourceOriginalDisplaySHA256===profile.skyDisplaySHA256&&m.catalogueSHA256===profile.starInfo?.catalogueSHA256&&m.inputDigest===irr.inputDigest&&m.localTime===profile.localTime&&m.radianceScale===profile.radianceScale&&m.visibleStars===profile.starInfo?.visibleStars,'stale physical profile or native field');
 check(JSON.stringify(m.faceOrder)===JSON.stringify(['+X','-X','+Y','-Y','+Z','-Z'])&&[512,768,1024].includes(m.size)&&m.size<=g.getParameter(g.MAX_CUBE_MAP_TEXTURE_SIZE),'invalid face sizes/orientation');
 let sizes=[];for(let i=m.size;;i=Math.max(1,Math.floor(i/2))){sizes.push(i);if(i===1)break;}check(JSON.stringify(sizes)===JSON.stringify(m.levels),'invalid mip geometry');
 let raw=await get(m.bin);if(new Uint8Array(raw)[0]===31){check(await sha(raw)===m.sha256,'packed data checksum');raw=await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
 check(raw.byteLength===m.rawBytes&&m.rawBytes===sizes.reduce((a,s)=>a+6*s*s*8,0)&&await sha(raw)===m.rawSHA256,'decoded data mismatch');
 const cube=g.createTexture();g.bindTexture(g.TEXTURE_CUBE_MAP,cube);g.texStorage2D(g.TEXTURE_CUBE_MAP,sizes.length,g.RGBA16F,m.size,m.size);let off=0;
 for(let l=0;l<sizes.length;l++){const s=sizes[l],n=s*s*4;for(let f=0;f<6;f++){g.texSubImage2D(g.TEXTURE_CUBE_MAP_POSITIVE_X+f,l,0,0,s,s,g.RGBA,g.HALF_FLOAT,new Uint16Array(raw,off,n));off+=n*2;}}
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_R,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_CUBE_MAP,k,v);
 check(off===raw.byteLength&&g.getError()===g.NO_ERROR,'cube GPU upload failed');
 return {bind(p){g.activeTexture(g.TEXTURE7);g.bindTexture(g.TEXTURE_CUBE_MAP,cube);g.uniform1i(g.getUniformLocation(p,'yNightSkyCube'),7);},stats:()=>({size:m.size,levels:sizes.length,bytes:m.rawBytes,catalogueSHA256:m.catalogueSHA256,metadataSHA256:metaSHA,visibleStars:m.visibleStars})};
}
