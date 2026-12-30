import fs from'fs';import path from'path';import assert from'node:assert/strict';import{pathToFileURL}from'url';
import{shadowAtlasLayout,PLAYABLE_SHADOW_RECEIVERS,cascadeShadowGLSL}from'./cascade-shadow.mjs';
import{mixedSunGLSL}from'./mixed-sun.mjs';
const root=path.resolve(process.argv[2]);
const src=fs.readFileSync(root+'/imports-render.mjs','utf8');
const imp=async name=>import(pathToFileURL(root+'/'+name));
const {probeGLSL,skyGLSL}=await imp('optical-module.js'),{roughGLSL}=await imp('rough-ibl.mjs'),{townGLSL}=await imp('town-field.mjs'),{dynamicShadowGLSL}=await imp('crossing-render.js'),{importedShadowGLSL}=await imp('imports-render.mjs');
const item=(a,b)=>src.slice(src.indexOf(a),src.indexOf(b,src.indexOf(a)));
const code=src.slice(src.indexOf('const head='),src.indexOf('\n',src.indexOf('const head=')))+item("const sampling=","const shadow=")+item("function makeFS(","const slots=");
const make=Function('importedShadowGLSL','townGLSL','mixedSunGLSL',code+';return makeFS;')(importedShadowGLSL,townGLSL,mixedSunGLSL);
const full=make(probeGLSL,skyGLSL,roughGLSL,dynamicShadowGLSL);
const lat=probeGLSL.match(/vec2 yLatlong\(vec3 d\)\{[^}]+\}/)?.[0];assert(lat);
let active=make(lat+'\n',skyGLSL,'uniform highp sampler2D yDFG;\n',dynamicShadowGLSL).replace('uniform bool iTownActive;','const bool iTownActive=true;');
const fallback='else{sp=yRoughLight(wp,N,V,nv,max(.32,r),f0);\n  if(r<.32){vec2 ab=texture(yDFG,vec2(nv,r)).rg;vec3 sharp=yReflection(wp,reflect(-V,N),r)*(f0*ab.x+ab.y);sp=mix(sharp,sp,smoothstep(.1,.32,r));}}';
assert(active.includes(fallback));active=active.replace(fallback,'');
assert(!active.includes('yRoughLight('));assert(!active.includes('yReflection('));assert(!active.includes('sampler2DArray yProbe'));assert(!active.includes('sampler2DArray yRough'));
assert(active.includes('vec2 yLatlong'));assert(active.includes('iSpec('));
function samplers(s){const a=[];for(const m of s.matchAll(/uniform\s+(?:highp\s+)?[iu]?sampler\w+\s+([^;]+);/g))a.push(...m[1].split(',').map(v=>v.trim()));return a;}
const all=samplers(full),mixed=samplers(active+(active.includes('uniform highp sampler2DArray mixedSunAtlas;')?'':mixedSunGLSL('mixedSunAtlas',true)));
assert(all.length<=(src.includes("mixedSunGLSL('mixedSunAtlas',true)")?17:16));assert(mixed.length<=16);assert.equal(mixed.filter(v=>v==='mixedSunAtlas').length,1);
const render=fs.readFileSync(root+'/render.js','utf8'),section=(a,b)=>render.slice(render.indexOf(a),render.indexOf(b,render.indexOf(a)));
const {roadGLSL}=await imp('day-road.mjs'),{planarGLSL}=await imp('planars.mjs');
const nativeCode=section('const material=','const depths=')+section('const lit=','const full=');
const nativeLit=Function('II','roadGLSL','probeGLSL','roughGLSL','skyGLSL','planarGLSL','dynamicShadowGLSL','importedShadowGLSL','mixedSunGLSL',nativeCode+';return lit;')('#version 300 es\n',roadGLSL,probeGLSL,roughGLSL,skyGLSL,planarGLSL,dynamicShadowGLSL,importedShadowGLSL,mixedSunGLSL);
const nativeNames=samplers(nativeLit);assert.equal(nativeNames.length,16);
assert(!mixedSunGLSL('yGroundSun').includes('uniform highp sampler'));
assert.equal(samplers(cascadeShadowGLSL).length,1);
for(const cap of [2048,2560,3072,8192]){
 const atlas=shadowAtlasLayout(cap),tiles=[atlas.near,atlas.far,...atlas.thin];assert(atlas.width<=cap&&atlas.height<=cap);
 for(let i=0;i<tiles.length;i++){let [x,y,w,h]=tiles[i];assert(x>=0&&y>=0&&x+w<=atlas.width&&y+h<=atlas.height);
  for(let j=i+1;j<tiles.length;j++){let [X,Y,W,H]=tiles[j];assert(x+w<=X||X+W<=x||y+h<=Y||Y+H<=y);}}
}
const world=JSON.parse(fs.readFileSync(root+'/world.json'));assert(world.walkLoop.every(p=>p[0]>=PLAYABLE_SHADOW_RECEIVERS[0][0]&&p[0]<=PLAYABLE_SHADOW_RECEIVERS[1][0]&&p[1]>=PLAYABLE_SHADOW_RECEIVERS[0][2]&&p[1]<=PLAYABLE_SHADOW_RECEIVERS[1][2]));
assert(world.extraWalk.every(([x,z,r])=>x-r>=PLAYABLE_SHADOW_RECEIVERS[0][0]&&x+r<=PLAYABLE_SHADOW_RECEIVERS[1][0]&&z-r>=PLAYABLE_SHADOW_RECEIVERS[0][2]&&z+r<=PLAYABLE_SHADOW_RECEIVERS[1][2]));
let maxHeightErr=0;for(let i=0;i<10001;i++){let h=-.30+i/10000*1.1,v=1+Math.round(254*(h+.3)/1.1),decoded=-.30+(v-1)/254*1.1;maxHeightErr=Math.max(maxHeightErr,Math.abs(h-decoded));}assert(maxHeightErr<.003);
console.log(JSON.stringify({pass:true,fallbackSamplers:all.length,nativeSamplers:nativeNames.length,activeMixedSamplers:mixed.length,activeNames:mixed,textureLayouts:[2048,3072],maxHeightErr},null,2));
