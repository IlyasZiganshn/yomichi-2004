// Ground-truth planar surface irradiance. RGB is premultiplied-by-validity E/pi;
// alpha is physical validity/coverage. No mip bleeding through chart boundaries.
const SLOT=16,check=(v,m)=>{if(!v)throw Error('Contact atlas: '+m);};
const sha=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
const key=(i,m,n,p,q)=>[i,m,n,p,q].join('|');
export async function loadContactAtlas(g,doc,irr,base){
 const active=!!doc.contactAtlas,entries=new Map(),used=new Set(),t=g.createTexture();let W=1,H=1,raw=new ArrayBuffer(16),chartReceiptSHA256=null,legacyScale=[1,1],legacyClamp=[.5,.5];
 check(g.getParameter(g.MAX_VERTEX_ATTRIBS)>=16&&g.getParameter(g.MAX_COMBINED_TEXTURE_IMAGE_UNITS)>SLOT,'WebGL2 atlas capability');
 if(doc.surfaceGI)throw Error('Obsolete vertex irradiance cannot coexist with contact atlas');
 if(active){
  check(globalThis.crypto?.subtle,'secure context required');const ref=doc.contactAtlas;
  check(ref.url==='contact-atlas.json'&&typeof ref.sha256==='string','unexpected metadata reference');
  const r=await fetch(new URL(ref.url+'?v=r29production',base));check(r.ok,'metadata unavailable');const jraw=await r.arrayBuffer();check(await sha(jraw)===ref.sha256,'metadata hash mismatch');
  const j=JSON.parse(new TextDecoder().decode(jraw));
  check(j.version===1&&j.encoding==='rgba16f-linear-irradiance-valid'&&j.layers===2,'unsupported atlas format');
  check(j.inputDigest===irr.inputDigest&&typeof j.canonicalGeometry==='string'&&/^[0-9a-f]{64}$/.test(j.chartReceiptSHA256),'stale geometry or physical chart receipt');chartReceiptSHA256=j.chartReceiptSHA256;
  W=j.width;H=j.height;const max=g.getParameter(g.MAX_TEXTURE_SIZE);const old=j.legacyAtlasSize||[W,H];check(Array.isArray(old)&&old.length===2&&old.every(Number.isSafeInteger)&&old[0]>0&&old[1]>0&&old[0]<=W&&old[1]<=H,'invalid legacy atlas bounds');legacyScale=[old[0]/W,old[1]/H];legacyClamp=[.5/old[0],.5/old[1]];
  check(Number.isInteger(W)&&Number.isInteger(H)&&W>0&&H>0&&W<=max&&H<=max&&W*H*16<=32*1024*1024&&j.bin==='contact-atlas.bin.gz','invalid atlas dimensions/path');
  const br=await fetch(new URL(j.bin+'?v=r29production',base));check(br.ok,'missing atlas');raw=await br.arrayBuffer();if(new Uint8Array(raw)[0]===31){check(await sha(raw)===j.sha256,'compressed hash mismatch');raw=await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
  check(raw.byteLength===W*H*16&&await sha(raw)===j.rawHash,'decoded atlas mismatch');
  let v=new Uint16Array(raw);for(let i=0;i<v.length;i+=4){check(v[i+3]===0||v[i+3]===0x3c00,'nonphysical validity');for(let c=0;c<3;c++)check((v[i+c]&0xfc00)!==0x7c00&&(!(v[i+c]&0x8000)||v[i+c]===0x8000)&&(v[i+3]!==0||v[i+c]===0||v[i+c]===0x8000),'invalid or nonpremultiplied irradiance');}
  check(Array.isArray(j.entries)&&j.entries.length>0,'no measured rows');const models=new Map(doc.models.map(m=>[m.id,m]));
  for(let e of j.entries){let row=doc.instances[e.instanceIndex],m=models.get(e.modelId);
   check(row&&m&&row.model===e.modelId&&(m.adaptedSourceSha256||m.sourceSha256)===e.adaptedSourceSha256,'mismatched placed model');
   check([e.instanceIndex,e.nodeIndex,e.meshIndex,e.primitiveIndex,e.vertexCount,e.uvAccessor].every(Number.isSafeInteger)&&e.instanceIndex>=0&&e.nodeIndex>=0&&e.meshIndex>=0&&e.primitiveIndex>=0&&e.vertexCount>0&&e.uvAccessor>=0,'invalid chart entry');
   check(e.atlasSpace===undefined||e.atlasSpace==='full','unknown chart coordinate space');let k=key(e.instanceIndex,e.modelId,e.nodeIndex,e.meshIndex,e.primitiveIndex);check(!entries.has(k),'duplicate chart entry');entries.set(k,e);
  }
 }
 g.activeTexture(g.TEXTURE0+SLOT);g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texImage3D(g.TEXTURE_2D_ARRAY,0,g.RGBA16F,W,H,2,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(raw));
 for(let [k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,v);
 return {offset(i,model,node){let k=key(i,model,node.nodeIndex,node.meshIndex,node.primitiveIndex),e=entries.get(k);if(!e)return 0;
  check(node.geom.contactUV?.accessor===e.uvAccessor&&node.geom.contactUV.count===e.vertexCount&&node.geom.attrs[0].count===e.vertexCount&&node.geom.mode===4&&node.geom.mat.mode==='OPAQUE'&&node.geom.mat.label!=='Kitahashi | physical rotary grip','field applied to wrong/dynamic primitive');used.add(k);return e.atlasSpace==='full'?2:1;},
 assertUsed(){check(used.size===entries.size,'unresolved authored chart entries');},bind(U){g.activeTexture(g.TEXTURE0+SLOT);g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.uniform1i(U('iContactAtlas'),SLOT);g.uniform2fv(U('iChartLegacyScale'),legacyScale);g.uniform2fv(U('iChartLegacyClamp'),legacyClamp);},stats:()=>({active,rows:entries.size,matchedRows:used.size,width:W,height:H,bytes:raw.byteLength,chartReceiptSHA256,slot:SLOT})};
}
