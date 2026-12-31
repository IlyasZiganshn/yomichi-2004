// Verify entire group once, then every requested exact cooked image independently.
// Rejected jobs are evicted so genuine transient fetch failures can be retried.
const groups=new Map();
const hex=b=>Array.from(new Uint8Array(b)).map(x=>x.toString(16).padStart(2,'0')).join('');
const hash=async b=>hex(await crypto.subtle.digest('SHA-256',b));
const sha=s=>/^[0-9a-f]{64}$/.test(s);
export async function verifiedFallbackImage(url,m){
 const u=new URL(url,location.href),name=u.pathname.split('/').pop();
 if(u.origin!==location.origin||!globalThis.crypto?.subtle||!sha(m.sha256)||!sha(m.groupSha256)||name!==m.groupSha256+'.bin'||m.groupURL!==name||
 !['image/jpeg','image/png','image/webp'].includes(m.mimeType)||!Number.isSafeInteger(m.bytes)||m.bytes<=0||m.packedBytes!==m.bytes||
 !Number.isSafeInteger(m.groupBytes)||m.groupBytes<=0||!Number.isSafeInteger(m.offset)||m.offset<0||m.offset+m.bytes>m.groupBytes)throw Error('Invalid verified packed fallback metadata');
 const key=u.href+'#'+m.groupBytes; if(!groups.has(key)){const p=(async()=>{const r=await fetch(u.href);if(!r.ok)throw Error('Fallback texture group unavailable');const b=await r.arrayBuffer();if(b.byteLength!==m.groupBytes||await hash(b)!==m.groupSha256)throw Error('Fallback texture group hash/length mismatch');return b;})();groups.set(key,p);p.catch(()=>{if(groups.get(key)===p)groups.delete(key);});}
 const b=(await groups.get(key)).slice(m.offset,m.offset+m.bytes);if(await hash(b)!==m.sha256)throw Error('Fallback texture image hash mismatch');return new Blob([b],{type:m.mimeType});
}
