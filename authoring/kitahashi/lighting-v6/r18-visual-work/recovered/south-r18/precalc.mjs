import fs from 'node:fs';import path from 'node:path';import zlib from 'node:zlib';import crypto from 'node:crypto';
import {prepareRigidGeometry} from '../r19-visual/visibility.mjs';
const root=process.argv[2]||'r16-final';const d=JSON.parse(fs.readFileSync(root+'/imports/placements.json','utf8'));
const old=JSON.parse(zlib.gunzipSync(fs.readFileSync('r18-edge-candidate/imports/visibility-index-r16.json.gz')));
const ct={5120:[1,'getInt8'],5121:[1,'getUint8'],5122:[2,'getInt16'],5123:[2,'getUint16'],5125:[4,'getUint32'],5126:[4,'getFloat32']},dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
const norm=(v,t)=>t===5120?Math.max(v/127,-1):t===5121?v/255:t===5122?Math.max(v/32767,-1):t===5123?v/65535:t===5125?v/4294967295:v;
const sha=a=>crypto.createHash('sha256').update(a).digest('hex');
let done=[];
for(const row of d.models){
 if(old.models[row.id]?.sha256===row.sourceSha256)continue;
 const raw=zlib.gunzipSync(fs.readFileSync(path.join(root,'imports',row.url.split('?')[0])));if(sha(raw)!==row.sourceSha256)throw Error('model hash '+row.id);
 const n=raw.readUInt32LE(12),j=JSON.parse(raw.subarray(20,20+n)),b=raw.subarray(28+n),dv=new DataView(b.buffer,b.byteOffset,b.byteLength);
 let cache=new Map();
 function acc(i){if(cache.has(i))return cache.get(i);const a=j.accessors[i],v=j.bufferViews[a.bufferView],k=ct[a.componentType],dim=dims[a.type];if(a.sparse||!k||!v||v.buffer!==0)throw Error('Unsupported precalc '+row.id+' accessor '+i);
  const stride=v.byteStride||k[0]*dim,start=(v.byteOffset||0)+(a.byteOffset||0),p=(a.type==='SCALAR'&&a.componentType!==5126)?new Uint32Array(a.count*dim):new Float32Array(a.count*dim);
  for(let z=0;z<a.count;z++)for(let q=0;q<dim;q++){let val=dv[k[1]](start+z*stride+q*k[0],true);p[z*dim+q]=a.normalized?norm(val,a.componentType):val;}cache.set(i,p);return p;}
 let primitives={};let count=0;
 for(let mi=0;mi<j.meshes.length;mi++)for(let pi=0;pi<j.meshes[mi].primitives.length;pi++){
  const v=j.meshes[mi].primitives[pi],m=j.materials?.[v.material]||{},frozen=m.name!=='Kitahashi | physical rotary grip';if((v.mode??4)!==4)continue;
  const pos=acc(v.attributes.POSITION),ids=v.indices===undefined?null:acc(v.indices),tri=(ids?.length||pos.length/3)/3,opaque=frozen&&(m.alphaMode||'OPAQUE')==='OPAQUE',part=frozen&&(m.alphaMode||'OPAQUE')!=='BLEND'&&tri>=3000;
  if(opaque||part){primitives[mi+':'+pi]={tri,...prepareRigidGeometry(pos,ids,tri,opaque,part)};count++;}
 }
 old.models[row.id]={sha256:row.sourceSha256,primitives};done.push({model:row.id,primitives:count});console.log(row.id,count)
}
const bytes=zlib.gzipSync(Buffer.from(JSON.stringify(old)),{level:6,mtime:0});fs.writeFileSync(root+'/imports/visibility-index-r16.json.gz',bytes);const hash=sha(bytes);
for(const mode of ['','evening','night']){
 const p=path.join(root,mode,'imports/placements.json'),x=JSON.parse(fs.readFileSync(p,'utf8'));x.visibilityIndex={url:(mode?'../../imports/':'')+'visibility-index-r16.json.gz',sha256:hash,decodedVersion:1};fs.writeFileSync(p,JSON.stringify(x)+'\n')
}
fs.writeFileSync('south-r18/visibility-r19-receipt.json',JSON.stringify({models:done,bytes:bytes.length,sha256:hash},null,2)+'\n');console.log('exact visibility',done.length,bytes.length,hash)
