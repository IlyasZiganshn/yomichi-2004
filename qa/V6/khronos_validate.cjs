/** Validate the exact shipped geometry/material JSON using Khronos official validator.
 * Project fallback transport slices are re-embedded *only* in a temporary in-memory
 * ordinary GLB for the validator; verify actual group and slice SHA first. Never modify input.
 */
const fs=require('fs'),path=require('path'),z=require('zlib'),crypto=require('crypto'),v=require('gltf-validator');
const base=path.resolve(process.argv[2]),out=process.argv[3],dir=path.join(base,'imports'),sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const doc=JSON.parse(fs.readFileSync(path.join(dir,'placements.json'))),groups=new Map; 
function reembed(p){
 let compressed=fs.readFileSync(p),raw=compressed.readUInt16LE(0)===0x8b1f?z.gunzipSync(compressed):compressed;
 if(raw.toString('ascii',0,4)!=='glTF'||raw.readUInt32LE(4)!==2||raw.readUInt32LE(8)!==raw.length)throw Error('invalid GLB '+p);
 let n=raw.readUInt32LE(12),j=JSON.parse(raw.subarray(20,20+n)),orig=raw.subarray(28+n,28+n+raw.readUInt32LE(20+n));
 let pieces=[orig],length=orig.length,restored=0;
 for(let im of j.images||[]){
  if(!im.extras?.yomichiFallback)continue;
  let m=im.extras.yomichiFallback,abs=path.resolve(path.dirname(p),im.uri);
  if(!abs.startsWith(dir+path.sep))throw Error('nonlocal fallback '+im.uri);
  if(!groups.has(abs)){
   let b=fs.readFileSync(abs);if(b.length!==m.groupBytes||sha(b)!==m.groupSha256)throw Error('fallback group mismatch '+abs);groups.set(abs,b);
  }
  let group=groups.get(abs),data=group.subarray(m.offset,m.offset+m.packedBytes);
  if(data.length!==m.bytes||sha(data)!==m.sha256)throw Error('fallback slice mismatch '+im.uri);
  let pad=(-length)&3;if(pad){pieces.push(Buffer.alloc(pad));length+=pad;}
  im.bufferView=j.bufferViews.length;j.bufferViews.push({buffer:0,byteOffset:length,byteLength:data.length});im.mimeType=m.mimeType;delete im.uri;
  pieces.push(data);length+=data.length;restored++;
 }
 if(!restored)return{raw,restored,sha:sha(raw)};
 let pad=(-length)&3;if(pad){pieces.push(Buffer.alloc(pad));length+=pad;}
 j.buffers[0].byteLength=length;
 let text=Buffer.from(JSON.stringify(j),'utf8');pad=(-text.length)&3;if(pad)text=Buffer.concat([text,Buffer.alloc(pad,32)]);
 let head=Buffer.alloc(20),tail=Buffer.alloc(8);head.write('glTF');head.writeUInt32LE(2,4);head.writeUInt32LE(28+text.length+length,8);head.writeUInt32LE(text.length,12);head.writeUInt32LE(0x4e4f534a,16);tail.writeUInt32LE(length,0);tail.writeUInt32LE(0x004e4942,4);
 return{raw:Buffer.concat([head,text,tail,...pieces]),restored,sha:sha(raw)};
}
async function main(){
 const res={validatorVersion:v.version(),scope:'Exact static shipped geometry and material JSON, source fallback image bytes independently hashed and re-embedded in memory so ordinary glTF validator can parse; custom runtime fallback grouping separately audited, no input edits.',models:[],errorModels:0,warningModels:0,issuesByCode:{},started:new Date().toISOString()};
 for(const row of doc.models){
  try {
   const p=path.join(dir,row.url);const t=reembed(p);if(row.sourceSha256&&t.sha!==row.sourceSha256)throw Error('source hash mismatch');
   const a=await v.validateBytes(new Uint8Array(t.raw),{uri:row.url,maxIssues:0,externalResourceFunction:async u=>{const q=path.resolve(path.dirname(p),u);if(!q.startsWith(dir+path.sep))throw Error('nonlocal resource');return new Uint8Array(fs.readFileSync(q))}});
   const i=a.issues;const r={id:row.id,url:row.url,sha256:t.sha,restored:t.restored,errors:i.numErrors,warnings:i.numWarnings,infos:i.numInfos,hints:i.numHints,issues:i.messages,truncated:i.truncated||false};res.models.push(r);if(r.errors)res.errorModels++;if(r.warnings)res.warningModels++;
   for(let j of r.issues)res.issuesByCode[j.code]=(res.issuesByCode[j.code]||0)+1;
   if(r.errors||r.warnings)console.log(row.id,r.errors,r.warnings,r.issues.slice(0,3).map(a=>a.code));
  } catch(e){res.models.push({id:row.id,exception:String(e)});res.errorModels++;console.error(row.id,e.message)}
  fs.writeFileSync(out,JSON.stringify(res,null,2));
 }
 res.finished=new Date().toISOString();res.passed=!res.errorModels;fs.writeFileSync(out,JSON.stringify(res,null,2));console.log({validatorVersion:res.validatorVersion,models:res.models.length,errorModels:res.errorModels,warningModels:res.warningModels}); process.exitCode=res.passed?0:1;
}main();
