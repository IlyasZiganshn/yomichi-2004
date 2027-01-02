// Independent detail QA copy of the frozen source loader; geometry/UV/material behavior unchanged.
import {metricFacadeUV,seamMetricFacade} from '../../facade-surfaces.mjs?v=r16';
import {verifiedFallbackImage} from '../../verified-fallback.mjs';
// Small offline-first glTF 2 static renderer loader. No remote dependencies.
// Original scene/mesh hierarchy, normalized integer attributes, sparse
// accessors, both texture coordinate sets, vertex colors and samplers survive.
// No network origins are allowed for runtime dependencies; ship licensed source.
import {mul} from '../../math.js';
import {prepareRigidGeometry} from '../../visibility.mjs';
export const I=()=>new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
export function trs(t=[0,0,0],r=[0,0,0,1],s=[1,1,1]){
 const [x,y,z,w]=r,m=I();m[0]=1-2*(y*y+z*z);m[1]=2*(x*y+z*w);m[2]=2*(x*z-y*w);
 m[4]=2*(x*y-z*w);m[5]=1-2*(x*x+z*z);m[6]=2*(y*z+x*w);
 m[8]=2*(x*z+y*w);m[9]=2*(y*z-x*w);m[10]=1-2*(x*x+y*y);
 for(let j=0;j<3;j++)for(let i=0;i<3;i++)m[j*4+i]*=s[j];m.set(t,12);return m;
}
export function transform(m,v){return [0,1,2].map(i=>m[i]*v[0]+m[i+4]*v[1]+m[i+8]*v[2]+m[i+12]);}
export function nmatrix(m){ // transpose(inverse(mat3(M))); matrix columns are cofactors
 const ax=m[0],ay=m[1],az=m[2],bx=m[4],by=m[5],bz=m[6],cx=m[8],cy=m[9],cz=m[10];
 const co=[by*cz-bz*cy,bz*cx-bx*cz,bx*cy-by*cx,cy*az-cz*ay,cz*ax-cx*az,cx*ay-cy*ax,ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx],d=ax*co[0]+ay*co[1]+az*co[2];const volume=Math.hypot(ax,ay,az)*Math.hypot(bx,by,bz)*Math.hypot(cx,cy,cz);if(!Number.isFinite(d)||volume===0||Math.abs(d)<=1e-10*volume)throw Error('Degenerate glTF or placement transform');
 return {n:co.map(a=>a/d),sign:Math.sign(d)};
}
export function corners(b,m){const c=[];for(let ix of [0,1])for(let iy of [0,1])for(let iz of [0,1])c.push(transform(m,[b[ix][0],b[iy][1],b[iz][2]]));
 return [[0,1,2].map(i=>Math.min(...c.map(p=>p[i]))),[0,1,2].map(i=>Math.max(...c.map(p=>p[i])))];}
const types={5120:Int8Array,5121:Uint8Array,5122:Int16Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array};
const dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
function norm(v,t){return t===5120?Math.max(v/127,-1):t===5121?v/255:t===5122?Math.max(v/32767,-1):t===5123?v/65535:t===5125?v/4294967295:v;}
const getters={5120:'getInt8',5121:'getUint8',5122:'getInt16',5123:'getUint16',5125:'getUint32',5126:'getFloat32'};
function local(url,base){const full=new URL(url,base);
 if(full.protocol!=='data:'&&full.origin!==location.origin)throw Error('Non-local URI in packaged glTF');return full.href;}
async function get(url){const r=await fetch(url);if(!r.ok)throw Error('glTF resource missing: '+url+' ('+r.status+')');return r;}
function split(raw){const v=new DataView(raw),td=new TextDecoder();if(v.byteLength<12||v.getUint32(0,true)!==0x46546c67)return {d:JSON.parse(td.decode(raw)),bin:null};
 if(v.getUint32(4,true)!==2||v.getUint32(8,true)!==raw.byteLength)throw Error('Invalid GLB2 header');
 let d,bin;for(let off=12;off<raw.byteLength;){let n=v.getUint32(off,true),tag=v.getUint32(off+4,true);off+=8;if(off+n>raw.byteLength)throw Error('Invalid GLB chunk length');if(tag===0x4e4f534a)d=JSON.parse(td.decode(new Uint8Array(raw,off,n)).replace(/\0+$/,''));if(tag===0x004e4942)bin=raw.slice(off,off+n);off+=n;}
 if(!d)throw Error('Missing glTF JSON');return {d,bin};}
