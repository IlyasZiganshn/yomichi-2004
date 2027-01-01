import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import {pathToFileURL}from'url';
import{prepareRigidGeometry,worldPolygons,preparedBounds,clipPlanes,intersects,createVisibility,spans}from'./visibility.mjs';
const root=path.resolve(process.argv[2]);
const {mul,look,persp}=await import(pathToFileURL(root+'/math.js'));
const {trs,nmatrix,I,corners}=await import(pathToFileURL(root+'/imports-gltf.mjs'));
const doc=JSON.parse(fs.readFileSync(root+'/imports/placements.json')),blocks=JSON.parse(fs.readFileSync(root+'/opaque-rects.json'));
const assets=new Map();let polygons=[],all=[],batches=new Map(),packetCount=0,geometryCount=0,time=performance.now();
const div={5120:127,5121:255,5122:32767,5123:65535,5125:4294967295};
const size={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4},reader={5120:'getInt8',5121:'getUint8',5122:'getInt16',5123:'getUint16',5125:'getUint32',5126:'getFloat32'},dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
for(const model of doc.models){let bytes=fs.readFileSync(root+'/imports/'+model.url);if(bytes[0]===31)bytes=zlib.gunzipSync(bytes);let j=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)));let p=20+bytes.readUInt32LE(12)+8,b=new DataView(bytes.buffer,bytes.byteOffset+p,bytes.byteLength-p);
 function read(id){let a=j.accessors[id],d=dims[a.type],s=size[a.componentType],buf=j.bufferViews[a.bufferView];if(a.sparse)throw Error('Audit sparse needs runtime parser');let out=new Float64Array(a.count*d);
 for(let i=0;i<a.count;i++)for(let k=0;k<d;k++){let v=b[reader[a.componentType]]((buf.byteOffset||0)+(a.byteOffset||0)+i*(buf.byteStride||s*d)+k*s,true);if(a.normalized)v=Math.max(a.componentType===5120||a.componentType===5122?-1:0,v/div[a.componentType]);out[i*d+k]=v;}return out;}
 const geomCache=new Map(),instances=[];
 function primitive(mi,pi){let key=model.id+'/'+mi+'/'+pi;if(geomCache.has(key))return geomCache.get(key);let g=j.meshes[mi].primitives[pi],a=j.accessors[g.attributes.POSITION],mat=j.materials?.[g.material]||{},mode=mat.alphaMode||'OPAQUE',idx=g.indices===undefined?null:read(g.indices),pos=read(g.attributes.POSITION),tri=(idx?idx.length:pos.length/3)/3,opaque=mode==='OPAQUE'&&!mat.name?.includes('physical rotary grip'),part=tri>=3000&&mode!=='BLEND'&&!mat.name?.includes('physical rotary grip');
  let prep=(g.mode??4)===4&&(opaque||part)?prepareRigidGeometry(pos,idx,tri,opaque,part):{packets:[],polygons:[]};
  let box=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];for(let k=0;k<pos.length;k++){box[0][k%3]=Math.min(box[0][k%3],pos[k]);box[1][k%3]=Math.max(box[1][k%3],pos[k]);}
  const sum=prep.packets.reduce((s,p)=>s+p.count,0);if(prep.packets.length&&sum!==tri*3)throw Error('missing triangle spans '+key);for(let i=1;i<prep.packets.length;i++)if(prep.packets[i].first!==prep.packets[i-1].first+prep.packets[i-1].count)throw Error('span order');
  let out={tri,key,mode,double:!!mat.doubleSided,box,prep};geomCache.set(key,out);geometryCount++;packetCount+=prep.packets.length;return out;}
 function walk(i,p){let nd=j.nodes[i],m=mul(p,nd.matrix||trs(nd.translation,nd.rotation,nd.scale));if(nd.mesh!==undefined)for(let z=0;z<j.meshes[nd.mesh].primitives.length;z++)instances.push([primitive(nd.mesh,z),m]);for(let c of nd.children||[])walk(c,m);}
 for(let i of j.scenes[j.scene||0].nodes)walk(i,I());assets.set(model.id,instances);
}
for(const ob of doc.instances){let y=ob.yaw||0,sc=ob.scale??1,world=ob.matrix||trs(ob.position||[0,0,0],ob.quaternion||[0,Math.sin(y/2),0,Math.cos(y/2)],Array.isArray(sc)?sc:[sc,sc,sc]);
 for(const [geom,local]of assets.get(ob.model)){let m=mul(world,local),sign=nmatrix(m).sign;
  let packet=geom.prep.packets.map(p=>({...p,box:preparedBounds(p.box,m)}));let row={geom,box:preparedBounds(geom.box,m),packet};
  const key=geom.key+'/'+sign;if(!batches.has(key))batches.set(key,[]);batches.get(key).push(row);all.push(row);polygons.push(...worldPolygons(geom.prep.polygons,m,geom.double,sign));}
}
const visibility=createVisibility(polygons,blocks.rectangles);
console.log(JSON.stringify({prepMs:Math.round(performance.now()-time),geometryCount,packetCount,worldPrimitives:all.length,batches:batches.size,polygons:polygons.length,triangles:all.reduce((s,o)=>s+o.geom.tri,0)}));
let rows=[];
function view(label,P,yaw,pitch,aspect=1.78){let cp=Math.cos(pitch),f=[Math.sin(yaw)*cp,Math.sin(pitch),-Math.cos(yaw)*cp],mvp=mul(persp(70*Math.PI/180,aspect),look(P,f)),planes=clipPlanes(mvp);let s0=performance.now();
 visibility.prepare(mvp,P,null,false);let c={label,P,yaw,pitch,frustum:0,occlusion:0,packing:0,frustumDraws:0,optimizedDraws:0,spans:0,maxGroup:0};
 for(const b of batches.values()){if(b[0].geom.mode==='BLEND')continue;
  let base=b.filter(r=>intersects(r.box,planes,null));if(!base.length)continue;
  c.frustum+=base.reduce((s,p)=>s+p.geom.tri,0);c.frustumDraws++;
  let pass=base.filter(r=>!visibility.hidden(r.box));c.occlusion+=pass.reduce((s,p)=>s+p.geom.tri,0);
  if(!pass.length)continue;
  if(b.length===1&&pass[0].packet.length){let sel=spans(pass[0].packet,planes,null,visibility);
   c.packing+=sel.count/3;if(sel.count){c.optimizedDraws++;c.spans+=sel.ranges.length;c.maxGroup=Math.max(c.maxGroup,sel.ranges.length);}}
  else{c.packing+=pass.reduce((s,p)=>s+p.geom.tri,0);c.optimizedDraws++;c.spans++;}
 }
 c.ms=Math.round((performance.now()-s0)*100)/100;Object.assign(c,visibility.stats());rows.push(c);
}
for(const [l,P,y,p]of [['gate',[12.25,1.64,24],1.6,-.07],['market',[20,1.64,27.5],1.57,-.03],['alley',[22,1.65,19],.4,-.05],['near',[15.65,1.65,27.37],.14,-.27],['aki',[0,1.65,-12],0,-.07],['crossing',[0,1.65,-24],0,-.05],['district far',[57.16,1.65,23.5],-1.57,-.04],['residential',[-4,1.65,-43],.8,-.05]])view(l,P,y,p);
for(const y of [-20,0,20])for(const p of [-.05,.3])for(let yaw=0;yaw<2*Math.PI;yaw+=Math.PI/4)view('sweep',[12.25,1.65,y+3],yaw,p);
console.log(JSON.stringify(rows.slice(0,8),null,1));let sums=Object.fromEntries(['frustum','occlusion','packing','frustumDraws','optimizedDraws','spans'].map(k=>[k,rows.reduce((s,r)=>s+r[k],0)]));console.log(JSON.stringify({views:rows.length,meanTriangles:Math.round(sums.frustum/rows.length),rowCull:1-sums.occlusion/sums.frustum,totalCull:1-sums.packing/sums.frustum,drawReduction:1-sums.optimizedDraws/sums.frustumDraws,spanRatio:sums.spans/sums.optimizedDraws,averageMs:rows.reduce((s,r)=>s+r.ms,0)/rows.length}));
