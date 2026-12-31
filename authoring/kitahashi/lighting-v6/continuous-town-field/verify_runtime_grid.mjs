import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {pathToFileURL} from 'node:url';
const [stage,overlay,out]=process.argv.slice(2),data=JSON.parse(fs.readFileSync(path.join(stage,'imports/irradiance.json'),'utf8'));
const {createTownField}=await import(pathToFileURL(path.resolve(overlay,'town-field.mjs')));
globalThis.location={origin:'http://local-grid.test'};globalThis.fetch=async u=>new Response(fs.readFileSync(path.join(stage,'imports',path.basename(new URL(u).pathname))));
let raw=null,dimensions=null,next=0;const uniforms={};
const gl={TEXTURE_2D_ARRAY:1,TEXTURE_3D:2,RGBA16F:3,RGBA8UI:4,RGBA_INTEGER:5,UNSIGNED_BYTE:6,RGBA:7,HALF_FLOAT:8,TEXTURE_2D:9,RGBA32F:10,FLOAT:11,MAX_ARRAY_TEXTURE_LAYERS:12,LINEAR_MIPMAP_LINEAR:13,LINEAR:14,REPEAT:15,CLAMP_TO_EDGE:16,NEAREST:17,
createTexture(){return ++next},bindTexture(){},texStorage3D(target,levels,format,w,h,d){if(format===4)dimensions=[w,h,d]},texSubImage3D(target,l,x,y,z,w,h,d,format,type,buf){if(format===5)raw=new Uint8Array(buf)},texParameteri(){},texImage2D(){},getParameter(){return 256},activeTexture(){},uniform1i(k,v){uniforms[k]=v},uniform1f(k,v){uniforms[k]=v},uniform3fv(k,v){uniforms[k]=v}};
const runtime=await createTownField(gl,new URL('http://local-grid.test/imports/'),data);runtime.bind(x=>x);
if(!raw||!dimensions||runtime.continuousCandidateMax!==16||runtime.continuousGridBlocks!==4||uniforms.iGridBlocks!==4||raw.length!==53*4*10*66*4)throw Error('source runtime candidate layout failed');
fs.writeFileSync(path.join(out,'runtime-grid.raw'),raw);
const rec={status:'PASS',actualRuntimeSource:true,sourceInputDigest:data.inputDigest,dimensions,rawBytes:raw.byteLength,rawSHA256:crypto.createHash('sha256').update(raw).digest('hex'),uniformGridBlocks:uniforms.iGridBlocks,candidateMax:runtime.continuousCandidateMax,sites:runtime.sites,scope:'Execute actual overlay JS createTownField with exact source captured radiance; record uploaded integer texture and uniforms via fake GL, independent actual GLES compile in separate receipt.'};fs.writeFileSync(path.join(out,'runtime-grid-proof.json'),JSON.stringify(rec,null,2));console.log(rec);
