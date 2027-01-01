const fs=require('fs'),path=require('path'),v=require('../aki-r16/node_modules/gltf-validator');
(async()=>{const out={};for(const f of fs.readdirSync('out/architecture').filter(f=>f.endsWith('.glb'))){
const r=await v.validateBytes(fs.readFileSync('out/architecture/'+f),{uri:f,externalResourceFunction:uri=>Promise.resolve(fs.readFileSync(path.resolve('../r16-base/imports/architecture',uri))),maxIssues:0});
out[f]=r.issues;console.log(f, r.issues.numErrors,r.issues.numWarnings,JSON.stringify(r.issues.messages.slice(0,8)));}
fs.writeFileSync('out/validator.json',JSON.stringify(out,null,2));})();
