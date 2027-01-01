import {graphicsBudget,assertGraphics,drainGpu} from './gpu-budget.mjs?v=r11';
import {makeDetailCache} from './detail-cache.mjs?v=r11';
// Cold launch: one complete coarse mip chain per material. Native-resolution
// maps are paged into a strictly bounded working set near the player.
export async function prepareGpuSurfaces(g,doc,base){
 const diagnostic=new URL(location.href).searchParams,forceFallback=diagnostic.has('qa')&&diagnostic.has('forceFallback');
 const etc=forceFallback?null:g.getExtension('WEBGL_compressed_texture_etc'),an=g.getExtension('EXT_texture_filter_anisotropic'),anMax=an?Math.min(8,g.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)):1;
 const budget=graphicsBudget(g),edgeCap=budget.edgeCap,cache=makeDetailCache(g,budget),map=new Map(),fallback=new Map();
 let bytes=0,uploadedBytes=0,uploads=0,detailTransfer=0,pageBytes=0;const pages=new Map(),d=doc.textureStorage&&etc?new URL(doc.textureStorage,base):null;
 const sampler=(gl,s)=>{for(const[k,v] of [[gl.TEXTURE_MIN_FILTER,s.minFilter??9987],[gl.TEXTURE_MAG_FILTER,s.magFilter??9729],[gl.TEXTURE_WRAP_S,s.wrapS??10497],[gl.TEXTURE_WRAP_T,s.wrapT??10497]])gl.texParameteri(gl.TEXTURE_2D,k,v);if(an)gl.texParameterf(gl.TEXTURE_2D,an.TEXTURE_MAX_ANISOTROPY_EXT,anMax);};
 const firstFor=(r,cap)=>{const n=r.levels.findIndex(v=>Math.max(v[0],v[1])<=cap);return n<0?r.levels.length-1:n;};
 const format=rec=>rec.mode==='rg'?etc.COMPRESSED_RG11_EAC:rec.mode==='r'?etc.COMPRESSED_R11_EAC:rec.mode==='rgba'?(rec.role==='s'?etc.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:etc.COMPRESSED_RGBA8_ETC2_EAC):rec.role==='s'?etc.COMPRESSED_SRGB8_ETC2:etc.COMPRESSED_RGB8_ETC2;
 if(d){
  if(d.origin!==location.origin)throw Error('Expected locally packaged material pages');
  const r=await fetch(d);if(!r.ok)throw Error('Опись текстур квартала недоступна');const meta=await r.json();if(![1,2].includes(meta.version))throw Error('Неподдерживаемая версия текстур');
  async function pageData(pg,detail=false){
   if(pages.has(pg)){const a=pages.get(pg);pages.delete(pg);pages.set(pg,a);return a;}
   const q=meta.pages[pg],url=new URL(q.url,d);if(url.origin!==location.origin)throw Error('Expected local GPU page');
   const res=await fetch(url);if(!res.ok)throw Error('Недоступна карта материалов: '+q.url);let b=await res.arrayBuffer();if(detail)detailTransfer+=q.transferBytes;else uploadedBytes+=q.transferBytes;
   if(new Uint8Array(b)[0]===31&&new Uint8Array(b)[1]===139)b=await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
   if(b.byteLength!==q.decodedBytes)throw Error('Неполная текстурная страница '+q.url);
   while(pageBytes+b.byteLength>16*1024*1024&&pages.size){const oldest=pages.keys().next().value;pageBytes-=pages.get(oldest).byteLength;pages.delete(oldest);}
   if(b.byteLength<=16*1024*1024){pages.set(pg,b);pageBytes+=b.byteLength;}return b;
  }
  const segments=rec=>rec.segments||[[rec.page,rec.offset,0,rec.levels.length]];
  function segmentLevels(rec,start,end,offset,b,first,consume){
   let p=offset;for(let i=start;i<end;i++){const[w,h,n]=rec.levels[i];if(p+n>b.byteLength)throw Error('Неверный mip-offset');const expected=Math.ceil(w/4)*Math.ceil(h/4)*(['r','rgb'].includes(rec.mode)?8:16);if(n!==expected)throw Error('Неверный размер GPU блока');
    if(i>=first)consume(i-first,w,h,new Uint8Array(b,p,n));p+=n;
   }
  }
  const byPage=meta.pages.map(()=>[]);
  for(const[id,rec]of Object.entries(meta.records)){const first=firstFor(rec,budget.compatible?edgeCap:Math.max(edgeCap,rec.baseEdge||0));for(const[n,off,a,b]of segments(rec))if(b>first)byPage[n].push([id,rec,a,b,off,first]);}
  // Sequential page upload with GPU fence before the next page: bounded
  // inflated data and driver command queue, not all pages resident at once.
  for(let pg=0;pg<byPage.length;pg++){if(!byPage[pg].length)continue;const b=await pageData(pg);
   for(const[id,rec,start,end,offset,first]of byPage[pg]){
    let tex=map.get(id);if(!tex){
     tex=g.createTexture();map.set(id,tex);uploads++;
     const baseEdge=Math.max(...rec.levels[first].slice(0,2)),maxEdge=Math.max(...rec.levels[0].slice(0,2));
     cache.register(tex,{baseEdge,maxEdge,spec:cap=>{
      const f=firstFor(rec,cap),[w,h]=rec.levels[f];if(f>=first)return null;
      return{edge:Math.max(w,h),cost:cache.sizeEstimate(w,h),load:async()=>{const levels=[];
       for(const[n,off,a,b] of segments(rec)){if(b<=f)continue;const buf=await pageData(n,true);segmentLevels(rec,a,b,off,buf,f,(i,w,h,data)=>levels.push({i,w,h,data}));}
       if(levels.length!==rec.levels.length-f||new Set(levels.map(l=>l.i)).size!==levels.length)throw Error('Incomplete mip chain');
       return{upload:gl=>{for(const l of levels)gl.compressedTexImage2D(gl.TEXTURE_2D,l.i,format(rec),l.w,l.h,0,l.data);sampler(gl,rec.sampler);}};
      }};
     }});
    }
    g.bindTexture(g.TEXTURE_2D,tex);segmentLevels(rec,start,end,offset,b,first,(i,w,h,data)=>{g.compressedTexImage2D(g.TEXTURE_2D,i,format(rec),w,h,0,data);bytes+=data.byteLength;});sampler(g,rec.sampler);
   }
   await drainGpu(g,'страница материалов');
  }
  assertGraphics(g,'материалы квартала');
 }
 // The no-ETC engine path loads each image once, and stores only compact
 // source blobs for larger maps. It uses the exact same budget and eviction.
 function registerFallback(baseTex,blob,sourceW,sourceH,isSrgb,s,actualBaseEdge=null){
  const maxEdge=Math.max(sourceW,sourceH),baseEdge=actualBaseEdge??Math.min(maxEdge,edgeCap);cache.register(baseTex,{baseEdge,maxEdge,spec:cap=>{
   const scale=Math.min(1,cap/maxEdge),w=Math.max(1,Math.round(sourceW*scale)),h=Math.max(1,Math.round(sourceH*scale));
   if(Math.max(w,h)<=baseEdge)return null;
   return{edge:Math.max(w,h),cost:cache.sizeEstimate(w,h),load:async()=>{const b=await createImageBitmap(blob,{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none',resizeWidth:w,resizeHeight:h,resizeQuality:'high'});return{upload:gl=>{gl.texImage2D(gl.TEXTURE_2D,0,isSrgb?gl.SRGB8_ALPHA8:gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,b);gl.generateMipmap(gl.TEXTURE_2D);sampler(gl,s);},dispose:()=>b.close()};}};
  }});
 }
 return {get:id=>map.get(id),fallback,edgeCap,registerFallback,want:cache.want,resolve:cache.resolve,step:cache.step,hasPending:cache.hasPending,
  stats:()=>({gpuFormat:d?'ETC2/EAC':'embedded',gpuTextures:uploads,blockBytes:bytes,transferPageBytes:uploadedBytes,maxTextureEdge:edgeCap,softwareTier:budget.software,sharedFallbackTextures:fallback.size,detailPageBytes:detailTransfer,decodedPageCacheBytes:pageBytes,detail:cache.stats()})};
}
