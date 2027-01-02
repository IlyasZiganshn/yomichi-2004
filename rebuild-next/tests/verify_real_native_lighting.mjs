import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {assertNotHistorical,readHistoricalLightCell} from '../native-light-audit.mjs';
const root=process.argv[2],sourceManifest=process.argv[3];
assert(/^[a-f0-9]{64}$/.test(sourceManifest));
const J=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const geo=J(path.join(root,'geometry/native-catalog.json'));
const reports={};
for(const mode of ['day','evening','night']){
 const cat=J(path.join(root,mode,'light-catalog.json'));
 assert.throws(()=>assertNotHistorical(cat),/Historical light data/);
 const ids=new Set();let charts=0;
 for(const [key,r] of Object.entries(cat.cells)){
  const geometryBytes=fs.readFileSync(path.join(root,'geometry',geo.cells[key].path)),lightingBytes=fs.readFileSync(path.join(root,mode,r.path));
  const args={catalog:cat,geometryCatalog:geo,cell:key,geometryBytes,lightingBytes,expectedNativeGeometrySHA256:geo.sourceGeometrySHA256,expectedSourceManifestSHA256:sourceManifest};
  const packet=await readHistoricalLightCell(args);
  if(!ids.size){
    // Untrusted/corrupt packet and source mismatch must fail closed.
    const wrong=Uint8Array.from(lightingBytes);wrong[wrong.length-1]^=1;
    await assert.rejects(readHistoricalLightCell({...args,lightingBytes:wrong}),/identity mismatch/);
    await assert.rejects(readHistoricalLightCell({...args,expectedSourceManifestSHA256:'0'.repeat(64)}),/Stale source/);
  }
  for(const id of packet.canonicalTriangleIDs){assert(!ids.has(id));ids.add(id)}
  charts+=packet.charts.size;
 }
 assert.equal(ids.size,geo.triangleCount);assert.equal(charts,cat.atlasAudit.charts);
 reports[mode]={packets:Object.keys(cat.cells).length,ids:ids.size,charts,verifiedBinaryAndSourceIdentity:true,historicalRuntimeRejected:true};
}
console.log(JSON.stringify(reports,null,2));
