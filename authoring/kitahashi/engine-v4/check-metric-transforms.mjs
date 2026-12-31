#!/usr/bin/env node
// Read-only proof using actual runtime nmatrix/metric transforms on every
// placed model node. No source alteration and no arbitrary rescaling of GLBs.
import fs from'fs';import path from'path';import zlib from'zlib';import{pathToFileURL}from'url';import crypto from'crypto';
const root=path.resolve(process.argv[2]),{mul}=await import(pathToFileURL(root+'/math.js')),{trs,nmatrix,I}=await import(pathToFileURL(root+'/imports-gltf.mjs'));
const doc=JSON.parse(fs.readFileSync(root+'/imports/placements.json'));const table=new Map();let checked=0,maxError=0,minNormalizedDet=1,tiny=[],rail=[];
for(const row of doc.models){let b=fs.readFileSync(root+'/imports/'+row.url);if(b[0]===31)b=zlib.gunzipSync(b);table.set(row.id,JSON.parse(b.subarray(20,20+b.readUInt32LE(12))));}
for(let ii=0;ii<doc.instances.length;ii++){let o=doc.instances[ii],j=table.get(o.model),y=o.yaw||0,s=o.scale??1,w=o.matrix||trs(o.position||[0,0,0],o.quaternion||[0,Math.sin(y/2),0,Math.cos(y/2)],Array.isArray(s)?s:[s,s,s]);
 function go(i,p){let q=j.nodes[i],m=mul(p,q.matrix||trs(q.translation,q.rotation,q.scale));if(q.mesh!==undefined){
  const n=nmatrix(m),scale=[Math.hypot(m[0],m[1],m[2]),Math.hypot(m[4],m[5],m[6]),Math.hypot(m[8],m[9],m[10])],v=scale[0]*scale[1]*scale[2];
  let det=m[0]*(m[5]*m[10]-m[6]*m[9])-m[4]*(m[1]*m[10]-m[2]*m[9])+m[8]*(m[1]*m[6]-m[2]*m[5]),rel=Math.abs(det)/v;
  if(!n.n.every(Number.isFinite)||n.sign!==Math.sign(det)||!Number.isFinite(rel)||rel<1e-10)throw Error('invalid normal transform '+o.model+'/'+i);
  // Correct inverse transpose: A^T*N=I, even for extremely tiny metric scales
  // or negative determinant. This is stronger than only checking finiteness.
  let err=0;for(let a=0;a<3;a++)for(let b=0;b<3;b++){let k=0;for(let c=0;c<3;c++)k+=m[a*4+c]*n.n[b*3+c];err=Math.max(err,Math.abs(k-(a===b?1:0)));}
  if(err>1e-5)throw Error('inverse transpose identity failed '+o.model+'/'+i+':'+err);
  checked++;maxError=Math.max(maxError,err);minNormalizedDet=Math.min(minNormalizedDet,rel);
  let rec={model:o.model,instance:ii,node:i,scale,determinant:det,normalizedDeterminant:rel,identityError:err};
  if(Math.abs(det)<1e-12)tiny.push(rec);if(o.model.startsWith('rail-'))rail.push(rec);
 }for(const c of q.children||[])go(c,m);}
 for(const i of j.scenes[j.scene||0].nodes)go(i,w);
}
const source=fs.readFileSync(root+'/imports-gltf.mjs');console.log(JSON.stringify({passed:true,models:doc.models.length,instances:doc.instances.length,checkedNodeInstances:checked,maxInverseTransposeError:maxError,minNormalizedDet,tinyMetricNodes:tiny,railMetricNodes:rail,runtimeLoaderSha256:crypto.createHash('sha256').update(source).digest('hex')},null,2));
