import fs from 'node:fs';import path from 'node:path';import {pathToFileURL} from 'node:url';import assert from 'node:assert/strict';
const D=path.resolve(process.argv[2]),p=f=>pathToFileURL(path.join(D,f)).href;
async function expose(file,identifiers){let src=fs.readFileSync(path.join(D,file),'utf8').replace(/(\bfrom\s*['"])(\.\/[^'"]+)(['"])/g,(_,a,f,b)=>a+p(f)+b);src+='\nexport {'+identifiers.join(',')+'};\n';return import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));}
const {probeGLSL,skyGLSL}=await import(p('optical-module.js'));const {roughGLSL}=await import(p('rough-ibl.mjs'));
const {VS,DEPTH,fragment,dynamicShadowGLSL}=await expose('crossing-render.js',['VS','DEPTH','fragment']);
const {unpack,lit,depths}=await expose('render.js',['unpack','lit','depths']);
const importSrc=fs.readFileSync(path.join(D,'imports-render.mjs'),'utf8'),vertexGI=importSrc.includes('const depthVertex='),im=await expose('imports-render.mjs',['vertex','shadow','makeFS',...(vertexGI?['depthVertex']:[])]),I=im.importedShadowGLSL;
const lat=probeGLSL.match(/vec2 yLatlong\(vec3 d\)\{[^}]+\}/)[0];let active=im.makeFS(lat+'\n',skyGLSL,'uniform highp sampler2D yDFG;\n',dynamicShadowGLSL).replace('uniform bool iTownActive;','const bool iTownActive=true;');
const fallback='else{sp=yRoughLight(wp,N,V,nv,max(.32,r),f0);\n  if(r<.32){vec2 ab=texture(yDFG,vec2(nv,r)).rg;vec3 sharp=yReflection(wp,reflect(-V,N),r)*(f0*ab.x+ab.y);sp=mix(sharp,sp,smoothstep(.1,.32,r));}}';
assert(active.includes(fallback));active=active.replace(fallback,'');
const R=await expose('resident-render.mjs',['VS','DEPTH','fs']),H=await expose('photographer-render.mjs',['vsrc','dsrc','fsrc']);
const programs={native:[unpack,lit],nativeDepth:[unpack,depths],imported:[im.vertex,active],importedOpaque:[im.vertex,active.replace('if(dot(clip,vec4(wp,1.))<0.)discard;','').replace('if(alphaThreshold>=0.&&C.a<alphaThreshold)discard;','')],importedDepth:[vertexGI?im.depthVertex:im.vertex,im.shadow],rail:[VS,fragment(probeGLSL,skyGLSL,roughGLSL)],railDepth:[VS,DEPTH],kana:[R.VS,R.fs(dynamicShadowGLSL,I)],kanaDepth:[R.VS,R.DEPTH],hoshino:[H.vsrc,H.fsrc(dynamicShadowGLSL,I)],hoshinoDepth:[H.vsrc,H.dsrc]};
for(const n of ['native','imported','importedOpaque','rail','kana','hoshino'])for(const fn of ['crossingVisibility','residentVisibility','photographerVisibility'])assert(programs[n][1].includes(fn+'('));assert(programs.native[1].includes('yMixedSun'));assert(programs.imported[1].includes('yMixedSun'));assert(programs.hoshino[1].includes('iNearRect'));assert(programs.rail[1].includes('railSunVisibility'));
console.log(JSON.stringify({programs,vertexGI}));
