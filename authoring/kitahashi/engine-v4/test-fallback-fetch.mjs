import assert from'node:assert/strict';import cryptoNode from'crypto';import{verifiedFallbackImage}from'./verified-fallback.mjs';
globalThis.location={href:'https://local.invalid/game/',origin:'https://local.invalid'};
const b=new Uint8Array([1,2,3,4]),h=cryptoNode.createHash('sha256').update(b).digest('hex'),url='https://local.invalid/game/imports/texture-fallback/'+h+'.png',meta={sha256:h,bytes:4,mimeType:'image/png'};
let n=0;globalThis.fetch=async x=>{n++;assert.equal(x,url);return new Response(b);};
let f=await verifiedFallbackImage(url,meta);assert.equal(f.type,'image/png');assert.deepEqual(new Uint8Array(await f.arrayBuffer()),b);
await assert.rejects(verifiedFallbackImage('https://other.invalid/'+h+'.png',meta),/Invalid local/);assert.equal(n,1);
globalThis.fetch=async()=>new Response(new Uint8Array([1,2,3,5]));await assert.rejects(verifiedFallbackImage(url,meta),/hash mismatch/);
console.log('PASS lazy local fallback integrity and wrong-origin/hash rejection; no browser');
