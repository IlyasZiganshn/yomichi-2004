import {graphicsBudget,assertGraphics} from './gpu-budget.mjs?v=r10';
// Native GPU block storage. Source / authoring GLBs keep full original maps;
// GPU textures keep the same width and height, and truly use ~1/8–1/4 the
// memory of RGBA8. Embedded smaller maps are used only without the extension.
export async function prepareGpuSurfaces(g,doc,base){
 const diagnostic=new URL(location.href).searchParams,forceFallback=diagnostic.has('qa')&&diagnostic.has('forceFallback');const etc=forceFallback?null:g.getExtension('WEBGL_compressed_texture_etc'),an=g.getExtension('EXT_texture_filter_anisotropic'),
 anMax=an?Math.min(8,g.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)):1,
 map=new Map(),fallback=new Map();
 const dbg=g.getExtension('WEBGL_debug_renderer_info');const renderer=dbg?g.getParameter(dbg.UNMASKED_RENDERER_WEBGL):'';
 const software=/swiftshader|llvmpipe|software rasterizer/i.test(renderer);const small=software||(navigator.deviceMemory&&navigator.deviceMemory<=4)||matchMedia('(pointer:coarse)').matches;
 const budget=graphicsBudget(g),edgeCap=budget.edgeCap;
 let bytes=0,uploadedBytes=0,uploads=0;const d=doc.textureStorage&&etc?new URL(doc.textureStorage,base):null;
 if(d){
  if(d.origin!==location.origin)throw Error('Expected locally packaged material pages');
  const r=await fetch(d);if(!r.ok)throw Error('Опись текстур квартала недоступна');const meta=await r.json();
  if(![1,2].includes(meta.version))throw Error('Неподдерживаемая версия текстур');const byPage=meta.pages.map(()=>[]);
  for(const [id,rec]of Object.entries(meta.records)){
   let first=rec.levels.findIndex(v=>Math.max(v[0],v[1])<=edgeCap);if(first<0)first=0;
   for(const [n,off,a,b] of (rec.segments||[[rec.page,rec.offset,0,rec.levels.length]]))if(b>first)byPage[n].push([id,rec,a,b,off,first]);
  }
  const indices=meta.pages.map((_,i)=>i).filter(i=>byPage[i].length);
  async function worker(){while(indices.length&&!g.isContextLost()){const pg=indices.shift(),q=meta.pages[pg],url=new URL(q.url,d);if(url.origin!==location.origin)throw Error('Expected local GPU page');const res=await fetch(url);if(!res.ok)throw Error('Недоступна карта материалов: '+q.url);let b=await res.arrayBuffer();uploadedBytes+=q.transferBytes;
   if(new Uint8Array(b)[0]===31&&new Uint8Array(b)[1]===139)b=await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
   if(b.byteLength!==q.decodedBytes)throw Error('Неполная текстурная страница '+q.url);
   for(const[id,rec,start,end,offset,first]of byPage[pg]){
    const internal=rec.mode==='rg'?etc.COMPRESSED_RG11_EAC:rec.mode==='r'?etc.COMPRESSED_R11_EAC:rec.mode==='rgba'?(rec.role==='s'?etc.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:etc.COMPRESSED_RGBA8_ETC2_EAC):rec.role==='s'?etc.COMPRESSED_SRGB8_ETC2:etc.COMPRESSED_RGB8_ETC2;
    let tex=map.get(id);if(!tex){tex=g.createTexture();map.set(id,tex);uploads++;}g.bindTexture(g.TEXTURE_2D,tex);let p=offset;
    for(let i=start;i<end;i++){const[w,h,n]=rec.levels[i];if(p+n>b.byteLength)throw Error('Неверный mip-offset в текстурах');const expected=Math.ceil(w/4)*Math.ceil(h/4)*(['r','rgb'].includes(rec.mode)?8:16);if(n!==expected)throw Error('Неверный размер блока GPU '+id.slice(0,8));if(i>=first){g.compressedTexImage2D(g.TEXTURE_2D,i-first,internal,w,h,0,new Uint8Array(b,p,n));bytes+=n;}p+=n;}
    const s=rec.sampler;for(const [k,v] of [[g.TEXTURE_MIN_FILTER,s.minFilter],[g.TEXTURE_MAG_FILTER,s.magFilter],[g.TEXTURE_WRAP_S,s.wrapS],[g.TEXTURE_WRAP_T,s.wrapT]])g.texParameteri(g.TEXTURE_2D,k,v);
    if(an)g.texParameterf(g.TEXTURE_2D,an.TEXTURE_MAX_ANISOTROPY_EXT,anMax);
   }
  }}
  await Promise.all(Array.from({length:budget.textureWorkers},worker));assertGraphics(g,'материалы квартала');
 }
 return {get:(id)=>map.get(id),fallback,edgeCap,stats:()=>({gpuFormat:d?'ETC2/EAC':'embedded',gpuTextures:uploads,blockBytes:bytes,transferPageBytes:uploadedBytes,maxTextureEdge:edgeCap,softwareTier:software,sharedFallbackTextures:fallback.size})};
}
