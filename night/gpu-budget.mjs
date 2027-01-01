// Resource budgets protect the ordinary startup; the same complete scene and
// authored lighting stay loaded. Higher mip chains are streamed near the player.
const params=new URL(location.href).searchParams;
export const compatible=params.get('gpu')==='compat';
let budgets=new WeakMap(),losses=0;
// Context restoration invalidates all old objects. A repeated loss tightens
// only the optional detail working set, not the core world or lighting.
export function noteContextLoss(){losses++;budgets=new WeakMap();}
export function graphicsBudget(g){
 if(budgets.has(g))return budgets.get(g);
 const debug=g.getExtension('WEBGL_debug_renderer_info'),renderer=debug?String(g.getParameter(debug.UNMASKED_RENDERER_WEBGL)||''):'';
 const software=/swiftshader|llvmpipe|software rasterizer|microsoft basic render/i.test(renderer);
 const small=software||(navigator.deviceMemory>0&&navigator.deviceMemory<=4)||matchMedia('(pointer:coarse)').matches;
 const discrete=/nvidia|geforce|quadro|radeon rx|radeon pro w|intel.*arc [ab]/i.test(renderer)&&!small,streamTest=params.has('qa')&&params.has('streamTest');
 const detailEdge=compatible||software&&!streamTest?384:discrete?2048:streamTest?1024:small?640:1024;
 const detailBudget=compatible||software&&!streamTest?0:Math.floor((discrete?192:streamTest?64:small?32:64)*Math.pow(.5,Math.min(losses,2)))*1024*1024;
 const b={compatible,software,edgeCap:384,detailEdge,detailBudget,decodeWorkers:compatible?1:2,textureWorkers:1,
  displayPixels:compatible?960*540:discrete?2560*1440:1920*1080,shadowLimit:compatible?1024:2048,disableMSAA:compatible||software};
 budgets.set(g,b);return b;
}
export function compatibilityURL(href=location.href,on=true){const u=new URL(href);if(on)u.searchParams.set('gpu','compat');else u.searchParams.delete('gpu');return u.href;}
export function assertGraphics(g,stage){
 if(g.isContextLost())throw Error('Графический контекст потерян: '+stage);
 const err=g.getError();if(err===g.OUT_OF_MEMORY||err===g.CONTEXT_LOST_WEBGL)throw Error('Недостаточно графической памяти: '+stage);
 if(err!==g.NO_ERROR)throw Error('WebGL '+err+' — '+stage);
}
// Explicit nonblocking completion of bounded batches during startup. The wait
// yields to browser events and does not ask the GPU to finish an unbounded queue.
export async function drainGpu(g,stage){
 assertGraphics(g,stage);const sync=g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0);if(!sync)throw Error('WebGL fence: '+stage);g.flush();
 const start=performance.now();
 try{for(;;){if(g.isContextLost())throw Error('Графический контекст потерян: '+stage);const s=g.clientWaitSync(sync,0,0);
  if(s===g.ALREADY_SIGNALED||s===g.CONDITION_SATISFIED)break;
  if(s===g.WAIT_FAILED||performance.now()-start>45000)throw Error('WebGL не завершил этап: '+stage);
  await new Promise(r=>setTimeout(r,4));
 }}finally{g.deleteSync(sync);}
 assertGraphics(g,stage);
}
