// Independent direct/sky WebGL2 renderer for a source-bound Aki corridor.
// No legacy baked illumination, probes, contact charts or old render.js.
import {loadGLTF as legacyGLTF,trs,nmatrix,corners,I,transform} from '../../imports-gltf.mjs';
import {loadGLTF as detailGLTF} from './source-gltf.mjs';
import {look,mul,ortho,persp,normalize,cross} from '../../math.js';
import {packets} from '../../chunks.js';
import {createFacadeSurfaces} from '../../facade-surfaces.mjs';
import {readTerrainCell} from '../terrain-cell.mjs';
import {uploadTerrainCell} from '../terrain-gl.mjs';
import {meshVertex,terrainVertex,meshFragment,nativeVertex,nativeFragment,skyVertex,skyFragment,toneFragment} from './shaders.mjs';
import {loadCandidateLightfield} from './candidate-lightfield.mjs';
import {createCameraMeter,meterFragment} from './camera-meter.mjs';
import {createWestPath} from './west-path.mjs';
import {loadNeighborhoodLightfield} from './neighborhood-lightfield.mjs';
import {neighborhoodBinding} from './neighborhood-binding.mjs';
import {westExpandedBinding} from './west-expanded-binding.mjs';
import {readWestMeta,loadWestField,expandedShader} from './west-expanded-lightfield.mjs';
const root=new URL('../../',import.meta.url),gen=new URL('generated/aki-slice/',root),sourceIdentity='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266';
const req=(v,m='Invariant failure')=>{if(!v)throw Error(m)},sum=x=>x.reduce((a,b)=>a+b,0);
const sha=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
const json=b=>JSON.parse(new TextDecoder().decode(b)),mat3=[1,0,0,0,1,0,0,0,1];
async function wire(url){const r=await fetch(url);if(!r.ok)throw Error(r.status+' '+url);return new Uint8Array(await r.arrayBuffer());}
async function unzip(b){return b[0]===31&&b[1]===139?new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()):b}
function boxVisible(b,m){for(let a=0;a<3;a++)for(const s of [-1,1]){let q=m[15]+s*m[12+a];for(let k=0;k<3;k++){const f=m[k*4+3]+s*m[k*4+a];q+=f*(f<0?b[0][k]:b[1][k]);}if(q<0)return false;}return true;}
function overlaps(b,r){return b[1][0]>=r[0]&&b[0][0]<=r[2]&&b[1][2]>=r[1]&&b[0][2]<=r[3];}
export async function openSlice(canvas,notify){
 const visualQuery=new URLSearchParams(location.search),quality=visualQuery.get('qa')==='1'&&visualQuery.get('quality')==='1',leafOptics=visualQuery.get('qa')==='1'&&visualQuery.get('leaves')==='1'?1:0,detail=visualQuery.get('qa')==='1'&&visualQuery.get('detail')==='1';
 const loadGLTF=detail?detailGLTF:legacyGLTF;
 const gl=canvas.getContext('webgl2',{alpha:false,antialias:quality,preserveDrawingBuffer:true});req(gl,'WebGL2 unavailable');const samples=gl.getParameter(gl.SAMPLES),coverageAA=quality&&samples>1?1:0;
 const sourceBytes=await wire(new URL('manifest.sha256.json',root));req(await sha(sourceBytes)===sourceIdentity,'Source manifest mismatch');const manifest=json(sourceBytes);
 async function exact(path){const b=await wire(new URL(path,root)),r=manifest.files[path];req(r&&b.byteLength===r.bytes&&await sha(b)===r.sha256,'Source payload mismatch: '+path);return b}
 const catalogRaw=await wire(new URL('slice.json',gen)),cat=json(catalogRaw);req(cat.schema==='yomichi/aki-slice-direct/1'&&cat.sourceManifestSHA256===sourceIdentity,'Wrong slice source');
 const contextMode=visualQuery.get('qa')==='1'?Number(visualQuery.get('context')||0):0;
 req([0,1,2].includes(contextMode),'Invalid source context mode');
 const baseInstanceCount=cat.instances.length,baseModelCount=Object.keys(cat.models).length,farIDs=new Set();
 if(contextMode){
  const c=cat.context;req(c.schema==='yomichi/aki-source-context/1'&&c.reusedInstances.length===557&&c.freshInstances.length===236&&Object.keys(c.freshModels).length===44,'Exact source context catalog mismatch');
  req(c.reusedInstances.every(q=>cat.models[q.model])&&c.freshInstances.every(q=>c.freshModels[q.model]&&!cat.models[q.model]),'Context source dependencies');
  cat.instances.push(...c.reusedInstances);
  if(contextMode===2){cat.instances.push(...c.freshInstances);Object.assign(cat.models,c.freshModels);for(const id of Object.keys(c.freshModels))farIDs.add(id);}
  req(new Set(cat.instances.map(q=>q.ordinal)).size===cat.instances.length,'Duplicate source context placement');
 }
 const world=json(await exact('world.json')),placements=json(await exact('imports/placements.json')),profileRaw=await exact('lighting-profile.json'),profile=json(profileRaw);req(await sha(profileRaw)===cat.profileSHA256&&profile.kind==='day','Wrong day profile');const sun=profile.solarDirection,sunE=profile.solarEoverPi.map(x=>x*Math.PI);
 const sh=cat.skyIrradianceSH.flat();req(sh.length===27&&sh.every(Number.isFinite),'Invalid source sky coefficients');
 const geo=await unzip(await exact('scene.bin.gz'));req(geo.byteLength===world.tris*84,'Native source ABI mismatch');
 const maskRaw=await exact('kosen-static-mask.json'),mask=json(maskRaw),opaqueRaw=await exact('opaque-rects.json'),field=json(opaqueRaw);req(mask.sceneUncompressedSHA256===await sha(geo)&&mask.occluderFieldSHA256===await sha(opaqueRaw)&&mask.sourceSha===world.sourceSha,'Native replacement mask stale');const exclude=new Set(mask.ids);req(exclude.size===5013,'Native exclusions mismatch');
 const query=new URLSearchParams(location.search),expectArt=query.get('art')==='1',expectRoom=query.get('room')==='1',expectCandidate=query.get('candidateLight')==='1',expectHDR=query.get('hdr')==='1',expectRoof=query.get('roof')==='1',expectLived=query.get('lived')==='1',expectNeighborhood=query.get('neighborhoodLight')==='1',expectExpanded=query.get('expandedLight')==='1',physicalNeighborhood=expectNeighborhood||expectExpanded,expectWest=query.get('west')==='1';let art=null,room=null,roof=null,lived=[],west=null,westPath=null,yards=null,yardPlantTriangles=0,loop=null,garden=null,gardenPlantTriangles=0,expandedMeta=null,westGlassProof=null;
 req(!expectExpanded||(westExpandedBinding&&query.get('qa')==='1'&&expectArt&&expectRoom&&expectRoof&&expectLived&&expectWest&&expectHDR&&contextMode===2&&query.get('loop')==='1'&&query.get('yards')==='1'&&query.get('garden')!=='1'&&!expectNeighborhood&&!expectCandidate&&query.get('pilot')!=='1'),'Exact fresh expanded physical field not bound or incompatible geometry');
 if(expectExpanded){
  expandedMeta=await readWestMeta(new URL('west-neighborhood-lightfield/',gen),westExpandedBinding);
  const raw=await wire(new URL('../proofs/west-open-window-optics.json',import.meta.url));req(await sha(raw)==='38299633e81fa96149d7e6934369786c1a78690ed8b394bfdafda11ae211ffc1','West optical proof changed');westGlassProof=json(raw);req(westGlassProof.singleSheets===44&&westGlassProof.triangles===88&&westGlassProof.centers.length===44&&westGlassProof.sourceGLBSHA256==='4cb5f4751f746230a79376eeab75b27d7c8cebc7275f5ad6f2212d71ffaea038','West glass exact topology mismatch');
 }
 req(!expectNeighborhood||(neighborhoodBinding&&query.get('qa')==='1'&&expectArt&&expectRoom&&expectRoof&&expectLived&&!expectCandidate&&query.get('pilot')!=='1'),'Fresh neighborhood physical receipt not bound or exact geometry flags missing');
 if(expectArt){
  req(query.get('qa')==='1'&&query.get('pilot')!=='1','Art candidate is diagnostic direct-only; stale GI forbidden');
  art=json(await wire(new URL('art/hinata-replacement.json',gen)));
  req(art.schema==='yomichi/hinata-art-candidate/1'&&art.authoringSourceSHA256==='ee645dba5891f301edf5784333a710a27c46da75970ce8b68b36881441294277'&&art.nativeRawSHA256===mask.sceneUncompressedSHA256&&art.sourceCollisionSHA256===manifest.files['world.json'].sha256&&art.sourceFaces===3780&&art.sourceFaceIDs.length===3780&&art.units===9,'Invalid source art proof');
  req(art.sourceFaceIDs.every((id,i)=>id===29496+i&&!exclude.has(id)),'Replacement IDs drift');
  const artWire=await wire(new URL('art/hinata-machines.glb.gz',gen));req(artWire.length===art.packedBytes&&await sha(artWire)===art.packedSHA256,'Art transfer mismatch');
  art.sourceFaceIDs.forEach(id=>exclude.add(id));
 }
 if(expectRoom){
  req(expectArt&&query.get('qa')==='1'&&query.get('pilot')!=='1','Room is isolated exact-art diagnostic; old GI forbidden');
  const roomMetaPath=expectExpanded?'art/hinata-room-nominal.json':'art/hinata-room.json';
  const roomMetaRaw=await wire(new URL(roomMetaPath,gen));if(expectExpanded)req(await sha(roomMetaRaw)===westExpandedBinding.roomMetadataSHA256,'Nominal fixture metadata SHA mismatch');room=json(roomMetaRaw);
  const expected=[27940,27941,27956,27957,27972,27973,27978,27979,27986,27987,...Array.from({length:24},(_,i)=>33312+i)];
  req(room.schema==='yomichi/hinata-room-candidate/1'&&room.authoringSourceSHA256===art.authoringSourceSHA256&&room.nativeRawSHA256===mask.sceneUncompressedSHA256&&room.sourceCollisionSHA256===manifest.files['world.json'].sha256&&room.sourceFaceIDs.length===34&&room.sourceFaces===34&&room.sourceFaceIDs.every((id,i)=>id===expected[i]&&!exclude.has(id)),'Exact room source identities changed');
  const roomWire=await wire(new URL(expectExpanded?'art/hinata-room-nominal.glb.gz':'art/hinata-room.glb.gz',gen));req(roomWire.length===room.packedBytes&&await sha(roomWire)===room.packedSHA256,'Room transfer mismatch');room.sourceFaceIDs.forEach(id=>exclude.add(id));
 }
 if(expectRoof){
  req(query.get('qa')==='1'&&!expectCandidate&&query.get('pilot')!=='1'&&(physicalNeighborhood||(!expectArt&&!expectRoom)),'Roof geometry must not reuse old physical light');
  roof=json(await wire(new URL('art/house2-kawara.json',gen)));
  req(roof.schema==='yomichi/arch-house2-kawara/1'&&roof.sourceGLBSHA256==='58ce7deef947d3323ba664fdcdc60b2fcb4e0267bad6d0893bbaf72f60b180f4'&&roof.originalRoofTriangles===214&&roof.realTilePatches===796&&roof.newTileTriangles>29000&&Math.abs(roof.coveredAreaM2-roof.expectedAreaM2)<.001,'Roof geometry proof mismatch');
  const z=await wire(new URL('art/house2-kawara.glb.gz',gen));req(z.length===roof.packedBytes&&await sha(z)===roof.packedSHA256,'Roof candidate transfer mismatch');
 }
 if(expectLived){
  req(query.get('qa')==='1'&&!expectCandidate&&query.get('pilot')!=='1'&&(physicalNeighborhood||(!expectArt&&!expectRoom)),'New room furnishings require new physical light; stale GI forbidden');
  for(const [name,ordinal,model,hash,count] of [['w4',522,'arch-house2','58ce7deef947d3323ba664fdcdc60b2fcb4e0267bad6d0893bbaf72f60b180f4',7352],['e5',525,'arch-house3','2f4aa26670b81bf17ef7170dcc1e02777eebd53153e4386652f7d099e9931b7e',10336]]){
   const a=json(await wire(new URL('art/'+name+'-interior.json',gen)));
   req(a.schema==='yomichi/livedin-original-room/1'&&a.ordinal===ordinal&&a.sourceModel===model&&a.sourceGLBSHA256===hash&&a.triangles===count&&a.collisionSHA256===manifest.files['world.json'].sha256&&JSON.stringify(a.placement)===JSON.stringify(placements.instances[ordinal]),'Exact visible room proof mismatch '+name);
   const url=new URL('art/'+name+'-interior.glb.gz',gen),z=await wire(url);
   req(z.length===a.packedBytes&&await sha(z)===a.packedSHA256,'Room furnishings transfer mismatch '+name);
   lived.push({a,url});
  }
 }
 if(expectWest){
  req(query.get('qa')==='1'&&contextMode===2&&!expectCandidate&&!expectNeighborhood&&query.get('pilot')!=='1'&&(expectExpanded||(!expectArt&&!expectRoom&&!expectLived&&!expectRoof)),'New west extension requires its own direct-only full-context diagnostic');
  const westRaw=await wire(new URL('art/west-lane.json',gen));req(await sha(westRaw)==='f5bf3270a2cb87d591ad1d2bb2dd513686a32180f9bbff4bd9130547f4f159e9','Pinned west support JSON mismatch');west=json(westRaw);
  req(west.schema==='yomichi/west-lane-original/1'&&west.sourceManifestSHA256===sourceIdentity&&west.sourceCollisionSHA256===manifest.files['world.json'].sha256&&placements.models.find(m=>m.id==='r24-native-soil-replacement').sourceSha256===west.sourceTerrainSHA256&&west.triangles===32374&&west.glbSHA256==='4cb5f4751f746230a79376eeab75b27d7c8cebc7275f5ad6f2212d71ffaea038','West exact source support identity');
  const z=await wire(new URL('art/west-lane.glb.gz',gen));req(z.length===west.packedBytes&&await sha(z)===west.packedSHA256,'West transfer identity');
  if(query.get('loop')==='1'){
   const r=await wire(new URL('art/west-loop.json',gen));req(await sha(r)==='8bd6a8b5a7accb77befc27b5a51a6141d0a55779cde641760b748a705d477fbb','Exact loop support JSON mismatch');loop=json(r);
   req(loop.sourceManifestSHA256===sourceIdentity&&loop.sourceRoadSHA256===west.glbSHA256&&loop.glbSHA256==='68ebb56ef08f2a9e34a73ce36efb2f9fa5ed3fce29a55eff955db9c6667cf853'&&loop.triangles===1704,'Exact loop identity');
   const b=await wire(new URL('art/west-loop.glb.gz',gen));req(b.length===loop.packedBytes&&await sha(b)==='55a455c037c87b4e35003622ad6b914c59ad40f30d0bb94a467211cd8f5e6416','Exact loop transfer identity');
  }
  if(query.get('garden')==='1'){
   req(loop&&query.get('yards')==='1','Garden requires exact loop and yards');
   const r=await wire(new URL('art/pocket-garden.json',gen));req(await sha(r)==='9e9c1aaedb51d89cb80166ab83e4d913a9be081bf3525a46ca1250ec7b01a0a7','Exact garden support JSON mismatch');garden=json(r);
   req(garden.sourceManifestSHA256===sourceIdentity&&garden.sourceRoadSHA256===west.glbSHA256&&garden.sourceLoopSHA256===loop.glbSHA256&&garden.sourceYardSHA256==='d6c34e73213564f7aa7512f0d0be2974528a8b334ef18dad85ec662538097013'&&garden.glbSHA256==='3b1810c3c80a2f4c5f2b74b24a1fab5e5a5a87c421b4b63c398c7a5eece81843'&&garden.triangles===1716&&garden.plants.length===7,'Exact pocket garden identity');
   const b=await wire(new URL('art/pocket-garden.glb.gz',gen));req(b.length===garden.packedBytes&&await sha(b)==='1e76c26197e5600d541d3beba35c477aae24a69c332b11568dee17458a8121da','Exact pocket garden transfer identity');
  }
  westPath=createWestPath(west,loop,garden);world.solids.push(...westPath.solids);cat.walkBoundsXZ[0]=loop?-81:-77;
  if(query.get('yards')==='1'){
   yards=json(await wire(new URL('art/west-yards.json',gen)));
   req(yards.schema==='yomichi/west-yard-frontage/1'&&yards.sourceManifestSHA256===sourceIdentity&&yards.westRoadSHA256===west.glbSHA256&&yards.glbSHA256==='d6c34e73213564f7aa7512f0d0be2974528a8b334ef18dad85ec662538097013'&&yards.triangles===3400&&yards.yards.length===6&&yards.plants.length===6,'West yard exact identity');
   const z=await wire(new URL('art/west-yards.glb.gz',gen));req(z.length===yards.packedBytes&&await sha(z)===yards.packedSHA256,'Yard transfer identity');
  }
 }
 req(!expectHDR||((expectCandidate||physicalNeighborhood)&&!quality),'HDR candidate requires separate single-sample QA');
 req(!expectCandidate||(expectArt&&expectRoom&&query.get('qa')==='1'&&query.get('pilot')!=='1'),'Candidate light requires exact isolated room and appliances');
 const candidateShader=fs=>expectCandidate||physicalNeighborhood?(expectExpanded?expandedShader(fs,expandedMeta,westExpandedBinding):fs).replace('#version 300 es\n','#version 300 es\n#define CANDIDATE_LIGHT 1\n'+(physicalNeighborhood?'#define NEIGHBORHOOD_LIGHT 1\n':'')):fs;
 const remove=new Set(mask.occluderIds);field.rectangles=field.rectangles.filter((_,i)=>!remove.has(i));field.count=field.rectangles.length;
 const prog=(vs,fs)=>{function compile(t,s){const sh=gl.createShader(t);gl.shaderSource(sh,s);gl.compileShader(sh);req(gl.getShaderParameter(sh,gl.COMPILE_STATUS),gl.getShaderInfoLog(sh));return sh;}const p=gl.createProgram();gl.attachShader(p,compile(gl.VERTEX_SHADER,vs));gl.attachShader(p,compile(gl.FRAGMENT_SHADER,fs));gl.linkProgram(p);req(gl.getProgramParameter(p,gl.LINK_STATUS),gl.getProgramInfoLog(p));return p};
 const meshP=prog(meshVertex,candidateShader(meshFragment)),terrainP=prog(terrainVertex,candidateShader(meshFragment)),nativeP=prog(nativeVertex,candidateShader(nativeFragment)),skyP=prog(skyVertex,skyFragment),toneP=expectHDR?prog(skyVertex,toneFragment):null;
 const loc=new WeakMap(),U=(p,k)=>{let m=loc.get(p);if(!m){m=new Map;loc.set(p,m);}if(!m.has(k))m.set(k,gl.getUniformLocation(p,k));return m.get(k)};
 function tex2(rgba){let t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(rgba));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);return t}
 const fallback=[tex2([255,255,255,255]),tex2([255,255,255,255]),tex2([128,128,255,255]),tex2([255,255,255,255]),tex2([255,255,255,255])];
 const bind=(i,target,t)=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(target,t)};
 // Original maps, verified byte identities. Fixed base mip is a diagnostic setting, not optimized visual acceptance.
 const nativeArrays=[];const edge=384;
 notify('Нативные поверхности: проверка карт…');
 for(const name of ['c','n']){
  const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1+Math.floor(Math.log2(edge)),gl.RGBA8,edge,edge,world.materials.length);
  for(let j=0;j<world.materials.length;j++){
   const im=await createImageBitmap(new Blob([await exact('maps/'+j+'-'+name+'.webp')],{type:'image/webp'}),{colorSpaceConversion:'none',premultiplyAlpha:'none',resizeWidth:edge,resizeHeight:edge,resizeQuality:'high'});gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,j,edge,edge,1,gl.RGBA,gl.UNSIGNED_BYTE,im);im.close();
  }
  gl.generateMipmap(gl.TEXTURE_2D_ARRAY);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.LINEAR);nativeArrays.push(t);
 }
 // Preserve the physical 3m/4m licensed source asphalt, utility-field mask,
 // and photographic Japanese signage at their original metric resolution.
 const roadArrays=[];
 for(const [j,list] of [['surface0-color.webp','surface1-color.webp','sign-originals-r16.webp'],['surface0-nrough.webp','surface1-nrough.webp','civil-field.webp']].entries()){
  const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,11,j===0?gl.SRGB8_ALPHA8:gl.RGBA8,1024,1024,3);
  for(let k=0;k<list.length;k++){const b=await exact('materials/road/'+list[k]);const im=await createImageBitmap(new Blob([b],{type:'image/webp'}),{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none'});req(im.width===1024&&im.height===1024,'Invalid source road map size');gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,k,1024,1024,1,gl.RGBA,gl.UNSIGNED_BYTE,im);im.close();}
  gl.generateMipmap(gl.TEXTURE_2D_ARRAY);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.LINEAR);roadArrays.push(t);
 }
 function roadBind(p){bind(10,gl.TEXTURE_2D_ARRAY,roadArrays[0]);bind(11,gl.TEXTURE_2D_ARRAY,roadArrays[1]);gl.uniform1i(U(p,'dayRoadColor'),10);gl.uniform1i(U(p,'dayRoadSurface'),11);}
 const nativeVA=gl.createVertexArray(),nb=gl.createBuffer();gl.bindVertexArray(nativeVA);gl.bindBuffer(gl.ARRAY_BUFFER,nb);gl.bufferData(gl.ARRAY_BUFFER,geo,gl.STATIC_DRAW);
 for(const [i,n,t,norm,o] of [[0,3,gl.FLOAT,false,0],[1,4,gl.BYTE,true,12],[2,2,gl.FLOAT,false,16],[3,4,gl.UNSIGNED_BYTE,true,24]]){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,t,norm,28,o)}gl.bindVertexArray(null);
 const nativeWire=geo.byteOffset===0&&geo.byteLength===geo.buffer.byteLength?geo.buffer:geo.buffer.slice(geo.byteOffset,geo.byteOffset+geo.byteLength);
 const native=packets(gl,nativeWire,world.tris,nativeVA,field,exclude);
 const skyMeta=json(await exact('sky-display.json')),skyData=await unzip(await exact(skyMeta.bin));req(skyData.byteLength===skyMeta.width*skyMeta.height*8,'Sky display ABI mismatch');const sky=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,sky);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA16F,skyMeta.width,skyMeta.height,0,gl.RGBA,gl.HALF_FLOAT,new Uint16Array(skyData.buffer,skyData.byteOffset,skyData.byteLength/2));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 const registry=json(await exact('imports/glass-registry.json'));req(await sha(await exact('imports/glass-registry.json'))===placements.glassRegistry.sha256,'Glass source mismatch');
 let roofRegistry=null;
 if(roof&&physicalNeighborhood){
  const proof=await wire(new URL('../proofs/roof-optical-rebind.json',import.meta.url));
  req(await sha(proof)==='38170f52564233757b4cea976fef2e135d7b56ca2f55c3a382596d5b287f76ea','Roof optical proof hash mismatch');
  const r=json(proof);req(r.originalGLB===registry.models['arch-house2'].sourceSha256&&r.replacementGLB===roof.glbSHA256&&r.sourceRegistrySHA256===placements.glassRegistry.sha256&&r.reboundSHA256==='b4ea05053d89f3b9bb7643166f135cae0b912749956ee1f4616698465d04014a','Roof optical rebind source changed');
  roofRegistry={...registry.models['arch-house2'],sourceSha256:roof.glbSHA256};
 }
 let paneAudit=null;
 if(expectHDR){
  const raw=await wire(new URL('../proofs/closed-panes.json',import.meta.url));
  req(await sha(raw)==='35752dc089ad3e150b7ec54319bb338f4f471cddce56c8310198d8ca5eddccbc','Closed pane audit identity changed');
  paneAudit=json(raw);req(paneAudit.schema==='yomichi/closed-pane-draw-audit/1'&&paneAudit.inputDigest==='785487d722428663cb60051b2de19ad08fd2421bf003866cec41b01bf7b7bf30','Closed pane optical identity');
 }
 const precalc=json(await unzip(await exact('imports/visibility-index-r16.json.gz'))).models;
 // Reuse audited source loader and metric facade maps, not legacy lighting.
 // The fallback image path avoids eager all-district material page upload.
 // Actual source map residency: in detail QA, highest fidelity models load first
 // and reuse the same source raster across all models. No duplicated low/high textures.
 const allocated=new Map(),cohorts=new Map();let textureBytes=0,farTextureBytes=0,loadingFar=false;
 const capFor=id=>farIDs.has(id)?(id.startsWith('horizon-')?256:192):!detail?384:id==='arch-house2'?640:384;
 const cacheFor=cap=>{const k=detail?0:cap;if(!cohorts.has(k))cohorts.set(k,new Map());return cohorts.get(k)};
 const textureCost=(w,h)=>{let bytes=0;while(true){bytes+=w*h*4;if(w===1&&h===1)return bytes;w=Math.max(1,w>>1);h=Math.max(1,h>>1)}};
 const surface={contentCache:detail?new Map():null,contentHits:0,edgeCap:384,fallback:cacheFor(384),get:()=>null,registerFallback:(tex,blob,sw,sh,srgb,sam,edge)=>{
  if(allocated.has(tex))return;const scale=Math.min(1,edge/Math.max(sw,sh)),w=Math.max(1,Math.round(sw*scale)),h=Math.max(1,Math.round(sh*scale)),bytes=textureCost(w,h);
  allocated.set(tex,{w,h,bytes,sourceW:sw,sourceH:sh,srgb});textureBytes+=bytes;if(loadingFar){farTextureBytes+=bytes;req(farTextureBytes<=96*1024**2,'Far source texture residency exceeded');}
  if(detail)req(textureBytes<=480*1024**2,'Bounded imported texture allocation exceeded: '+textureBytes+' bytes');
 }};

 surface.facade=await createFacadeSurfaces(gl,surface,placements,new URL('imports/placements.json',root));
 const table=new Map(),rows=[],meshes=new Map();
 const models=[...Object.keys(cat.models),...Object.keys(cat.terrain)];if(detail)models.sort((a,b)=>capFor(b)-capFor(a));
 let loaded=0;
 for(const id of models){
  const r=placements.models.find(m=>m.id===id);req(r,'Missing source GLB '+id);
  if(cat.models[id])req(cat.models[id].sourceSha256===r.sourceSha256,'Slice model changed '+id);
  notify('Исходные модели '+(++loaded)+' / '+models.length+' · '+id);
  loadingFar=farIDs.has(id);surface.edgeCap=capFor(id);surface.fallback=cacheFor(surface.edgeCap);const p=precalc?.[id],m=roof&&id==='arch-house2'?await loadGLTF(gl,new URL('art/house2-kawara.glb.gz',gen).href,surface,null,roof.glbSHA256,physicalNeighborhood?'arch-house2':'arch-house2-kawara-candidate',[],roofRegistry):await loadGLTF(gl,new URL(r.url,new URL('imports/placements.json',root)).href,surface,p?.sha256===r.sourceSha256?p:null,r.sourceSha256,id,[],registry.models[id]||null);table.set(id,m);
 }
 loadingFar=false;surface.edgeCap=384;surface.fallback=cacheFor(384);
 function vao(g){if(meshes.has(g))return meshes.get(g);const v=gl.createVertexArray();gl.bindVertexArray(v);for(let i=0;i<6;i++){let a=g.attrs[i];if(a){gl.bindBuffer(gl.ARRAY_BUFFER,a.buf);gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,a.size,a.type,a.norm,a.stride,a.off)}}if(g.ind)gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,g.ind.buf);gl.bindVertexArray(null);meshes.set(g,v);return v}
 let sourceTriangles=0;
 for(const entry of cat.instances){
  const ob=placements.instances[entry.ordinal];req(ob.model===entry.model,'Source placement mismatch');
  const y=ob.yaw||0,sc=ob.scale??1,model=ob.matrix||trs(ob.position||[0,0,0],ob.quaternion||[0,Math.sin(y/2),0,Math.cos(y/2)],Array.isArray(sc)?sc:[sc,sc,sc]);
  for(const node of table.get(ob.model).nodes){const g=node.geom,m=mul(model,node.matrix),box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5),sourceLeaf:ob.model.startsWith('nature-')&&g.mat.mode==='MASK'});sourceTriangles+=g.tri;
   if(paneAudit){
    const r=rows.at(-1),a=paneAudit.models[ob.model],tag=g.mat.thinDielectric;
    if(a&&g.mat.label===a.label){
     req(a.sha256===cat.models[ob.model].sourceSha256&&g.mat.closedClear&&g.mat.mode==='BLEND'&&g.count===a.indexCount&&g.ind&&a.triangleCenters.length*3===g.count,'Closed pane runtime range identity '+ob.model);
     r.exactGlass=[5,a.ior,a.absorption];
     r.glassRanges=a.triangleCenters.map((c,i)=>({first:3*i,count:3,center:transform(m,c)}));
    }else if(tag){
     req(g.thinSheets?.length===tag.sheetCount&&g.thinSheets.every((q,i)=>q.firstIndex===6*i&&q.indexCount===6),'Exact source single-sheet ranges');
     r.exactGlass=[4,tag.ior,tag.opticalDepth[0]];
     r.glassRanges=g.thinSheets.map(q=>({first:q.firstIndex,count:q.indexCount,center:transform(m,q.center)}));
    }
   }
  }
 }
 if(art){
  notify('Оригинальные модели прачечной: точная замена исходных граней…');
  const model=await loadGLTF(gl,new URL('art/hinata-machines.glb.gz',gen).href,surface,null,art.glbSHA256,'hinata-art-candidate',[],null);
  let count=0;for(const node of model.nodes){const g=node.geom,m=node.matrix,box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5)});count+=g.tri;if(g.mat.label==='curved glass'){req(art.glbSHA256==='6fa179b5ae1c9eddd82223603bf45f702a6d8e6cc9d2616543d813a42c2c1ac1'&&g.tri===672&&g.mat.double&&g.mat.mode==='BLEND'&&Math.abs(g.mat.base[3]-.14)<1e-6,'Exact curved sheet identity');rows.at(-1).measuredThin=[1.5,.07056925445795059];rows.at(-1).exactGlass=[4,1.5,.07056925445795059];}}
  req(rows.filter(r=>r.measuredThin).length===9,'Nine measured sheets required');
  req(count===art.triangles,'Art triangle count mismatch');sourceTriangles+=count;
 }
 if(room){
  const model=await loadGLTF(gl,new URL(expectExpanded?'art/hinata-room-nominal.glb.gz':'art/hinata-room.glb.gz',gen).href,surface,null,room.glbSHA256,'hinata-room-candidate',[],null);
  let count=0;for(const node of model.nodes){const g=node.geom,m=node.matrix,box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5)});count+=g.tri}
  req(count===room.triangles,'Room art triangle count mismatch');sourceTriangles+=count;
 }
 for(const {a,url} of lived){
  const ob=placements.instances[a.ordinal];req(cat.instances.some(q=>q.ordinal===a.ordinal),'Room source outside slice');
  const y=ob.yaw||0,sc=ob.scale??1,m0=ob.matrix||trs(ob.position||[0,0,0],ob.quaternion||[0,Math.sin(y/2),0,Math.cos(y/2)],Array.isArray(sc)?sc:[sc,sc,sc]);
  const model=await loadGLTF(gl,url.href,surface,null,a.glbSHA256,'original-lived-room-'+a.name,[],null);
  let count=0;for(const node of model.nodes){const g=node.geom,m=mul(m0,node.matrix),box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5)});count+=g.tri}
  req(count===a.triangles,'Visible room exact triangle count');sourceTriangles+=count;
 }
 if(west){
  const model=await loadGLTF(gl,new URL('art/west-lane.glb.gz',gen).href,surface,null,west.glbSHA256,'original-west-lane',[],null);
  let count=0;for(const node of model.nodes){const g=node.geom,m=node.matrix,box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5)});count+=g.tri;if(expectExpanded&&g.mat.label===westGlassProof.materialName){req(g.tri===88&&g.count===264&&!g.ind&&g.mat.double&&g.mat.mode==='BLEND'&&Math.abs(g.mat.base[3]-.12)<1e-6,'West exact open-sheet runtime mismatch');const r=rows.at(-1);r.exactGlass=[4,westGlassProof.ior,westGlassProof.normalOpticalDepth];r.glassRanges=westGlassProof.centers.map((c,i)=>({first:i*6,count:6,center:transform(m,c)}));}}
  req(count===west.triangles,'West exact rendered face count');sourceTriangles+=count;
 }
 if(loop){
  const model=await loadGLTF(gl,new URL('art/west-loop.glb.gz',gen).href,surface,null,loop.glbSHA256,'original-west-loop',[],null);
  let count=0;for(const node of model.nodes){const g=node.geom,m=node.matrix,box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5)});count+=g.tri}
  req(count===loop.triangles,'Loop exact rendered face count');sourceTriangles+=count;
 }
 if(yards){
  const model=await loadGLTF(gl,new URL('art/west-yards.glb.gz',gen).href,surface,null,yards.glbSHA256,'original-west-yards',[],null);
  let count=0;for(const node of model.nodes){const g=node.geom,m=node.matrix,box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5)});count+=g.tri}
  req(count===yards.triangles,'West yard exact face count');sourceTriangles+=count;
  for(const ob of yards.plants){
   req(table.has(ob.model)&&cat.models[ob.model].sourceSha256===ob.sourceSHA256,'Exact source plant dependency');
   const y=ob.yaw,m0=trs(ob.position,[0,Math.sin(y/2),0,Math.cos(y/2)],ob.scale);
   for(const node of table.get(ob.model).nodes){const g=node.geom,m=mul(m0,node.matrix),box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5),sourceLeaf:g.mat.mode==='MASK'});yardPlantTriangles+=g.tri;}
  }
  sourceTriangles+=yardPlantTriangles;
 }
 if(garden){
  const model=await loadGLTF(gl,new URL('art/pocket-garden.glb.gz',gen).href,surface,null,garden.glbSHA256,'original-pocket-garden',[],null);
  let count=0;for(const node of model.nodes){const g=node.geom,m=node.matrix,box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5)});count+=g.tri}
  req(count===garden.triangles,'Garden exact rendered face count');sourceTriangles+=count;
  for(const ob of garden.plants){
   req(table.has(ob.model)&&cat.models[ob.model].sourceSha256===ob.sourceSHA256,'Exact garden source plant dependency');
   const y=ob.yaw,m0=trs(ob.position,[0,Math.sin(y/2),0,Math.cos(y/2)],ob.scale);
   let n=0;for(const node of table.get(ob.model).nodes){const g=node.geom,m=mul(m0,node.matrix),box=corners(g.box,m),nm=nmatrix(m);rows.push({g,model:m,box,normal:nm.n,sign:nm.sign,vao:vao(g),center:box[0].map((v,i)=>(v+box[1][i])*.5),sourceLeaf:g.mat.mode==='MASK'});n+=g.tri;}
   req(n===ob.triangles,'Exact garden source plant face count');gardenPlantTriangles+=n;
  }
  req(gardenPlantTriangles===garden.sourcePlantTriangles,'Exact garden source plant total');sourceTriangles+=gardenPlantTriangles;
 }
 // Terrain draws exact new YGT1 packets. The temporary legacy loader above
 // supplies material objects only; do not draw the full terrain GLBs.
 const terrain=[];
 for(const [id,ref] of Object.entries(cat.terrain)){
  const url=new URL(ref.catalog,gen),b=await wire(url);req(await sha(b)===ref.sha256,'Terrain catalog changed');const d=json(b),source=placements.models.find(m=>m.id===id);req(d.sourceModel.sourceSHA256===source.sourceSha256,'Wrong terrain model');
  const prims=new Map(table.get(id).nodes.map(n=>[n.primitiveIndex,n.geom.mat]));
  for(const [cell,r] of Object.entries(d.cells)){
   if(id==='r24-native-soil-replacement'&&contextMode!==2&&!overlaps(r.bounds,[-58,-86,58,62]))continue;
   const packet=await readTerrainCell({catalog:d,cell,packedBytes:await wire(new URL(r.path,url)),expectedModelSHA256:source.sourceSha256,expectedSourceManifestSHA256:sourceIdentity});terrain.push({gpu:uploadTerrainCell(gl,packet),box:packet.bounds,prims,triangles:packet.triangleCount});
  }
 }
 const sRes=Math.min(2048,gl.getParameter(gl.MAX_TEXTURE_SIZE)),shadow=gl.createTexture(),sfb=gl.createFramebuffer();gl.bindTexture(gl.TEXTURE_2D,shadow);gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,sRes,sRes);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 gl.bindFramebuffer(gl.FRAMEBUFFER,sfb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,shadow,0);gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);req(gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE,'Direct shadow framebuffer incomplete');gl.bindFramebuffer(gl.FRAMEBUFFER,null);
 const center=[0,2,-12],light=center.map((x,i)=>x+sun[i]*130),lm=mul(ortho(78,86,12,260),look(light,sun.map(x=>-x)));const measuredDayExposure=(.18/.82)/.1927763531759926;let exposure=physicalNeighborhood&&expectHDR?measuredDayExposure:.23,indoorRangeDiagnostic=0,shadowMode=1,pilotEnabled=0,pilotMeta=null;
 const pilotTexture=gl.createTexture();gl.bindTexture(gl.TEXTURE_3D,pilotTexture);
 const expectPilot=new URLSearchParams(location.search).get('pilot')==='1';
 if(expectPilot){
  notify('Проверяем свежие физические пробы…');
  const pm=json(await wire(new URL('lighting/aki-probe-grid.json',gen)));
  req(pm.schema==='yomichi/aki-probe-grid-pilot/1'&&pm.sourceManifestSHA256===sourceIdentity&&pm.inputDigest==='2ac33226abef7c22abd0383a1b4466b0a71ce5efec1e8cefd609208bdd52fc04'&&pm.canonicalGeometry==='a3197b3d5d7a47a7ded09277cb3488e883da7c6345be5a393bc018353e61fee9'&&pm.pilotJSONSHA256==='508f1c207879531b8c3d277f66828f6be534e636593a1fe63790ae66b7041d3c'&&pm.runtimeApproval===false,'Pilot source binding invalid');
  const [nx,ny,nz]=pm.dim,limit=gl.getParameter(gl.MAX_3D_TEXTURE_SIZE);req([nx,ny,nz].every(Number.isSafeInteger)&&Math.max(nx,ny,nz*7)<=limit&&Math.min(nx,ny,nz)>1&&pm.stepM===1&&pm.origin.length===3&&pm.origin.every(Number.isFinite),'Unsupported pilot volume');
  const b=await wire(new URL('lighting/aki-probe-grid.bin.gz',gen));req(b.byteLength===pm.packedBytes&&await sha(b)===pm.packedSHA256,'Pilot transfer hash mismatch');
  const raw=await unzip(b);req(raw.byteLength===nx*ny*nz*7*8&&raw.byteLength===pm.rawBytes&&await sha(raw)===pm.rawSHA256,'Pilot decoded hash mismatch');
  gl.texImage3D(gl.TEXTURE_3D,0,gl.RGBA16F,nx,ny,nz*7,0,gl.RGBA,gl.HALF_FLOAT,new Uint16Array(raw.buffer,raw.byteOffset,raw.byteLength/2));pilotMeta=pm;
 }else gl.texImage3D(gl.TEXTURE_3D,0,gl.RGBA16F,1,1,1,0,gl.RGBA,gl.HALF_FLOAT,new Uint16Array(4));
 for(const [k,v]of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_R,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_3D,k,v);req(gl.getError()===0,'Pilot texture allocation failed');
 let candidate=null,candidateMode=0,hdrMode=expectHDR?3:0;
 if(expectCandidate){
  notify('Проверяем точное новое световое поле…');
  candidate=await loadCandidateLightfield(gl,new URL('candidate-lightfield/',gen),{
   metadataSHA256:'0bde68db01a8303e3f250e82f00268c768209ada42f23a622587fd83180cfa24',
   inputDigest:'785487d722428663cb60051b2de19ad08fd2421bf003866cec41b01bf7b7bf30',
   canonicalGeometry:'33fd692035a61a0e0466acfa4a7c2b64c2e75ba2adc8132ba9ac0d38e7e83b45',
   artSHA256:[art.glbSHA256,room.glbSHA256]});
  candidateMode=2;
 }
 if(expectNeighborhood){
  notify('Проверяем свежий свет всего нового квартала…');
  candidate=await loadNeighborhoodLightfield(gl,new URL('neighborhood-lightfield/',gen),{...neighborhoodBinding,artSHA256:[art.glbSHA256,room.glbSHA256,roof.glbSHA256,...lived.map(q=>q.a.glbSHA256)]});
  candidateMode=2;
 }
 if(expectExpanded){
  const exactHashes=[art.glbSHA256,room.glbSHA256,roof.glbSHA256,...lived.map(q=>q.a.glbSHA256),west.glbSHA256,yards.glbSHA256,loop.glbSHA256];
  req(exactHashes.length===8&&exactHashes.every((h,i)=>h===westExpandedBinding.artSHA256[i]),'Expanded actual art identity differs from physical capture');
  notify('Загрузка нового физического света западного квартала…');
  candidate=await loadWestField(gl,new URL('west-neighborhood-lightfield/',gen),westExpandedBinding,expandedMeta);candidateMode=2;
 }
 function common(p,vp,eye,depth){
  gl.useProgram(p);gl.uniformMatrix4fv(U(p,'vp'),false,vp);gl.uniformMatrix4fv(U(p,'lightVP'),false,lm);gl.uniform3fv(U(p,'eye'),eye);gl.uniform3fv(U(p,'sunDir'),sun);gl.uniform3fv(U(p,'sunE'),sunE);gl.uniform3fv(U(p,'skySH[0]'),sh);gl.uniform1f(U(p,'exposure'),exposure);gl.uniform1f(U(p,'shadowRes'),sRes);gl.uniform1i(U(p,'depthPass'),depth);gl.uniform1i(U(p,'leafOptics'),leafOptics);gl.uniform1i(U(p,'coverageAA'),coverageAA);gl.uniform1i(U(p,'shadowMode'),shadowMode);gl.uniform1i(U(p,'pilotEnabled'),pilotEnabled);gl.uniform3fv(U(p,'pilotOrigin'),pilotMeta?.origin||[0,0,0]);gl.uniform3fv(U(p,'pilotDim'),pilotMeta?.dim||[1,1,1]);gl.uniform1f(U(p,'pilotStep'),pilotMeta?.stepM||1);bind(8,gl.TEXTURE_3D,candidate?.domains.outdoor.irr||pilotTexture);gl.uniform1i(U(p,'pilotVolume'),8);bind(7,gl.TEXTURE_2D,depth?fallback[0]:shadow);gl.uniform1i(U(p,'shadowMap'),7);
  if(candidate){
   gl.uniform1i(U(p,'candidateMode'),candidateMode);gl.uniform1i(U(p,'indoorRangeDiagnostic'),indoorRangeDiagnostic);gl.uniform1i(U(p,'hdrMode'),hdrMode);
   for(const [unit,target,tex,name] of [[15,gl.TEXTURE_3D,candidate.domains.indoor.irr,'roomVolume'],[13,gl.TEXTURE_3D,candidate.domains.outdoor.selection,'outerSelection'],[14,gl.TEXTURE_3D,candidate.domains.indoor.selection,'roomSelection'],[9,gl.TEXTURE_2D_ARRAY,candidate.spec,'candidateSpec'],[12,gl.TEXTURE_2D,candidate.lut,'brdfLUT'],[6,gl.TEXTURE_2D,candidate.positions,'probePositions']]){bind(unit,target,tex);gl.uniform1i(U(p,name),unit);}
  }
 }
 function material(p,m,sourceLeaf=false,thin=[0,0],exact=[0,0,0]){gl.uniform2fv(U(p,'measuredThin'),thin);gl.uniform3fv(U(p,'exactGlass'),exact);gl.uniform1i(U(p,'sourceLeaf'),sourceLeaf?1:0);gl.uniform4fv(U(p,'baseFactor'),m.base);gl.uniform4f(U(p,'material'),m.rough,m.metal,m.normal,m.ao);gl.uniform3fv(U(p,'emission'),m.em);gl.uniform1f(U(p,'f0'),((1-m.ior)/(1+m.ior))**2);gl.uniform1f(U(p,'specWeight'),m.specWeight??1);gl.uniform1f(U(p,'alphaCut'),m.cut??.5);gl.uniform1i(U(p,'alphaMode'),m.mode==='MASK'?1:m.mode==='BLEND'?2:0);gl.uniform1i(U(p,'hasNormal'),m.maps[2]?1:0);gl.uniform1i(U(p,'unlit'),m.unlit?1:0);
  const uv=[],mats=[];for(let i=0;i<5;i++){const map=m.maps[i];uv.push(map?.uv||0);mats.push(...(map?.mat||mat3));bind(i,gl.TEXTURE_2D,map?.tex||fallback[i]);gl.uniform1i(U(p,['baseTex','mrTex','normalTex','aoTex','emTex'][i]),i)}gl.uniformMatrix3fv(U(p,'uvTx[0]'),false,mats);gl.uniform1iv(U(p,'uvSet[0]'),uv);
 }
 function drawMesh(r,p,range){const g=r.g,m=g.mat;gl.uniformMatrix4fv(U(p,'model'),false,r.model);gl.uniformMatrix3fv(U(p,'normalM'),false,r.normal);material(p,m,r.sourceLeaf,r.measuredThin,r.exactGlass);gl.bindVertexArray(r.vao);if(!g.attrs[2])gl.vertexAttrib2f(2,0,0);if(!g.attrs[3])gl.vertexAttrib2f(3,0,0);if(!g.attrs[4])gl.vertexAttrib4f(4,1,1,1,1);gl.frontFace(r.sign<0?gl.CW:gl.CCW);if(m.double||m.mode==='BLEND')gl.disable(gl.CULL_FACE);else gl.enable(gl.CULL_FACE);
  if(range){
   req(range.first>=0&&range.count>0&&range.first+range.count<=g.count,'Invalid sorted glass range');
   if(g.ind){const bytes=g.ind.type===gl.UNSIGNED_INT?4:g.ind.type===gl.UNSIGNED_SHORT?2:1;gl.drawElements(g.mode,range.count,g.ind.type,(g.ind.off||0)+range.first*bytes);}else gl.drawArrays(g.mode,range.first,range.count);
  }else if(g.ind)gl.drawElements(g.mode,g.count,g.ind.type,g.ind.off||0);else gl.drawArrays(g.mode,0,g.count);
 }
 function drawScene(vp,eye,depth,forward){
  let tri=0,calls=0;
  if(!depth&&coverageAA)gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE);else gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
  gl.disable(gl.CULL_FACE);gl.frontFace(gl.CCW);common(nativeP,vp,eye,depth);roadBind(nativeP);bind(0,gl.TEXTURE_2D_ARRAY,nativeArrays[0]);bind(1,gl.TEXTURE_2D_ARRAY,nativeArrays[1]);gl.uniform1i(U(nativeP,'colorTex'),0);gl.uniform1i(U(nativeP,'surfaceTex'),1);gl.uniform3fv(U(nativeP,'averageColor[0]'),world.averages.flat());gl.uniform1i(U(nativeP,'transparentPass'),0);gl.bindVertexArray(nativeVA);tri+=native.draw(0,vp,eye,false);
  common(meshP,vp,eye,depth);for(const r of rows)if(r.g.mat.mode!=='BLEND'&&boxVisible(r.box,vp)){drawMesh(r,meshP);tri+=r.g.tri;calls++}
  common(terrainP,vp,eye,depth);gl.disable(gl.CULL_FACE);gl.frontFace(gl.CCW);
  for(const t of terrain)if(boxVisible(t.box,vp)){t.gpu.draw((m,pi)=>{const mat=t.prims.get(pi);req(mat,'Terrain primitive source material missing '+pi);material(terrainP,mat);calls++});tri+=t.triangles}
  if(!depth){
   gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);gl.enable(gl.BLEND);if(hdrMode)gl.blendFuncSeparate(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE);else gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
   common(meshP,vp,eye,0);const visibleGlass=rows.filter(r=>r.g.mat.mode==='BLEND'&&boxVisible(r.box,vp));
   const ordered=visibleGlass.flatMap(r=>hdrMode===3&&r.glassRanges?r.glassRanges.map(q=>({r,range:q,center:q.center})):[{r,range:null,center:r.center}]);
   const sortKey=c=>hdrMode===3?sum(c.map((x,i)=>(x-eye[i])*forward[i])):sum(c.map((x,i)=>(x-eye[i])**2));
   ordered.sort((a,b)=>sortKey(b.center)-sortKey(a.center));
   for(const {r,range} of ordered){drawMesh(r,meshP,range);tri+=range?range.count/3:r.g.tri;calls++}
   common(nativeP,vp,eye,0);roadBind(nativeP);gl.disable(gl.CULL_FACE);bind(0,gl.TEXTURE_2D_ARRAY,nativeArrays[0]);bind(1,gl.TEXTURE_2D_ARRAY,nativeArrays[1]);gl.uniform1i(U(nativeP,'transparentPass'),1);gl.bindVertexArray(nativeVA);tri+=native.draw(1,vp,eye,false);gl.depthMask(true);gl.disable(gl.BLEND);
  }
  gl.bindVertexArray(null);return {triangles:tri,drawCalls:calls};
 }
 notify('Новые прямые тени: источник 2004-08-16…');gl.bindFramebuffer(gl.FRAMEBUFFER,sfb);gl.viewport(0,0,sRes,sRes);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.clear(gl.DEPTH_BUFFER_BIT);const shadowDraw=drawScene(lm,light,1);gl.bindFramebuffer(gl.FRAMEBUFFER,null);req(!gl.isContextLost()&&gl.getError()===0,'Shadow pass failed');
 const empty=gl.createVertexArray();let last=null,hdr=null;
 if(expectHDR)req(gl.getExtension('EXT_color_buffer_float'),'RGBA16F linear framebuffer unsupported');
 const adapt=query.get('adapt')==='1';req(!adapt||(physicalNeighborhood&&expectHDR&&query.get('qa')==='1'),'Adaptive camera requires exact HDR neighborhood QA');
 const cameraMeter=adapt?createCameraMeter(gl,prog(skyVertex,meterFragment),empty,measuredDayExposure):null;
 function ensureHDR(){
  if(hdr?.w===canvas.width&&hdr?.h===canvas.height)return hdr;
  if(hdr){gl.deleteTexture(hdr.color);gl.deleteRenderbuffer(hdr.depth);gl.deleteFramebuffer(hdr.fb);}
  const w=canvas.width,h=canvas.height,fb=gl.createFramebuffer(),color=gl.createTexture(),depth=gl.createRenderbuffer();
  gl.bindTexture(gl.TEXTURE_2D,color);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA16F,w,h);
  for(const [k,v]of [[gl.TEXTURE_MIN_FILTER,gl.NEAREST],[gl.TEXTURE_MAG_FILTER,gl.NEAREST],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
  gl.bindRenderbuffer(gl.RENDERBUFFER,depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
  gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,color,0);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
  gl.drawBuffers([gl.COLOR_ATTACHMENT0]);gl.readBuffer(gl.COLOR_ATTACHMENT0);
  req(gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE&&gl.getError()===0,'RGBA16F framebuffer allocation failed');
  return hdr={w,h,fb,color,depth};
 }
 function draw(c){
  const f=[Math.sin(c.yaw)*Math.cos(c.pitch),Math.sin(c.pitch),-Math.cos(c.yaw)*Math.cos(c.pitch)],r=normalize(cross(f,[0,1,0])),u=cross(r,f),eye=[c.x,c.y,c.z],aspect=canvas.width/canvas.height,vp=mul(persp(66*Math.PI/180,aspect,.07,180),look(eye,f));
  gl.bindFramebuffer(gl.FRAMEBUFFER,hdrMode?ensureHDR().fb:null);gl.viewport(0,0,canvas.width,canvas.height);gl.depthMask(true);gl.clear(gl.DEPTH_BUFFER_BIT|gl.COLOR_BUFFER_BIT);gl.disable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);gl.useProgram(skyP);gl.bindVertexArray(empty);bind(0,gl.TEXTURE_2D,sky);gl.uniform1i(U(skyP,'skyTex'),0);gl.uniform3fv(U(skyP,'fw'),f);gl.uniform3fv(U(skyP,'rightDir'),r);gl.uniform3fv(U(skyP,'upDir'),u);gl.uniform1f(U(skyP,'tanHalf'),Math.tan(33*Math.PI/180));gl.uniform1f(U(skyP,'aspect'),aspect);gl.uniform1f(U(skyP,'exposure'),exposure);gl.uniform1i(U(skyP,'hdrMode'),hdrMode);gl.drawArrays(gl.TRIANGLES,0,3);gl.enable(gl.DEPTH_TEST);last=drawScene(vp,eye,0,f);
  if(hdrMode){if(cameraMeter)exposure=cameraMeter.sample(hdr.color,performance.now()/1000);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,canvas.width,canvas.height);gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.useProgram(toneP);gl.bindVertexArray(empty);bind(0,gl.TEXTURE_2D,hdr.color);gl.uniform1i(U(toneP,'hdrTex'),0);gl.uniform1f(U(toneP,'exposure'),exposure);gl.drawArrays(gl.TRIANGLES,0,3);gl.bindVertexArray(null);}
  return last;
 }
 const debug=gl.getExtension('WEBGL_debug_renderer_info');
 return {world,catalog:cat,westPath,draw,setShadowMode:m=>{req(Number.isInteger(m)&&m>=0&&m<=2,'Invalid diagnostic shadow mode');shadowMode=m},setPilot:v=>{req(!v||pilotMeta,'Pilot not loaded');pilotEnabled=v?1:0},setCandidate:m=>{req(candidate&&Number.isInteger(m)&&m>=0&&m<=2,'Candidate comparison unavailable');candidateMode=m},hdrProbe:()=>{req(hdr&&hdrMode,'Linear framebuffer unavailable');gl.bindFramebuffer(gl.FRAMEBUFFER,hdr.fb);const a=new Float32Array(hdr.w*hdr.h*4);gl.readPixels(0,0,hdr.w,hdr.h,gl.RGBA,gl.FLOAT,a);gl.bindFramebuffer(gl.FRAMEBUFFER,null);req(gl.getError()===0,'Linear framebuffer readback failed');let peak=0,over=0,bad=0,logSum=0,count=0;const hist=new Uint32Array(128);for(let i=0;i<a.length;i+=4){let m=Math.max(a[i],a[i+1],a[i+2]);if(!Number.isFinite(m)||Math.min(a[i],a[i+1],a[i+2])<0)bad++;else{peak=Math.max(peak,m);if(m>1)over++;const Y=Math.max(1e-5,.2126*a[i]+.7152*a[i+1]+.0722*a[i+2]),ly=Math.log2(Y);logSum+=ly;count++;hist[Math.max(0,Math.min(127,Math.floor((ly+17)*4)))]++;}}const q=p=>{let n=0;for(let i=0;i<hist.length;i++){n+=hist[i];if(n>=p*count)return 2**(i/4-17+.125)}return 0};return {peak,over,bad,pixels:hdr.w*hdr.h,linearLuminance:{logAverage:count?2**(logSum/count):0,p10:q(.1),p50:q(.5),p90:q(.9)}}},setNeighborhoodComparison:m=>{req(expectNeighborhood&&expectHDR&&Number.isInteger(m)&&m>=0&&m<=2,'Neighborhood comparison unavailable');indoorRangeDiagnostic=m===0?1:0;exposure=m===2?measuredDayExposure:.23},setHDR:m=>{req(expectHDR&&Number.isInteger(m)&&m>=0&&m<=3,'HDR comparison unavailable');hdrMode=m},stats:()=>({westCandidate:west?.glbSHA256||null,loopCandidate:loop?.glbSHA256||null,gardenCandidate:garden?.glbSHA256||null,gardenTriangles:garden?.triangles||0,gardenSupportTriangles:westPath?.gardenTriangles||0,gardenPlants:garden?.plants.length||0,gardenPlantTriangles,loopTriangles:loop?.triangles||0,loopSupportTriangles:westPath?.loopTriangles||0,loopRouteM:westPath?.loopLength||0,yardCandidate:yards?.glbSHA256||null,yardTriangles:yards?.triangles||0,yardPlants:yards?.plants.length||0,yardPlantTriangles,westTriangles:west?.triangles||0,westSupportTriangles:westPath?.triangles||0,westRouteM:westPath?.length||0,contextMode,contextExtraPlacements:cat.instances.length-baseInstanceCount,contextExtraModels:Object.keys(cat.models).length-baseModelCount,contextTextureBytes:farTextureBytes,livedRooms:lived.length,livedTriangles:sum(lived.map(q=>q.a.triangles)),roofCandidate:roof?.glbSHA256||null,roofTiles:roof?.realTilePatches||0,roofTileTriangles:roof?.newTileTriangles||0,detail:detail?1:0,importedTextureBytes:textureBytes,importedTextureCount:allocated.size,contentCacheHits:surface.contentHits,importedTextureLarge:[...allocated.values()].filter(q=>Math.max(q.w,q.h)>512).length,hdrMode,hdrFormat:hdr?'RGBA16F':null,measuredThinSheets:rows.filter(r=>r.measuredThin).length,closedPaneTriangles:sum(rows.filter(r=>r.exactGlass?.[0]===5).map(r=>r.g.tri)),taggedSheetRanges:sum(rows.filter(r=>r.exactGlass?.[0]===4&&r.glassRanges).map(r=>r.glassRanges.length)),candidateMode,indoorRangeDiagnostic,exposure,cameraMeter:cameraMeter?.stats()||null,neighborhoodLight:expectNeighborhood?1:0,expandedLight:expectExpanded?1:0,candidateFieldSHA256:candidate?.metadataSHA256||null,leafOptics,samples,coverageAA,sourceLeafDrawRows:rows.filter(r=>r.sourceLeaf).length,roomCandidate:room?.glbSHA256||null,roomTriangles:room?.triangles||0,roomReplacedFaces:room?.sourceFaces||0,artCandidate:art?.glbSHA256||null,artTriangles:art?.triangles||0,removedLegacyFaces:art?.sourceFaces||0,sourceTriangles,sourceModels:cat.models?Object.keys(cat.models).length:0,placements:cat.instances.length,shadowMode,pilotEnabled,pilotRawSHA256:pilotMeta?.rawSHA256||null,terrainCells:terrain.length,shadowDraw,last,renderer:debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):null,glError:gl.getError(),contextLost:gl.isContextLost(),sourceManifest:sourceIdentity,lighting:candidateMode===2?'direct solar + fresh candidate E and GGX (probe approximation)':candidateMode===1?'direct solar + fresh candidate E':' '+(pilotEnabled?'direct solar shadow + fresh source probe range-gated pilot (not receiver acceptance)':'direct solar shadow + unoccluded sky SH; no bounced GI')}),};
}
