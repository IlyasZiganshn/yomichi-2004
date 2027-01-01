// Build-time metadata only: exact original geometry spans / opaque polygons.
// Optional cache removes several million JS triangle visits on every Start.
// Runtime verifies both metadata and decoded GLB hashes or recomputes locally.
import fs from'fs';import path from'path';import zlib from'zlib';import crypto from'crypto';import{pathToFileURL}from'url';
import{prepareRigidGeometry,worldPolygons}from'./visibility.mjs';
const root=path.resolve(process.argv[2]);if(['candidate-v2-play','v2stage','fixture'].includes(path.basename(root)))throw Error('Do not mutate a frozen or matched fixture');
const dir=path.join(root,'imports'),pf=path.join(dir,'placements.json'),doc=JSON.parse(fs.readFileSync(pf,'utf8'));
const {mul}=await import(pathToFileURL(root+'/math.js')),{trs,nmatrix,I}=await import(pathToFileURL(root+'/imports-gltf.mjs'));
const size={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4},reader={5120:'getInt8',5121:'getUint8',5122:'getInt16',5123:'getUint16',5125:'getUint32',5126:'getFloat32'},dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4},div={5120:127,5121:255,5122:32767,5123:65535,5125:4294967295};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const placed=new Map();for(const o of doc.instances){if(!placed.has(o.model))placed.set(o.model,[]);let y=o.yaw||0,s=o.scale??1;placed.get(o.model).push(o.matrix||trs(o.position||[0,0,0],o.quaternion||[0,Math.sin(y/2),0,Math.cos(y/2)],Array.isArray(s)?s:[s,s,s]));}
const meta={version:1,models:{}};let models=0,primitives=0,packets=0,polygons=0;
for(const model of doc.models){
 const file=path.resolve(dir,model.url);if(!file.startsWith(dir+'/'))throw Error('non-local model');
 let raw=fs.readFileSync(file);if(raw[0]===31&&raw[1]===139)raw=zlib.gunzipSync(raw);let hash=sha(raw);if(hash!==model.sourceSha256)throw Error('model source mismatch '+model.id);
 if(raw.readUInt32LE(0)!==0x46546c67)continue;
 const jsonSize=raw.readUInt32LE(12);let j=JSON.parse(raw.subarray(20,20+jsonSize));let dataOffset=20+jsonSize+8,b=new DataView(raw.buffer,raw.byteOffset+dataOffset,raw.length-dataOffset);
 if(j.buffers?.length!==1||j.buffers[0].uri)continue;
 function get(i,asFloat){let a=j.accessors[i],d=dims[a.type],s=size[a.componentType],out=asFloat?new Float32Array(a.count*d):a.componentType===5125?new Uint32Array(a.count*d):a.componentType===5123?new Uint16Array(a.count*d):new Uint8Array(a.count*d);
  function read(row,target,bs,from){if(bs.buffer!==0)throw Error('external buffer');for(let k=0;k<d;k++){let v=b[reader[a.componentType]]((bs.byteOffset||0)+from+k*s,true);if(asFloat&&a.normalized)v=Math.max(a.componentType===5120||a.componentType===5122?-1:0,v/div[a.componentType]);out[target*d+k]=v;}}
  if(a.bufferView!==undefined){let bs=j.bufferViews[a.bufferView];for(let k=0;k<a.count;k++)read(k,k,bs,(a.byteOffset||0)+k*(bs.byteStride||d*s));}
  if(a.sparse){let z=a.sparse,iv=j.bufferViews[z.indices.bufferView],vs=j.bufferViews[z.values.bufferView],it=z.indices.componentType;
   for(let k=0;k<z.count;k++){let q=b[reader[it]]((iv.byteOffset||0)+(z.indices.byteOffset||0)+k*size[it],true);if(q>=a.count)throw Error('sparse index out of bounds');read(k,q,vs,(z.values.byteOffset||0)+k*d*s);}}
  return out;
 }
 let transforms=new Map(),instances=placed.get(model.id)||[];
 function walk(i,parent){let n=j.nodes[i],m=mul(parent,n.matrix||trs(n.translation,n.rotation,n.scale));if(n.mesh!==undefined)for(let pi=0;pi<j.meshes[n.mesh].primitives.length;pi++){let key=n.mesh+':'+pi;if(!transforms.has(key))transforms.set(key,[]);for(const p of instances)transforms.get(key).push(mul(p,m));}for(const c of n.children||[])walk(c,m);}
 for(const i of j.scenes[j.scene||0].nodes)walk(i,I());
 let compiled={};
 for(const [key,spaces] of transforms){let [mi,pi]=key.split(':').map(Number),v=j.meshes[mi].primitives[pi],m=j.materials?.[v.material]||{},mode=m.alphaMode||'OPAQUE';
  if((v.mode??4)!==4||m.name==='Kitahashi | physical rotary grip'||mode==='BLEND'||!spaces.length)continue;
  let tri=(v.indices===undefined?j.accessors[v.attributes.POSITION].count:j.accessors[v.indices].count)/3;if(!Number.isInteger(tri))throw Error('invalid primitive');
  let opaque=mode==='OPAQUE',partition=tri>=3000;if(!opaque&&!partition)continue;
  let p=prepareRigidGeometry(get(v.attributes.POSITION,true),v.indices===undefined?null:get(v.indices,false),tri,opaque,partition);
  // If a local face is too small in *every* actual placement, runtime world
  // culling cannot ever use it. Remove only these no-op cache rows.
  p.polygons=p.polygons.filter(poly=>spaces.some(mtx=>worldPolygons([poly],mtx,!!m.doubleSided,nmatrix(mtx).sign).length));
  compiled[key]={tri,...p};primitives++;packets+=p.packets.length;polygons+=p.polygons.length;
 }
 meta.models[model.id]={sha256:hash,primitives:compiled};models++;
}
let bytes=zlib.gzipSync(JSON.stringify(meta),{level:6}),name='visibility-index.json.gz';fs.writeFileSync(path.join(dir,name),bytes);doc.visibilityIndex={url:name,sha256:sha(bytes),decodedVersion:1};
fs.writeFileSync(pf,JSON.stringify(doc)+'\n');console.log(JSON.stringify({models,primitives,packets,polygons,compressedBytes:bytes.length,sha:doc.visibilityIndex.sha256}));
