// Offline, deterministic meshoptimizer selection only of decorative, small, source-backed indoor hardware.
// Building envelopes/windows/doors/roofs/workshop are never simplified. All N/UV/P values remain exact donor vertices.
import fs from 'node:fs';import path from 'node:path';import {MeshoptSimplifier as opt} from './vendor/meshopt_simplifier.mjs';await opt.ready;
const [raw,out]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});let report={};
for(const file of fs.readdirSync(raw).filter(n=>n.startsWith('room-')&&n.endsWith('.glb')).sort()){
 const name=file.slice(0,-4),b=fs.readFileSync(path.join(raw,file)),l=b.readUInt32LE(12),g=JSON.parse(b.subarray(20,20+l)),off=28+l;let ixdata=[],rows={},p0=0;
 function attr(id){const a=g.accessors[id],v=g.bufferViews[a.bufferView],offs=b.byteOffset+off+(v.byteOffset||0)+(a.byteOffset||0),dim=({SCALAR:1,VEC2:2,VEC3:3})[a.type],C=({5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array})[a.componentType],stride=v.byteStride||dim*C.BYTES_PER_ELEMENT;if(stride===dim*C.BYTES_PER_ELEMENT)return new C(b.buffer,offs,a.count*dim);const d=new C(a.count*dim);for(let i=0;i<a.count;i++)d.set(new C(b.buffer,offs+i*stride,dim),i*dim);return d}
 for(const n of g.nodes){
  if(n.mesh==null||!(/^(TNS_|CBT_|D[A-Z0-9]{1,2}_|PY_|FF_)/.test(n.name)))continue;
  if(n.matrix||n.scale)throw Error('Require meter-space decorated donor');
  let prim=g.meshes[n.mesh].primitives;if(prim.length!==1)throw Error('Require distinct source primitive per named cosmetic node');const p=prim[0],P=attr(p.attributes.POSITION),N=attr(p.attributes.NORMAL),U=attr(p.attributes.TEXCOORD_0),J=attr(p.indices),cnt=J.length/3,tar=Math.max(54,Math.ceil(cnt*.26)),A=new Float32Array(5*P.length/3);let K=J,err=0;
  for(let i=0;i<P.length/3;i++){A.set(N.subarray(3*i,3*i+3),5*i);A.set(U.subarray(2*i,2*i+2),5*i+3)}
  if(cnt>=160)[K,err]=opt.simplifyWithAttributes(J,P,3,A,5,[.012,.012,.012,.006,.006],null,tar*3,.00115,['ErrorAbsolute']);
  const kop=new Uint32Array(K);ixdata.push(Buffer.from(kop.buffer));rows[n.name]={off:p0,count:K.length,before:cnt,after:K.length/3,error:err};p0+=K.length*4;
 }
 fs.writeFileSync(path.join(out,name+'.u32'),Buffer.concat(ixdata));fs.writeFileSync(path.join(out,name+'.json'),JSON.stringify(rows));let v=Object.values(rows);report[name]={input:v.reduce((c,r)=>c+r.before,0),output:v.reduce((c,r)=>c+r.after,0),maxReportedError:Math.max(0,...v.map(r=>r.error)),keptExactUVPositionsNormals:true};
}
fs.writeFileSync(path.join(out,'summary.json'),JSON.stringify(report,null,2));console.log(report);
