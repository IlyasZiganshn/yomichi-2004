// Lazily fetched only when no ETC2/EAC block is available. The GLTF image URI
// points to a local content-addressed copy of the prior cooked image.
export async function verifiedFallbackImage(url,meta){
 const u=new URL(url,location.href);
 if(u.origin!==location.origin||!/^([a-f0-9]{64})\.(jpg|png|webp)$/.test(u.pathname.split('/').pop())||
    !['image/jpeg','image/png','image/webp'].includes(meta.mimeType)||!Number.isInteger(meta.bytes)||meta.bytes<=0||
    !/^[a-f0-9]{64}$/.test(meta.sha256)||!u.pathname.split('/').pop().startsWith(meta.sha256+'.'))throw Error('Invalid local fallback image metadata');
 if(!globalThis.crypto?.subtle)throw Error('Local fallback image requires secure context');
 const r=await fetch(u.href);if(!r.ok)throw Error('Fallback texture unavailable');
 const bytes=await r.arrayBuffer();if(bytes.byteLength!==meta.bytes)throw Error('Wrong fallback texture length');
 const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(x=>x.toString(16).padStart(2,'0')).join('');
 if(h!==meta.sha256)throw Error('Fallback texture hash mismatch');
 return new Blob([bytes],{type:meta.mimeType});
}
