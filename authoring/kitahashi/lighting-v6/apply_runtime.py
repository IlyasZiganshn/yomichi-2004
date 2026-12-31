#!/usr/bin/env python3
"""Apply V6 runtime only to an isolated staged/cooked build after transport install.
No web fetch, source mutation, or optical cache reuse. Default exact V5 day transport can be
used solely with --diagnostic for renderer comparison. Production requires a native seal
receipt from the matching profile; see finalize instructions.
"""
from pathlib import Path
import argparse,hashlib,json,math,shutil
D=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b,where=''):
 n=s.count(a)
 if n!=1:raise RuntimeError(f'{where}: expected singleton anchor, got {n}: {a[:100]!r}')
 return s.replace(a,b,1)
def change(p,pairs):
 s=p.read_text();
 for a,b in pairs:s=rep(s,a,b,p.name)
 p.write_text(s)
def glsl_num(x):return f'{float(x):.12f}'
def apply(stage,profile,receipt,diagnostic=False,compile_only=False):
 stage,profile=Path(stage),Path(profile); p=json.loads((profile/'lighting-profile.json').read_text());kind=p['kind']
 if p['version']!=1 or kind not in ('day','evening','night') or abs(math.sqrt(sum(x*x for x in p['solarDirection']))-1)>1e-6 or any(not math.isfinite(x) or x<0 for x in p['solarEoverPi']) or p['skyAngularSHA256']!=sha(profile/'sky-angular.bin.gz') or p['skyDisplaySHA256']!=sha(profile/'sky-display.bin.gz'):raise ValueError('invalid source lighting profile')
 if any(sha(stage/f)!=sha(profile/f) for f in ['sky-angular.bin.gz','sky-display.bin.gz','sky-display.json','sky-radiance.json']):raise RuntimeError('stale or mixed optical source sky')
 if compile_only:
  assert not (stage/'index.html').exists() and not (stage/'scene.bin.gz').exists(), 'shader-only package must not be playable'
 elif diagnostic:
  assert kind=='day' and p['radianceScale']==1, 'diagnostic cannot create fake night/evening on old fields'
 else:
  if not receipt:raise RuntimeError('exact native optical receipt required')
  q=json.loads(Path(receipt).read_text())
  # Explicit finalizer receipt from native install stage. It must bind every optical asset byte.
  if q.get('version')!=1 or q.get('profileSHA256')!=sha(profile/'lighting-profile.json') or q.get('status')!='PASS':raise RuntimeError('native optical profile receipt mismatch')
  required=['light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz','probe.bin.gz','probe.json','rough-ibl.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz','dc-ggx.bin.gz','imports/ground-receivers.bin.gz','imports/irradiance.json','imports/district-specular.bin.gz']
  if not all((stage/f).is_file() and q.get('files',{}).get(f)==sha(stage/f) for f in required):raise RuntimeError('stale/incomplete native optical resources')
  doc=json.loads((stage/'imports/placements.json').read_text());assert bool(doc.get('contactAtlas'))==q.get('contactAtlasAccepted',False)
  if doc.get('contactAtlas'):assert all(q['files'].get(f)==sha(stage/f) for f in ['imports/contact-atlas.json','imports/contact-atlas.bin.gz'])
 # copy only profile JSON, sky was already exact before native bake
 if (stage/'lighting-profile.json').resolve()!=(profile/'lighting-profile.json').resolve():shutil.copyfile(profile/'lighting-profile.json',stage/'lighting-profile.json')
 cam=p['camera']; bEV=cam['baseEV'];
 if kind=='day': evLo,evHi,hlo,hhi,nb=-5.,6.,-12.,5.,68
 else: evLo,evHi,hlo,hhi,nb=cam['minEV'],cam['maxEV'],min(cam['histMin'],-17.),12.,128
 evSpan=evHi-evLo;histSpan=hhi-hlo;bn=glsl_num(bEV);lo=glsl_num(evLo);span=glsl_num(evSpan);hl=glsl_num(hlo);hh=glsl_num(hhi);hs=glsl_num(histSpan)
 q={**p,'camera':{'baseEV':bEV,'minEV':evLo,'maxEV':evHi,'histMin':hlo,'histMax':hhi,'bins':nb},'nativeOpticalReceiptSHA256':sha(Path(receipt)) if receipt else None,'diagnosticOnly':diagnostic or compile_only}
 (stage/'lighting-profile.mjs').write_text('// generated from source profile and exact native optical receipt\nexport const PROFILE=Object.freeze('+json.dumps(q,separators=(',',':'))+');\n')
 # Exact astronomical light vector and disk for every renderer. For day preserve V5 hardcoded visual disk approximation exactly.
 diskRGB=[176000.,162300.,132170.] if kind=='day' else [x/(math.sin(p['solarDiskRadiusRad'])**2) for x in p['solarEoverPi']]
 directVec='vec3('+','.join(glsl_num(x) for x in diskRGB)+')'
 change(stage/'render.js',[
 ('import {createPhotographer}',"import {PROFILE} from './lighting-profile.mjs';\nimport {createPhotographer}"),
 ('const SUN=normalize([-.5919413,.7631466,.2592542]),WHITE=[3.791771,3.498066,2.849058];','const SUN=normalize(PROFILE.solarDirection),WHITE=PROFILE.solarEoverPi;'),
 ('vec3 s=ySky(d)+disk*vec3(176000.,162300.,132170.);',f'vec3 s=ySky(d)+disk*{directVec};'),
 ('float autoEV=(m.x+m.y/255.)*11.-5.;',f'float autoEV=(m.x+m.y/255.)*{span}+({lo});'),
 ('exposure*${daylightGain.toFixed(9)}',f'exposure*{glsl_num(2**bEV)}'),
 ("let hdr=!!g.getExtension('EXT_color_buffer_float');", "let hdr=!!g.getExtension('EXT_color_buffer_float');if(PROFILE.kind==='night'&&!hdr)throw Error('Ночной режим требует HDR WebGL2');"),
 ("notify('Загружаем улицу и измеренное освещение…');", "notify('Загружаем улицу и физическое освещение '+PROFILE.kind+'…');"),
 ('return {world:W,draw,frameTiming:', 'return {world:W,draw,lightingProfile:PROFILE,frameTiming:')])
 # Match the meter and diagnostic encoder/decoder to the actual profile units, while exact V5 day range retained.
 change(stage/'optical-module.js',[
 ('const float baseEV=-2.01775643; // log2(1/4.049535482169402)',f'const float baseEV={bn};'),
 ('const float lo=-12.,hi=5.;const int NB=68;',f'const float lo={hl},hi={hh};const int NB={nb};'),
 ('floor((l-lo)*4.),0.,67.',f'floor((l-lo)*{glsl_num(nb/histSpan)}),0.,{glsl_num(nb-1)}'),
 ('lo+(float(b)+.5)*.25',f'lo+(float(b)+.5)*{glsl_num(histSpan/nb)}'),
 ('baseEV-1.25,baseEV+4.5',('baseEV-1.25,baseEV+4.5' if kind=='day' else (lo+',baseEV+4.5'))),
 ('(b.x+b.y/255.)*11.-5.',f'(b.x+b.y/255.)*{span}+({lo})'),
 ('(current+5.)/11.',f'(current-({lo}))/{span}'),
 ('(target+5.)/11.',f'(target-({lo}))/{span}'),
 ('(Math.log2(.24694190)+5)/11',f'(({bn})-({lo}))/{span}'),
 ('(v[0]/255+v[1]/65025)*11-5',f'(v[0]/255+v[1]/65025)*{span}+({lo})'),
 ('ev-Math.log2(.24694190344)',f'ev-({bn})'),('v[2]/255*11-5',f'v[2]/255*{span}+({lo})'),('v[3]/255*17-12',f'v[3]/255*{hs}+({hl})')])
 # Dynamically moving lights on existing train and signal faces retain the same physical units.
 scale=glsl_num(p['radianceScale']);
 if kind=='night':
  change(stage/'resident-render.mjs',[('max(A,vec3(.001))','max(A,vec3(0.))')]);change(stage/'photographer-render.mjs',[('return max(vec3(.00001),','return max(vec3(0.),')]);
  change(stage/'crossing-render.js',[(x,f'{scale}*{x}') for x in ['vec3(2.1,1.76,1.16)','vec3(1.8,.045,.018)','vec3(4.4,.09,.028)','vec3(3.2,.81,.10)']])
 # Source-matched contact charts and true clear sheets. Loader verifies actual cooked GLB bytes.
 change(stage/'imports-gltf.mjs',[
 ('export async function loadGLTF(g,modelURL,surfaces,precalc=null){','export async function loadGLTF(g,modelURL,surfaces,precalc=null,expectedSourceSha256=null,expectedModelId=null,emissiveOverrides=[]){'),
 ('const {d,bin}=split(raw);',"if(expectedSourceSha256&&(!globalThis.crypto?.subtle||Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),v=>v.toString(16).padStart(2,'0')).join('')!==expectedSourceSha256))throw Error('Cooked source GLB hash mismatch: '+modelURL);\n const {d,bin}=split(raw);"),
 ("label:m.name||'material',mode:","label:m.name||'material',thinDielectric:m.extras?.yomichiDielectric||null,mode:"),
 ('const makeMaterial=async m=>{let p=m.pbrMetallicRoughness||{};', """const localEmissive=emissiveOverrides.filter(e=>e.modelId===expectedModelId),usedEmissive=new Set();
 const makeMaterial=async m=>{let p=m.pbrMetallicRoughness||{};let rawEmission=m.emissiveFactor||[0,0,0],oldStrength=m.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1,emit=rawEmission.map(x=>x*oldStrength);let e=localEmissive.find(x=>x.materialName===m.name);
  if(e){if(usedEmissive.has(e.materialName)||e.originalEmissiveStrength!==oldStrength||!rawEmission.every((x,i)=>x===e.originalEmissiveFactor[i])||!Array.isArray(e.emissionRGB)||e.emissionRGB.length!==3||!e.emissionRGB.every(x=>Number.isFinite(x)&&x>=0))throw Error('Actual luminaire source material mismatch: '+expectedModelId+'/'+m.name);usedEmissive.add(e.materialName);emit=e.emissionRGB;}"""),
 ('em:(m.emissiveFactor||[0,0,0]).map(x=>x*(m.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1))',f'em:emit.map(x=>x*{scale})'),
 ('const mats=await Promise.all([...(d.materials||[]),{}].map(makeMaterial));g.bindVertexArray(null);',"const mats=await Promise.all([...(d.materials||[]),{}].map(makeMaterial));if(usedEmissive.size!==localEmissive.length)throw Error('Unmatched actual luminaire source: '+expectedModelId);g.bindVertexArray(null);"),
 ('let out={attrs:at,mat:mats[v.material??mats.length-1],mode,ind,count:n,tri:mode===4?n/3:n-2,box};', '''let contactUV=null;if(a._YOMI_LIGHT_UV!==undefined){const i=a._YOMI_LIGHT_UV,ac=d.accessors[i];if(ac.type!=='VEC2'||ac.componentType!==5126||ac.normalized||ac.sparse||ac.count!==at[0].count)throw Error('Invalid measured chart UV accessor');const U=readAccessor(i);for(let k=0;k<U.length;k+=2)if(!((U[k]===-1&&U[k+1]===-1)||(Number.isFinite(U[k])&&Number.isFinite(U[k+1])&&U[k]>=0&&U[k]<=1&&U[k+1]>=0&&U[k+1]<=1)))throw Error('Invalid chart UV bounds');contactUV={...attr(i),accessor:i};}
  let out={attrs:at,mat:mats[v.material??mats.length-1],mode,ind,count:n,tri:mode===4?n/3:n-2,box,contactUV,thinSheets:v.extras?.yomichiDielectricSheets||null};
  if(out.mat.thinDielectric){const t=out.mat.thinDielectric,list=out.thinSheets;if(!['Hoshino fixed display / single actual dielectric surface','Recess glass'].includes(out.mat.label)||t.sheetCount!==(out.mat.label==='Recess glass'?48:4)||t.sourceMaterialName!==out.mat.label||t.sourceTopology!=='single-open-plane'||Math.abs(t.sourceAlpha-out.mat.base[3])>1e-7||t.version!==1||t.kind!=='clear-thin-sheet'||out.mat.mode!=='BLEND'||mode!==4||!out.mat.double||!Number.isFinite(t.ior)||t.ior<1.01||t.ior>2.5||!Array.isArray(t.opticalDepth)||t.opticalDepth.length!==3||!t.opticalDepth.every(x=>Number.isFinite(x)&&x>=0&&Math.abs(x-t.opticalDepth[0])<1e-8)||!Array.isArray(list)||list.length*6!==n||list.length!==t.sheetCount)throw Error('Invalid measured thin sheet metadata');for(let j=0;j<list.length;j++){let q=list[j];if(q.firstIndex!==j*6||q.indexCount!==6||!Array.isArray(q.center)||q.center.length!==3||!q.center.every(Number.isFinite))throw Error('Invalid thin dielectric sheet ranges');}}
  else if(out.thinSheets)throw Error('Thin glass sheet without material tag');''')])
 for f in ['contact-atlas.mjs','thin-dielectric.mjs']:shutil.copyfile(D/f,stage/f)
 s=(stage/'imports-render.mjs').read_text();s=rep(s,"import {loadVertexGI} from './vertex-gi.mjs';","import {PROFILE} from './lighting-profile.mjs';\nimport {loadContactAtlas} from './contact-atlas.mjs';\nimport {thinRT,dielectricGLSL} from './thin-dielectric.mjs';")
 a=s.index('const vertex=depthVertex.replace');b=s.index('const sampling=',a)
 s=s[:a]+'''const vertex=depthVertex.replace('layout(location=13)in vec4 pr;','layout(location=13)in vec4 pr;layout(location=14)in vec2 chartUV;layout(location=15)in float chartEnabled;')
 .replace('out vec3 wp,wn;out vec4 wt,col;out vec2 uv0,uv1;flat out vec4 field;',`out vec3 wp,wn;out vec4 wt,col;out vec2 uv0,uv1;flat out vec4 field;out vec2 iChartUV;flat out float iChartEnabled;`)
 .replace('gl_Position=vM*p;',`iChartUV=chartUV;iChartEnabled=chartEnabled;gl_Position=vM*p;`);
'''+s[b:]
 s=rep(s,"const shadow=head+sampling+`uniform float thinLevel;void main(){if((alphaThreshold>=0.||thinLevel>0.)&&baseColour().a<max(alphaThreshold,thinLevel))discard;}`;",'''const shadow=head+sampling+dielectricGLSL+`uniform float thinLevel,iThinIOR,iThinTau;uniform vec3 sunDir;void main(){float a=baseColour().a;if(iThinIOR>1.)a=1.-iThinRT(dot(normalize(wn),sunDir),iThinIOR,iThinTau).y;if((alphaThreshold>=0.||thinLevel>0.)&&a<max(alphaThreshold,thinLevel))discard;}`;''')
 s=rep(s,"townGLSL+mixedSunGLSL('mixedSunAtlas',true)+`", "townGLSL+mixedSunGLSL('mixedSunAtlas',true)+dielectricGLSL+`")
 s=rep(s,'in vec4 giFront,giBack;uniform mat4 oldLM;', 'in vec2 iChartUV;flat in float iChartEnabled;uniform highp sampler2DArray iContactAtlas;uniform float iThinIOR,iThinTau;uniform int iThinPass,iContactOn;uniform mat4 oldLM;')
 s=rep(s,'float Vis=.5/max(.0001,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));','float Vis=.5/max(.00001,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));')
 s=rep(s,'outColour=vec4(C.rgb,alphaBlend==0?1.:C.a);',f'outColour=vec4(C.rgb*{scale},alphaBlend==0?1.:C.a);')
 # true sheet transport branch after actual matched visibility and spatial probe weights are available
 a=' vec2 nUV=yLatlong(N);vec3 E='
 s=rep(s,a,''' if(iThinPass!=0){vec2 rt=iThinRT(dot(Ng,V),iThinIOR,iThinTau);if(iThinPass==1){outColour=vec4(vec3(rt.y),0.);return;}
  vec2 ab=texture(yDFG,vec2(nv,r)).rg;vec3 reflected=iSpec(ids,weights,wp,reflect(-V,N),r)*(rt.x*clamp(ab.x+ab.y,0.,1.));
  float rr=iThinRT(vh,iThinIOR,iThinTau).x;vec3 directR=sunRGB*nl*sh*(3.141593*D*Vis*rr);
  outColour=vec4(max(vec3(0.),reflected+directR),0.);return;}
 vec2 nUV=yLatlong(N);vec3 E=''')
 a='''vec4 baked=gl_FrontFacing?giFront:giBack;float measured=smoothstep(.55,.999,baked.a);
 if(measured>.00001)E=mix(E,max(vec3(0.),baked.rgb/max(.001,baked.a)),measured);'''
 s=rep(s,a,'''vec4 baked=vec4(0.);if(iContactOn!=0&&iChartEnabled>.5&&all(greaterThanEqual(iChartUV,vec2(0.))))baked=texture(iContactAtlas,vec3(iChartUV,gl_FrontFacing?0.:1.));
 // The measured field uses the actual authored smooth normal; reject extreme mapped normal deviation.
 baked*=smoothstep(.5,.8660254,dot(N,Ng));float measured=clamp(baked.a,0.,1.);E=E*(1.-measured)+baked.rgb;''')
 s=rep(s,'vec3 indirect=(ambient+sp)*ao;if(measured>.00001)indirect=ambient*mix(ao,1.,measured)+sp*ao;', 'vec3 measuredDiffuse=C.rgb*(1.-f0)*(1.-metal)*baked.rgb;vec3 indirect=(ambient-measuredDiffuse+sp)*ao+measuredDiffuse;')
 s=rep(s,'precalc&&precalc[row.id]?.sha256===row.sourceSha256?precalc[row.id]:null)', 'precalc&&precalc[row.id]?.sha256===row.sourceSha256?precalc[row.id]:null,row.sourceSha256||null,row.id,PROFILE.emissiveOverrides||[])')
 s=rep(s,"const [doc,irr]=await Promise.all([json(base),json(new URL('./irradiance.json',base))]);","const [doc,irr]=await Promise.all([json(base),json(new URL('./irradiance.json',base))]);const emKeys=new Set();for(const e of PROFILE.emissiveOverrides||[]){let k=e.modelId+'|'+e.materialName;if(emKeys.has(k)||!doc.models.some(m=>m.id===e.modelId))throw Error('Invalid optical luminaire registry '+k);emKeys.add(k);}")
 s=rep(s,'vertexGI=await loadVertexGI(g,doc,irr,base)','vertexGI=await loadContactAtlas(g,doc,irr,base)')
 s=rep(s,"const flags=new URL(location.href).searchParams,exactBaseline=","const flags=new URL(location.href).searchParams,thinReference=flags.get('qa')==='1'&&flags.has('thinGlassReference'),contactReference=flags.get('qa')==='1'&&flags.has('noContactAtlas'),exactBaseline=")
 s=rep(s,'town.bind(U);vertexGI.bind(U);bindShadow(pr);',"town.bind(U);vertexGI.bind(U);g.uniform1i(U('iContactOn'),contactReference?0:1);bindShadow(pr);")
 s=rep(s,'g.enableVertexAttribArray(14);g.vertexAttribPointer(14,1,g.FLOAT,false,120,116);g.vertexAttribDivisor(14,1);', '''g.enableVertexAttribArray(15);g.vertexAttribPointer(15,1,g.FLOAT,false,120,116);g.vertexAttribDivisor(15,1);
  if(geom.contactUV){let a=geom.contactUV;g.bindBuffer(g.ARRAY_BUFFER,a.buf);g.enableVertexAttribArray(14);g.vertexAttribPointer(14,2,a.type,a.norm,a.stride,a.off);}else g.disableVertexAttribArray(14);''')
 s=rep(s,'b.restoreDefault=()=>{if(!geom.attrs[2])','b.restoreDefault=()=>{if(!geom.contactUV)g.vertexAttrib2f(14,-1,-1);if(!geom.attrs[2])')
 s=rep(s,"g.uniform4fv(U('baseFactor'),m.base);", "g.uniform4fv(U('baseFactor'),m.base);g.uniform1f(U('iThinIOR'),m.thinDielectric?.ior||0);g.uniform1f(U('iThinTau'),m.thinDielectric?.opticalDepth[0]||0);g.uniform3fv(U('sunDir'),SUN);")
 s=rep(s,"let row={data:new Float32Array(","let row={matrix:m,data:new Float32Array(")
 s=rep(s,"if(blend){const list=[];for(let [b,rows]of ordered)for(let r of rows)list.push([b,[r],null,(r.center[0]-eye[0])**2+(r.center[1]-eye[1])**2+(r.center[2]-eye[2])**2]);ordered=list.sort((a,b)=>b[3]-a[3]);}",'''if(blend){const list=[];let dist=c=>(c[0]-eye[0])**2+(c[1]-eye[1])**2+(c[2]-eye[2])**2;for(let [b,rows]of ordered)for(let r of rows){if(b.geom.thinSheets&&!thinReference){for(const q of b.geom.thinSheets){let c=transform(r.matrix,q.center);list.push([b,[r],{count:q.indexCount,ranges:[{first:q.firstIndex,count:q.indexCount}]},dist(c)]);}}else list.push([b,[r],null,dist(r.center)]);}ordered=list.sort((a,b)=>b[3]-a[3]);}''')
 s=rep(s,"let n=issue(b,rows,mirror,sub);\n   if(!mirror){lastTris",'''let n;if(blend&&b.geom.mat.thinDielectric&&!thinReference){
    // Far-to-near per sheet, transmission first then reflected radiance. Alpha channel untouched.
    g.uniform1i(U('iThinPass'),1);g.blendFuncSeparate(g.ZERO,g.SRC_COLOR,g.ZERO,g.ONE);n=issue(b,rows,mirror,sub);
    g.uniform1i(U('iThinPass'),2);g.blendFuncSeparate(g.ONE,g.ONE,g.ZERO,g.ONE);issue(b,rows,mirror,sub);
    g.uniform1i(U('iThinPass'),0);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);
   }else{g.uniform1i(U('iThinPass'),0);n=issue(b,rows,mirror,sub);}
   if(!mirror){lastTris''')
 # Bind optional exact physical disk softening mode. Diagnostic hard baseline uses old shader PCF.
 s=rep(s,"'iTexel','iHasThin'].map", "'iTexel','iHasThin','iSoftDisk'].map")
 s=rep(s,"g.uniform1i(l[7],thin.length>0?1:0);}","g.uniform1i(l[7],thin.length>0?1:0);g.uniform1i(l[8],flags.has('hardShadowReference')?0:1);}")
 s=rep(s,'surfaceIrradiance:vertexGI.stats()','contactAtlas:vertexGI.stats(),diagnosticContactOff:contactReference,diagnosticThinReference:thinReference')
 (stage/'imports-render.mjs').write_text(s)
 c=(stage/'cascade-shadow.mjs').read_text();c=rep(c,'uniform int iHasThin;','uniform int iHasThin,iSoftDisk;');c=rep(c,'float importedVisibility(vec3 wp,vec3 n){',(D/'soft-shadow.glsl').read_text()+'\nfloat importedVisibility(vec3 wp,vec3 n){');c=rep(c,'nearSun=iPCF(p,px,py,iNearRect,iTexel.x);','nearSun=iSoftPCF(p,px,py,iNearRect,iTexel.x,iLM);');c=rep(c,'farSun=iPCF(f,fx,fy,iFarRect,iTexel.y);','farSun=iSoftPCF(f,fx,fy,iFarRect,iTexel.y,iFarLM);');(stage/'cascade-shadow.mjs').write_text(c)
 # Strict exact source info and visual test hooks. Production final visibility index regenerated later.
 files=['render.js','optical-module.js','imports-gltf.mjs','imports-render.mjs','contact-atlas.mjs','thin-dielectric.mjs','cascade-shadow.mjs','lighting-profile.json','lighting-profile.mjs']+(['crossing-render.js','resident-render.mjs','photographer-render.mjs'] if kind=='night' else [])
 print(json.dumps({'status':'SOURCE_PATCHED','kind':kind,'diagnosticOnly':diagnostic,'profileSHA256':sha(stage/'lighting-profile.json'),'files':{f:sha(stage/f) for f in files}},indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('stage',type=Path);a.add_argument('profile',type=Path);a.add_argument('--native-receipt',type=Path);a.add_argument('--diagnostic',action='store_true');a.add_argument('--compile-only',action='store_true');q=a.parse_args();apply(q.stage,q.profile,q.native_receipt,q.diagnostic,q.compile_only)
