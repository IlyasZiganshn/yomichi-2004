import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash,webcrypto} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {ResourcePool} from '../resource-pool.mjs';
import {planCells} from '../cell-planner.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const model=(path,body)=>{const raw=Buffer.from(body),packed=gzipSync(raw);return{raw,packed,meta:{path,sourceSha256:sha(raw),transportSha256:sha(packed),decodedBytes:raw.length,transferBytes:packed.length}}};
const a=model('a.glb.gz','1234567890'),b=model('b.glb.gz','abcdefghij'),c=model('c.glb.gz','ABCDEFGHIJ');
function pool(items,budget=20,concurrent=1){
 let calls=0,active=0,peak=0;
 const p=new ResourcePool({baseURL:'https://example.test/game/',budgetBytes:budget,maxConcurrent:concurrent,cryptoImpl:webcrypto,fetchImpl:async url=>{calls++;active++;peak=Math.max(peak,active);await new Promise(r=>setTimeout(r,5));active--;let body=items.get(new URL(url).pathname.split('/').at(-1));return new Response(body??'missing',{status:body?200:404})}});
 return{p,calls:()=>calls,peak:()=>peak};
}
test('concurrent aliases share decoded immutable lease, gzip and transparent decoded accepted',async()=>{
 const {p,calls}=pool(new Map([[a.meta.path,a.packed],[b.meta.path,b.raw]]));
 const [x,y]=await Promise.all([p.acquire(a.meta),p.acquire({...a.meta,path:'alias.glb.gz'})]);
 assert.equal(x.bytes,y.bytes);assert.equal(calls(),1);assert.equal(p.stats().residentBytes,10);x.release();y.release();
 const z=await p.acquire(b.meta);assert.equal(Buffer.from(z.bytes).toString(),'abcdefghij');z.release();
 p.clearIdle();assert.equal(p.stats().residentBytes,0);
});
test('strict pinning and LRU eviction',async()=>{
 const {p}=pool(new Map([[a.meta.path,a.packed],[b.meta.path,b.packed],[c.meta.path,c.packed]]));
 const x=await p.acquire(a.meta),y=await p.acquire(b.meta);
 await assert.rejects(p.acquire(c.meta),/budget exhausted/);
 x.release();x.release();let z=await p.acquire(c.meta);assert.equal(p.stats().residentBytes,20);
 assert.equal(p.stats().pinned,2);z.release();y.release();p.clearIdle();
});
test('failed verification frees reservation, retry and path checks',async()=>{
 const items=new Map([[a.meta.path,b.packed]]);const {p}=pool(items,10);
 await assert.rejects(p.acquire(a.meta),/digest mismatch/);assert.equal(p.stats().reservedBytes,0);assert.equal(p.stats().entries,0);
 items.set(a.meta.path,a.packed);const lease=await p.acquire(a.meta);lease.release();
 await assert.rejects(p.acquire({...a.meta,path:'../a.glb.gz'}),/Invalid packaged/);
});
test('coalesced loads respect concurrency and budget',async()=>{
 const {p,peak}=pool(new Map([[a.meta.path,a.packed],[b.meta.path,b.packed],[c.meta.path,c.packed]]),30,1);
 const leases=await Promise.all([a,b,c].map(x=>p.acquire(x.meta)));assert.equal(peak(),1);
 assert.equal(p.stats().reservedBytes,0);assert.equal(p.stats().residentBytes,30);leases.forEach(x=>x.release());
});
test('planner keeps far required cells, deduplicates, preserves global models',()=>{
 const catalog={scope:'verified-static-imported-models-only',cellSizeM:24,globalModels:['g'],cells:{'0:0':{models:['a','g']},'2:0':{models:['a','b']},'9:9':{models:['c']}},models:{a:a.meta,b:b.meta,c:c.meta,g:{...a.meta,sourceSha256:'f'.repeat(64)}}};
 const q=planCells(catalog,{requiredCells:['9:9'],position:[0,0,0],velocity:[12,0,0],prefetchRadius:24,predictSeconds:2});
 assert.deepEqual(q.requiredModels,['c','g']);assert.deepEqual(q.prefetchModels,['a','b']);assert.equal(q.requiredDecodedBytes,20);assert.equal(q.plannedDecodedBytes,40);
});
test('reject metadata-only catalog',()=>assert.throws(()=>planCells({scope:'metadata-audit-only'},{position:[0,0,0]}),/Verified/));
