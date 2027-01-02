// Local integration test against the exact compiled catalog and checked-out package.
// No browser, no graphics adapter: verifies the CPU asset pipeline only.
import {readFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {webcrypto} from 'node:crypto';
import assert from 'node:assert/strict';
import {ResourcePool} from '../resource-pool.mjs';
import {planCells} from '../cell-planner.mjs';
const [catalogPath,rootPath]=process.argv.slice(2);
if(!rootPath)throw Error('Usage: node verify_real_scene.mjs catalog.json source-root');
const catalog=JSON.parse(await readFile(catalogPath));const root=resolve(rootPath);
assert.equal(catalog.scope,'verified-static-imported-models-only');
const budget=96*1024*1024, rootURL='https://local.invalid/';
let reads=0,peak=0;
const pool=new ResourcePool({baseURL:rootURL,budgetBytes:budget,maxConcurrent:2,cryptoImpl:webcrypto,fetchImpl:async url=>{
  reads++;return new Response(await readFile(join(root,new URL(url).pathname.slice(1))));
}});
let checked=0;
for(const meta of Object.values(catalog.models)){
  const lease=await pool.acquire(meta);
  assert.equal(lease.bytes.byteLength,meta.decodedBytes);
  assert.equal(lease.sha256,meta.sourceSha256);lease.release();
  peak=Math.max(peak,pool.stats().residentBytes);checked++;
}
pool.clearIdle();
assert.equal(pool.stats().residentBytes,0);
assert.equal(pool.stats().reservedBytes,0);
for(const i of catalog.instances){
  if(i.cells===null){assert(catalog.globalInstances.includes(i.id));continue}
  for(const k of i.cells){assert(catalog.cells[k].instances.includes(i.id));assert(catalog.cells[k].models.includes(i.model));}
}
const market=planCells(catalog,{position:[10.6,1.605,23.95],velocity:[0,0,-1.4]});
console.log(JSON.stringify({checked,reads,peakDecodedResidentBytes:peak,budget,marketPrefetchModels:market.prefetchModels.length,marketGlobalModels:market.requiredModels.length,marketPlannedDecodedBytes:market.plannedDecodedBytes,scope:'CPU data only; no render or visibility approval'},null,2));