export async function loadGLTF(g,modelURL,surfaces,precalc=null,expectedSourceSha256=null,expectedModelId=null,emissiveOverrides=[],glassRegistry=null){
 let raw=await(await get(modelURL)).arrayBuffer();const transportBytes=raw.byteLength;
 // Some servers transparently decode Content-Encoding:gzip, others (Pages
 // application/gzip) deliver compressed bytes. Detect bytes, not URL/headers.
 let head=new Uint8Array(raw,0,Math.min(2,raw.byteLength));
 if(head[0]===0x1f&&head[1]===0x8b)raw=await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 if(precalc){const hash=globalThis.crypto?.subtle?Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw))).map(v=>v.toString(16).padStart(2,'0')).join(''):'invalid';if(hash!==precalc.sha256)precalc=null;}
 if(expectedSourceSha256&&(!globalThis.crypto?.subtle||Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),v=>v.toString(16).padStart(2,'0')).join('')!==expectedSourceSha256))throw Error('Cooked source GLB hash mismatch: '+modelURL);
 const {d,bin}=split(raw);
 if(glassRegistry){
  if(glassRegistry.sourceSha256!==expectedSourceSha256||!Array.isArray(glassRegistry.materials))throw Error('Glass registry source mismatch '+expectedModelId);
  const used=new Set();
  for(const q of glassRegistry.materials){
   const m=d.materials?.[q.materialIndex],p=d.meshes?.[q.meshIndex]?.primitives?.[q.primitiveIndex];
   if(!m||!p||used.has(q.materialIndex)||p.material!==q.materialIndex||m.name!==q.materialName||m.alphaMode!=='BLEND'||!!m.doubleSided!==q.originalDoubleSided||m.extras?.yomichiDielectric||p.extras?.yomichiDielectricSheets||m.pbrMetallicRoughness?.metallicFactor!==0||m.pbrMetallicRoughness?.baseColorTexture||m.pbrMetallicRoughness?.metallicRoughnessTexture||m.normalTexture)throw Error('Invalid exact source glass '+expectedModelId+'/'+q.materialName);
   used.add(q.materialIndex);m.doubleSided=true;m.extras={...m.extras,yomichiDielectric:q.tag};p.extras={...p.extras,yomichiDielectricSheets:q.sheets};
  }
 }

 if(String(d.asset?.version)!=='2.0')throw Error('Expected glTF 2.0: '+modelURL);
 const requiredOK=new Set(['KHR_mesh_quantization','KHR_texture_transform','EXT_texture_webp','KHR_materials_emissive_strength','KHR_materials_ior','KHR_materials_unlit','KHR_materials_specular']);
 for(const ext of d.extensionsRequired||[])if(!requiredOK.has(ext))throw Error('Unsupported required glTF extension '+ext+'; convert during packaging: '+modelURL);
 const buffers=await Promise.all((d.buffers||[]).map(async(b,i)=>b.uri?(await get(local(b.uri,modelURL))).arrayBuffer():i===0&&bin?bin:Promise.reject(Error('Missing glTF buffer '+i))));
 const bviews=d.bufferViews||[],gpu=new Map(),repacked=new Map(),textureCache=new Map();
 const aniso=g.getExtension('EXT_texture_filter_anisotropic'),maxAniso=aniso?Math.min(8,g.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)):1;
 function viewBytes(n){let v=bviews[n];return new Uint8Array(buffers[v.buffer],v.byteOffset||0,v.byteLength);}
 function readAccessor(i,asFloat=true){
  const a=d.accessors[i],dim=dims[a.type],ct=a.componentType,Class=types[ct],cb=Class?.BYTES_PER_ELEMENT;if(!dim||!cb)throw Error('Unsupported accessor '+i);
  const arr=asFloat?new Float32Array(a.count*dim):new Class(a.count*dim);
  function read(target,at,bs,from){const dv=new DataView(buffers[bs.buffer]);for(let k=0;k<dim;k++){let val=dv[getters[ct]](from+(bs.byteOffset||0)+k*cb,true);target[at+k]=asFloat&&a.normalized?norm(val,ct):val;}}
  if(a.bufferView!==undefined){const b=bviews[a.bufferView],step=b.byteStride||dim*cb;for(let j=0;j<a.count;j++)read(arr,j*dim,b,(a.byteOffset||0)+j*step);}
  if(a.sparse){const s=a.sparse,ii=s.indices,iv=bviews[ii.bufferView],dv=new DataView(buffers[iv.buffer]),vs=bviews[s.values.bufferView],ic=types[ii.componentType].BYTES_PER_ELEMENT;
   for(let j=0;j<s.count;j++){const target=dv[getters[ii.componentType]]((iv.byteOffset||0)+(ii.byteOffset||0)+j*ic,true);if(target>=a.count)throw Error('Sparse index out of bounds');read(arr,target*dim,vs,(s.values.byteOffset||0)+j*dim*cb);}}
  return arr;
 }
 function createBuffer(arr,tar){const v=g.createBuffer();g.bindBuffer(tar,v);g.bufferData(tar,arr,g.STATIC_DRAW);return v;}
 function attr(i,tar=g.ARRAY_BUFFER){const a=d.accessors[i],bv=bviews[a.bufferView];let gpuBuf,off,stride;
  if(a.sparse||!bv){let key=i+':'+tar;if(!repacked.has(key))repacked.set(key,createBuffer(readAccessor(i,false),tar));gpuBuf=repacked.get(key);off=0;stride=0;}
  else {const key=a.bufferView+':'+tar;if(!gpu.has(key))gpu.set(key,createBuffer(viewBytes(a.bufferView),tar));gpuBuf=gpu.get(key);off=a.byteOffset||0;stride=bv.byteStride||0;}
  return {buf:gpuBuf,size:dims[a.type],type:a.componentType,norm:!!a.normalized,off,stride,count:a.count};}
 function autoNormals(pos,idx,mode){let n=new Float32Array(pos.length);
   for(let j=0;j<(idx?.length||pos.length/3)-(mode===4?0:2);j+=mode===4?3:1){let q=mode===5&&(j%2)?[j+1,j,j+2]:mode===6?[0,j+1,j+2]:[j,j+1,j+2];let [a,b,c]=q.map(x=>(idx?idx[x]:x)*3);
    const u=[0,1,2].map(k=>pos[b+k]-pos[a+k]),v=[0,1,2].map(k=>pos[c+k]-pos[a+k]),k=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
    for(let i of [a,b,c])for(let t=0;t<3;t++)n[i+t]+=k[t];}
   for(let i=0;i<n.length;i+=3){let v=Math.hypot(n[i],n[i+1],n[i+2])||1;n[i]/=v;n[i+1]/=v;n[i+2]/=v;}return n;}
 async function loadExternalImage(im){
  const url=local(im.uri,modelURL),r=await get(url),name=new URL(url).pathname.split('/').pop();
  const ground=new URL(url).pathname.includes('/r24-ground-maps/');if(!ground&&!new URL(url).pathname.includes('/facade-model-maps/'))return r.blob();
  const id=im.extras?.yomichiRaster?.id;
  if(!id||!(/^[a-f0-9]{64}$/.test(id))||name!==id+(ground?'.png':'.jpg'))throw Error('Invalid shared facade image identity '+url);
  const a=await r.arrayBuffer(),h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
  if(h!==id)throw Error('Shared facade image hash mismatch '+url);
  return new Blob([a],{type:im.mimeType||'image/jpeg'});
 }
 const imgPromises=new Map(),imageDigests=new Map();
 async function digestImage(i,blob){if(!imageDigests.has(i))imageDigests.set(i,(async()=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),v=>v.toString(16).padStart(2,'0')).join(''))());return imageDigests.get(i);}
 function imageBlob(i){if(!imgPromises.has(i))imgPromises.set(i,(async()=>{const im=d.images[i];return im.uri?(im.extras?.yomichiFallback?verifiedFallbackImage(local(im.uri,modelURL),im.extras.yomichiFallback):loadExternalImage(im)):new Blob([viewBytes(im.bufferView)],{type:im.mimeType});})());return imgPromises.get(i);}
 async function texture(info,role){
  const isSrgb=role==='s';
  if(!info)return null;const tex=d.textures[info.index],i=tex.extensions?.EXT_texture_webp?.source??tex.source,sam=d.samplers?.[tex.sampler]||{};
  const packed=d.images[i].extras?.yomichiRaster,rec=packed?.refs?.[String(info.index)]?.[role],block=rec&&surfaces?.get(rec),key=info.index+'/'+role;
  if(!textureCache.has(key))textureCache.set(key,(async()=>{
   if(block)return block;
   const shared=surfaces?.fallback,sharedKey=packed&&[packed.id,isSrgb,sam.minFilter||9987,sam.magFilter||9729,sam.wrapS||10497,sam.wrapT||10497].join('/');
   const decode=async()=>{const bitmapOptions={colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none'},blob=await imageBlob(i);let b=await createImageBitmap(blob,bitmapOptions);const sourceW=b.width,sourceH=b.height,imgName=d.images[i].name||'',exactShootAtlas=expectedModelId==='nature-yamazakura-far-pruned-i6-combined'&&imgName==='16 mature cherry shoot leaf-group photo atlas'&&sourceW===512&&sourceH===1536&&isSrgb,exactRoad=expectedModelId==='district-road'&&imgName.startsWith('Poly Haven '),exactGate=expectedModelId==='kitahashi-gate'&&(/^(Original Kitahashi gate lettering|Actual fired clay face atlas|Actual mortar scan)/.test(imgName)),edge=exactShootAtlas?1536:exactRoad?1024:exactGate?(imgName.startsWith('Original')?1240:1024):isSrgb&&(/^(arch-house|arch-kyoto-|arch-kyomanga|arch-kyorest|arch-kyodojo|arch-flowers|ky-shop|arch-store)/.test(expectedModelId||''))?Math.max(surfaces?.edgeCap||384,(/^(ky-shop|arch-store)$/.test(expectedModelId||'')&&/^(Original|Fictional|Four original|Handlettered)/i.test(d.images[i].name||''))?1024:512):surfaces?.edgeCap||2048;const scale=Math.min(1,edge/Math.max(b.width,b.height)),w=Math.max(1,Math.round(b.width*scale)),h=Math.max(1,Math.round(b.height*scale)),cache=surfaces?.contentCache;
    const identity=cache?[await digestImage(i,blob),isSrgb,sam.minFilter||9987,sam.magFilter||9729,sam.wrapS||10497,sam.wrapT||10497].join('/'):null;
    const records=identity?(cache.get(identity)||[]):[];
    const hit=records.filter(q=>q.w>=w&&q.h>=h).sort((a,b)=>a.w*a.h-b.w*b.h)[0];
    if(hit){b.close();surfaces.contentHits++;return hit.promise;}
    const upload=async()=>{
    if(scale<1){const small=await createImageBitmap(b,{...bitmapOptions,resizeWidth:w,resizeHeight:h,resizeQuality:'high'});b.close();b=small;}const actualEdge=Math.max(b.width,b.height),t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);
    g.texImage2D(g.TEXTURE_2D,0,isSrgb?g.SRGB8_ALPHA8:g.RGBA8,g.RGBA,g.UNSIGNED_BYTE,b);b.close();g.generateMipmap(g.TEXTURE_2D);
    for(const [k,v]of [[g.TEXTURE_MIN_FILTER,sam.minFilter||9987],[g.TEXTURE_MAG_FILTER,sam.magFilter||9729],[g.TEXTURE_WRAP_S,sam.wrapS||10497],[g.TEXTURE_WRAP_T,sam.wrapT||10497]])g.texParameteri(g.TEXTURE_2D,k,v);
    if(aniso)g.texParameterf(g.TEXTURE_2D,aniso.TEXTURE_MAX_ANISOTROPY_EXT,maxAniso);surfaces?.registerFallback?.(t,blob,sourceW,sourceH,isSrgb,sam,actualEdge);return t;};
    const promise=upload();if(identity){records.push({w,h,promise});cache.set(identity,records);}return promise;};
   if(surfaces?.contentCache||!sharedKey||!shared)return decode();if(!shared.has(sharedKey))shared.set(sharedKey,decode());return shared.get(sharedKey);
  })());
  let transform=info.extensions?.KHR_texture_transform||{},uv=transform.texCoord??info.texCoord??0;if(uv>1)throw Error('Only TEXCOORD_0 and 1 are mapped');
  const [ox,oy]=transform.offset||[0,0],[sx,sy]=transform.scale||[1,1],r=transform.rotation||0,c=Math.cos(r),s=Math.sin(r);
  return {tex:await textureCache.get(key),gpuRole:block?role:null,uv,mat:[sx*c,sx*s,0,-sy*s,sy*c,0,ox,oy,1]};
 }
 const localEmissive=emissiveOverrides.filter(e=>e.modelId===expectedModelId),usedEmissive=new Set();
 // Only clear, physically closed pane sets with audited manifold box topology.
 // Preserve geometry, depth behavior, and prior measured single-sheet path.
 const actualClosedClear=new Set(['aki-hinata|MAT_CLS_Glass','aki-arakawa|MAT_HSA_Glass','aki-kikuya|MAT_DN_Glass','aki-hoshino|MAT_KK_Glass','aki-komatsu|MAT_PF_Glass','arch-takeout|lambert3']);

 const makeMaterial=async m=>{let p=m.pbrMetallicRoughness||{},spec=m.extensions?.KHR_materials_specular;if(spec){let valid=expectedModelId==='r24-native-soil-replacement'&&(m.alphaMode||'OPAQUE')==='OPAQUE'&&p.metallicFactor===0;let grass=m.name.startsWith('ambientCG Grass004')&&Object.keys(spec).length===1&&Number.isFinite(spec.specularFactor)&&spec.specularFactor>=0&&spec.specularFactor<=1;let bed=(m.name==='R46 blended actual grass/soil/sparse scan root bed page 0'||m.name==='R46 blended actual grass/soil/sparse scan root bed page 1')&&Object.keys(spec).length===2&&spec.specularFactor===1&&spec.specularTexture?.index===p.metallicRoughnessTexture?.index&&Object.keys(spec.specularTexture||{}).length===1&&m.occlusionTexture?.index===spec.specularTexture?.index;if(!(valid&&(grass||bed)))throw Error('Unsupported effective canopy specular source: '+expectedModelId+'/'+m.name);}let rawEmission=m.emissiveFactor||[0,0,0],oldStrength=m.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1,emit=rawEmission.map(x=>x*oldStrength);let e=localEmissive.find(x=>x.materialName===m.name);
  if(e){if(usedEmissive.has(e.materialName)||e.originalEmissiveStrength!==oldStrength||!rawEmission.every((x,i)=>x===e.originalEmissiveFactor[i])||!Array.isArray(e.emissionRGB)||e.emissionRGB.length!==3||!e.emissionRGB.every(x=>Number.isFinite(x)&&x>=0))throw Error('Actual luminaire source material mismatch: '+expectedModelId+'/'+m.name);usedEmissive.add(e.materialName);emit=e.emissionRGB;}
  return {label:m.name||'material',closedClear:actualClosedClear.has(expectedModelId+'|'+m.name)&&m.alphaMode==='BLEND'&&!m.extras?.yomichiDielectric,thinDielectric:m.extras?.yomichiDielectric||null,mode:m.alphaMode||'OPAQUE',cut:m.alphaCutoff??.5,double:!!m.doubleSided,base:p.baseColorFactor||[1,1,1,1],metal:p.metallicFactor??1,rough:p.roughnessFactor??1,normal:m.normalTexture?.scale??1,ao:m.occlusionTexture?.strength??1,
   em:emit.map(x=>x*1.000000000000),specWeight:spec?.specularTexture?-1:(spec?.specularFactor??1),ior:m.extensions?.KHR_materials_ior?.ior??1.5,unlit:!!m.extensions?.KHR_materials_unlit,
   maps:await Promise.all([texture(p.baseColorTexture,'s'),texture(p.metallicRoughnessTexture,'m'),texture(m.normalTexture,'n'),texture(m.occlusionTexture,'a'),texture(m.emissiveTexture,'s')])};};
 const mats=await Promise.all([...(d.materials||[]),{}].map(makeMaterial));if(surfaces?.facade)for(let i=0;i<mats.length;i++)mats[i]=surfaces.facade.material(expectedModelId,mats[i]);if(usedEmissive.size!==localEmissive.length)throw Error('Unmatched actual luminaire source: '+expectedModelId);g.bindVertexArray(null);
 const cache=new Map(),nodes=[];
 function primitive(mi,pi,mt){let key=mi+':'+pi;const v=d.meshes[mi].primitives[pi],mat=mats[v.material??mats.length-1],cacheKey=mat.facadeMetric?key+':'+Array.from(mt).join(','):key;if(cache.has(cacheKey))return cache.get(cacheKey);let a=v.attributes,mode=v.mode??4;
  if(![4,5,6].includes(mode))throw Error('Non-triangle primitive; export renderable meshes only');
  if(v.targets?.length)throw Error('Morph target present; apply static shape before export');
  let ids=['POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','COLOR_0','TANGENT'],at=ids.map(k=>a[k]===undefined?null:attr(a[k]));
  const positions=d.accessors[a.POSITION];let box=positions.min&&positions.max?[positions.min,positions.max]:null;
  if(!box||!at[1]||positions.normalized){const pos=readAccessor(a.POSITION);if(!box||positions.normalized){box=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];for(let i=0;i<pos.length;i++){let j=i%3;box[0][j]=Math.min(box[0][j],pos[i]);box[1][j]=Math.max(box[1][j],pos[i]);}}if(!at[1])at[1]={buf:createBuffer(autoNormals(pos,v.indices===undefined?null:readAccessor(v.indices,false),mode),g.ARRAY_BUFFER),size:3,type:g.FLOAT,norm:false,off:0,stride:0};}
  let seamIndices=null;
  if(mat.facadeMetric){
   if(a.NORMAL===undefined)throw Error('Facade chart requires authored normals: '+mat.label);
   const p=readAccessor(a.POSITION),nor=readAccessor(a.NORMAL),oldIndices=v.indices===undefined?null:readAccessor(v.indices,false);
   let nuv;
   if(mode===4&&oldIndices&&a._YOMI_LIGHT_UV===undefined){
    const chart=seamMetricFacade(p,mt,mat.facadeMetric,oldIndices);nuv=chart.uv;
    if(chart.changed){
     for(let k=0;k<ids.length;k++)if(k!==3&&a[ids[k]]!==undefined){const data=readAccessor(a[ids[k]]),dim=at[k].size,arr=new Float32Array(chart.orig.length*dim);for(let j=0;j<chart.orig.length;j++)arr.set(data.subarray(chart.orig[j]*dim,chart.orig[j]*dim+dim),j*dim);at[k]={buf:createBuffer(arr,g.ARRAY_BUFFER),size:dim,type:g.FLOAT,norm:false,off:0,stride:0,count:chart.orig.length};}
     seamIndices={buf:createBuffer(chart.newIds,g.ELEMENT_ARRAY_BUFFER),size:1,type:g.UNSIGNED_INT,norm:false,off:0,stride:0,count:chart.newIds.length};
    }
   }else nuv=metricFacadeUV(p,nor,mt,nmatrix(mt).n,mat.facadeMetric,oldIndices);
   at[3]={buf:createBuffer(nuv,g.ARRAY_BUFFER),size:2,type:g.FLOAT,norm:false,off:0,stride:0,count:nuv.length/2};
  }
  const ind=seamIndices||(v.indices===undefined?null:attr(v.indices,g.ELEMENT_ARRAY_BUFFER)),n=ind?ind.count:at[0].count;
  let contactUV=null;if(a._YOMI_LIGHT_UV!==undefined){const i=a._YOMI_LIGHT_UV,ac=d.accessors[i];if(ac.type!=='VEC2'||ac.componentType!==5126||ac.normalized||ac.sparse||ac.count!==at[0].count)throw Error('Invalid measured chart UV accessor');const U=readAccessor(i);for(let k=0;k<U.length;k+=2)if(!((U[k]===-1&&U[k+1]===-1)||(Number.isFinite(U[k])&&Number.isFinite(U[k+1])&&U[k]>=0&&U[k]<=1&&U[k+1]>=0&&U[k+1]<=1)))throw Error('Invalid chart UV bounds');contactUV={...attr(i),accessor:i};}
  let out={attrs:at,mat:mats[v.material??mats.length-1],mode,ind,count:n,tri:mode===4?n/3:n-2,box,contactUV,thinSheets:v.extras?.yomichiDielectricSheets||null};
  if(out.mat.thinDielectric){const t=out.mat.thinDielectric,list=out.thinSheets;const registered=glassRegistry?.materials?.find(q=>q.materialName===out.mat.label&&q.meshIndex===mi&&q.primitiveIndex===pi);const count=registered?.tag?.sheetCount??(out.mat.label==='Recess glass'?48:out.mat.label==='Hoshino fixed display / single actual dielectric surface'?4:0);if(!count||t.sheetCount!==count||t.sourceMaterialName!==out.mat.label||t.sourceTopology!=='single-open-plane'||Math.abs(t.sourceAlpha-out.mat.base[3])>1e-7||t.version!==1||t.kind!=='clear-thin-sheet'||out.mat.mode!=='BLEND'||mode!==4||!out.mat.double||!Number.isFinite(t.ior)||t.ior<1.01||t.ior>2.5||!Array.isArray(t.opticalDepth)||t.opticalDepth.length!==3||!t.opticalDepth.every(x=>Number.isFinite(x)&&x>=0&&Math.abs(x-t.opticalDepth[0])<1e-8)||!Array.isArray(list)||list.length*6!==n||list.length!==t.sheetCount)throw Error('Invalid measured thin sheet metadata');for(let j=0;j<list.length;j++){let q=list[j];if(q.firstIndex!==j*6||q.indexCount!==6||!Array.isArray(q.center)||q.center.length!==3||!q.center.every(Number.isFinite)||(registered&&(!Array.isArray(q.bounds)||q.bounds.length!==2||!q.bounds.every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))||q.bounds[0].some((x,i)=>x>q.bounds[1][i]))))throw Error('Invalid thin dielectric sheet ranges');}}
  else if(out.thinSheets)throw Error('Thin glass sheet without material tag');const frozen=out.mat.label!=='Kitahashi | physical rotary grip',occluder=frozen&&out.mat.mode==='OPAQUE',part=frozen&&out.mat.mode!=='BLEND'&&out.tri>=3000;
  let saved=precalc?.primitives?.[key];
  if(saved?.tri!==out.tri)saved=null;
  if(saved){let next=0,valid=Array.isArray(saved.packets)&&Array.isArray(saved.polygons);
   if(valid)for(const p of saved.packets){if(!Number.isInteger(p.count)||p.count<3||p.count%3!==0||p.first!==next||!Array.isArray(p.box)||p.box.length!==2||!p.box.every(v=>v.length===3&&v.every(Number.isFinite))){valid=false;break;}next+=p.count;}
   if(!valid||(next!==0&&next!==out.count)||saved.polygons.some(p=>!(p.length===3||p.length===4)||p.some(v=>v.length!==3||!v.every(Number.isFinite))))saved=null;
  }
  out.prepared=mode===4&&(occluder||part)?(saved||prepareRigidGeometry(readAccessor(a.POSITION),v.indices===undefined?null:readAccessor(v.indices,false),out.tri,occluder,part)):{packets:[],polygons:[]};
  cache.set(cacheKey,out);return out;
 }
 function walk(i,parent){const nd=d.nodes[i],mt=mul(parent,nd.matrix||trs(nd.translation,nd.rotation,nd.scale));if(nd.skin!==undefined)throw Error('Skinned model requires a posed static export');
  if(nd.mesh!==undefined)for(let j=0;j<d.meshes[nd.mesh].primitives.length;j++)nodes.push({geom:primitive(nd.mesh,j,mt),matrix:mt,nodeIndex:i,meshIndex:nd.mesh,primitiveIndex:j});
  for(let c of nd.children||[])walk(c,mt);}
 let s=d.scenes?.[d.scene??0];if(!s)throw Error('glTF has no scene');for(let n of s.nodes||[])walk(n,I());if(!nodes.length)throw Error('No playable mesh in '+modelURL);return {nodes,label:modelURL,textures:textureCache.size,rawBytes:raw.byteLength,transportBytes};
}
