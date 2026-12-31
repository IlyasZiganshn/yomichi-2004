import fs from 'node:fs';import path from 'node:path';import {pathToFileURL} from 'node:url';
const [stage,out]=process.argv.slice(2);
const op=await import(pathToFileURL(path.resolve(stage,'optical-module.js')));
const rough=await import(pathToFileURL(path.resolve(stage,'rough-ibl.mjs')));
const p=path.resolve(stage,'.check-aerial-crossing.mjs');
fs.writeFileSync(p,fs.readFileSync(path.resolve(stage,'crossing-render.js'),'utf8')+'\nexport {VS,fragment};');
try{const m=await import(pathToFileURL(p));fs.writeFileSync(path.join(out,'moving.vert'),m.VS);fs.writeFileSync(path.join(out,'moving.frag'),m.fragment(op.probeGLSL,op.skyGLSL,rough.roughGLSL));}finally{fs.unlinkSync(p);}
