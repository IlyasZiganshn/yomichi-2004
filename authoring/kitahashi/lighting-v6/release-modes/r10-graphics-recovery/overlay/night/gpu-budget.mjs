// Conservative startup budgets. Same geometry and authored lighting at every tier.
// A lost graphics context cannot reuse any of its old GPU objects.
export const compatible=new URL(location.href).searchParams.get('gpu')==='compat';
const budgets=new WeakMap();
export function graphicsBudget(g){
 if(budgets.has(g))return budgets.get(g);
 const debug=g.getExtension('WEBGL_debug_renderer_info');
 const renderer=debug?String(g.getParameter(debug.UNMASKED_RENDERER_WEBGL)||''):'';
 const software=/swiftshader|llvmpipe|software rasterizer|microsoft basic render/i.test(renderer);
 const small=software||(navigator.deviceMemory>0&&navigator.deviceMemory<=4)||matchMedia('(pointer:coarse)').matches;
 const discrete=/nvidia|geforce|quadro|radeon rx|radeon pro w|intel.*arc [ab]/i.test(renderer)&&!small;
 const edgeCap=compatible||software?384:discrete?2048:640;
 const b={compatible,software,edgeCap,decodeWorkers:compatible?1:discrete?4:2,
  textureWorkers:compatible?1:2,displayPixels:compatible?960*540:discrete?Infinity:1920*1080,
  shadowLimit:compatible?1024:2048,disableMSAA:compatible||software};
 budgets.set(g,b);return b;
}
export function compatibilityURL(href=location.href,on=true){
 const u=new URL(href);if(on)u.searchParams.set('gpu','compat');else u.searchParams.delete('gpu');
 return u.href;
}
export function assertGraphics(g,stage){
 if(g.isContextLost())throw Error('Графический контекст потерян: '+stage);
 const err=g.getError();if(err===g.OUT_OF_MEMORY||err===g.CONTEXT_LOST_WEBGL)throw Error('Недостаточно графической памяти: '+stage);
 if(err!==g.NO_ERROR)throw Error('WebGL '+err+' — '+stage);
}
