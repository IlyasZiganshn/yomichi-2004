import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {readTerrainCell} from '../terrain-cell.mjs';
const [root,expectedSourceManifestSHA256]=process.argv.slice(2),report={};
for(const model of ['r23-dem-transport-near','r24-native-soil-replacement']){
 const dir=path.join(root,model),catalog=JSON.parse(fs.readFileSync(path.join(dir,'terrain-catalog.json'),'utf8')),expectedModelSHA256=catalog.sourceModel.sourceSHA256;
 const seen=new Set();let total=0;
 for(const [cell,r]of Object.entries(catalog.cells)){
  const packedBytes=fs.readFileSync(path.join(dir,r.path));
  const args={catalog,cell,packedBytes,expectedSourceManifestSHA256,expectedModelSHA256};
  const decoded=await readTerrainCell(args);
  if(!seen.size){
   const bad=Uint8Array.from(packedBytes);bad[bad.length-1]^=1;
   await assert.rejects(readTerrainCell({...args,packedBytes:bad}),/transfer identity/);
   await assert.rejects(readTerrainCell({...args,expectedModelSHA256:'0'.repeat(64)}),/Stale terrain source/);
  }
  for(const group of decoded.groups)for(const t of group.faceIds){const id=group.primitive+':'+t;assert(!seen.has(id));seen.add(id);}
  total+=decoded.triangleCount;
 }
 assert.equal(total,catalog.triangleCount);assert.equal(seen.size,total);
 report[model]={packets:Object.keys(catalog.cells).length,triangles:total,verifiedClientABI:true,rendered:false};
}
console.log(JSON.stringify(report,null,2));
