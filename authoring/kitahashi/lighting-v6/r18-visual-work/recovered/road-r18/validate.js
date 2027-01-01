const fs=require('fs'),path=require('path'),crypto=require('crypto');const v=require('../aki-r16/node_modules/gltf-validator');
const base=path.resolve('../r17-light/imports/infra');
function SHA(buf){return crypto.createHash('sha256').update(buf).digest('hex')}
function resolve(b) {
 let n=b.readUInt32LE(12),j=JSON.parse(b.subarray(20,20+n).toString()),raw=b.subarray(28+n),map={};
 (j.images||[]).forEach((im,i)=>{
  if(!im.uri)return;
  let p=path.resolve(base,im.uri),q=path.resolve('out/maps',path.basename(p)),bytes=fs.readFileSync(fs.existsSync(q)?q:p);let f=im.extras?.yomichiFallback;
  if(f){if(SHA(bytes)!==f.groupSha256)throw Error('group hash mismatch '+p);bytes=bytes.subarray(f.offset,f.offset+f.bytes);if(SHA(bytes)!==f.sha256)throw Error('image hash mismatch '+p);im.mimeType=f.mimeType}
  else if(im.extras?.yomichiRaster?.id&&p.includes('/facade-model-maps/')){if(SHA(bytes)!==im.extras.yomichiRaster.id)throw Error('map hash mismatch '+p);}
  const ext=im.mimeType==='image/png'?'png':im.mimeType==='image/webp'?'webp':'jpg';
  const name='qa-image-'+i+'.'+ext;map[name]=new Uint8Array(bytes);im.uri=name;
 });
 let J=Buffer.from(JSON.stringify(j));if(J.length%4)J=Buffer.concat([J,Buffer.alloc(4-J.length%4,32)]);
 let H=Buffer.alloc(20);H.write('glTF');H.writeUInt32LE(2,4);H.writeUInt32LE(28+J.length+raw.length,8);H.writeUInt32LE(J.length,12);H.write('JSON',16);let B=Buffer.alloc(8);B.writeUInt32LE(raw.length);B.write('BIN\0',4);
 return [new Uint8Array(Buffer.concat([H,J,B,raw])),map];
}
(async()=>{let out={};for (const f of fs.readdirSync('out').filter(x=>x.endsWith('.glb'))){
 let b=fs.readFileSync('out/'+f),[model,maps]=resolve(b),r=await v.validateBytes(model,{uri:f,maxIssues:10000,externalResourceFunction:uri=>Promise.resolve(maps[uri])});
 out[f]={numErrors:r.issues.numErrors,numWarnings:r.issues.numWarnings,numInfos:r.issues.numInfos,codes:r.issues.messages.reduce((a,x)=>(a[x.code]=(a[x.code]||0)+1,a),{}),errors:r.issues.messages.filter(x=>x.severity===0).slice(0,20),warnings:r.issues.messages.filter(x=>x.severity===1).slice(0,10)};
 console.log(f,out[f].numErrors,out[f].numWarnings,JSON.stringify(out[f].codes));
 }
 fs.writeFileSync('out/gltf-validation.json',JSON.stringify(out,null,2));
})();
