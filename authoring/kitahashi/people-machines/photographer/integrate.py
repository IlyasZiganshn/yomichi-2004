"""Install the independently skinned Hoshino on a SEALED v2/v3 district with Kana present. No static/GI edit; one extra tile inside the already allocated train x Kana shadow surface. Existing physical interactions and inventory remain authoritative."""
from pathlib import Path
import json,sys,shutil,hashlib
R=Path(__file__).resolve().parent;D=Path(sys.argv[1]).resolve();E=R/'export';F=D/'imports/residents';F.mkdir(exist_ok=True);C=D/'imports/credits';C.mkdir(exist_ok=True)
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError('Unknown/missing/ambiguous anchor: '+a[:110])
 return s.replace(a,b,1)
def write(p,s):
 if p.is_symlink():p.unlink()
 p.write_text(s)
def patch(f,sig,func):
 p=D/f;s=p.read_text()
 if sig not in s:write(p,func(s))
src=json.loads((E/'hoshino.json').read_text())
for nm,sha in src['sha256'].items():
 assert hashlib.sha256((E/nm).read_bytes()).hexdigest()==sha;shutil.copyfile(E/nm,F/nm)
shutil.copyfile(E/'hoshino.json',C/'HOSHINO-provenance.json')
for nm in ['photographer-life.mjs','photographer-render.mjs']:shutil.copyfile(R/nm,D/nm)
(C/'HOSHINO-CREDITS.txt').write_text('Asian Man by Mint (Mint Modeler). CC0 1.0. Modelled original by publisher, not a scan.\n'+src['source']['page']+'\n'+src['source']['licenseURL']+'\nAll original source triangles and UVs retained; tuned metric scale, texture size, weighted nine-joint rig; original Yomichi character, dialogue and reactive movement.\n')
patch('CREDITS.txt','HOSHINO-CREDITS.txt',lambda s:s.rstrip()+'\nimports/credits/HOSHINO-CREDITS.txt\n')
def dyn(s):
 a='float crossingVisibility(vec3 P,vec3 N){'
 s=replace(s,a,'''uniform mat4 photographerLM;uniform int photographerShadowOn;
float photographerVisibility(vec3 P,vec3 N){
 if(photographerShadowOn==0||max(abs(P.x-6.17),abs(P.z-4.96))>3.40)return 1.;
 vec3 p=(photographerLM*vec4(P+N*.003,1.)).xyz*.5+.5;if(min(min(p.x,p.y),p.z)<.006||max(max(p.x,p.y),p.z)>.994)return 1.;
 vec2 uv=vec2(.8+.2*p.x,.25+.25*p.y),e=1./vec2(crossingSRes*1.25,crossingSRes);float z=p.z-.00048;
 return .25*(texture(crossingSM,vec3(uv+e*vec2(-.67,-.32),z))+texture(crossingSM,vec3(uv+e*vec2(.32,-.67),z))+texture(crossingSM,vec3(uv+e*vec2(.67,.32),z))+texture(crossingSM,vec3(uv+e*vec2(-.32,.67),z)));}\n'''+a)
 s=replace(s,'float person=residentVisibility(P,N);','float person=residentVisibility(P,N)*photographerVisibility(P,N);')
 s=replace(s,"let residentLM=null;function bindShadow(p){","let residentLM=null,photoLM=null;function bindShadow(p){flag(p,'photographerShadowOn',photoLM?1:0);if(photoLM)mat(p,'photographerLM',photoLM);")
 s=replace(s,'return{residentShadow(matrix,submitPose){','''return{photographerShadow(matrix,submitPose){photoLM=matrix;g.bindFramebuffer(g.FRAMEBUFFER,sf);g.viewport(N,N/4,N/4,N/4);g.enable(g.SCISSOR_TEST);g.scissor(N,N/4,N/4,N/4);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);submitPose();g.disable(g.SCISSOR_TEST);},residentShadow(matrix,submitPose){''');return s
patch('crossing-render.js','photographerVisibility',dyn)
def renderer(s):
 s="import {createPhotographer} from './photographer-render.mjs';\n"+s
 a='const resident=await createResidentRenderer(g,{program,bytes,SUN,WHITE,lm,sm:sh,imports,moving,dyn:dynamicShadowGLSL,imp:importedShadowGLSL});'
 # Reuse shader sampler/depth contracts but do not perform simultaneous texture decodes on a low-memory phone.
 s=replace(s,a,a+'\nconst photographer=await createPhotographer(g,{program,bytes,SUN,WHITE,lm,sm:sh,imports,moving,dyn:dynamicShadowGLSL,imp:importedShadowGLSL});')
 s=replace(s,'resident.shadow(c.neighbour);','resident.shadow(c.neighbour);photographer.shadow(c.photographer);');s=replace(s,'resident.draw(vM,vP,clip);','resident.draw(vM,vP,clip);photographer.draw(vM,vP,clip);');s=replace(s,'resident:resident.stats(),','resident:resident.stats(),photographer:photographer.stats(),');return s
patch('render.js','createPhotographer',renderer)
def controller(s):
 s="import {photographerLife} from './photographer-life.mjs';\n"+s
 s=replace(s,'const neighbour=residentLife();',"const photoOwner=photographerLife();C.photographer=photoOwner.state();const neighbour=residentLife();");s=replace(s,'function collision(x,z){','function collision(x,z){if(photoOwner.blocks(x,z))return true;')
 s=replace(s,'let a=nearest;if(machines.use(a))return;',"let a=nearest;if(a.label?.includes('отпечатки'))photoOwner.signal(kh.canArchive?'archive':'pickup');if(machines.use(a))return;");s=replace(s,'C.neighbour=neighbour.step(dt,C,rend.world);','C.neighbour=neighbour.step(dt,C,rend.world);C.photographer=photoOwner.step(dt,C);')
 s=replace(s,"onEvent:e=>audio?.triggerAudio?.(e.kind,nearest?.pos||[C.x,C.y,C.z])","onEvent:e=>{if(e.placeId==='photo'){const k=({'photo-turn':'contact-sheet','receipt':'receipt','hoshino-ask':'conversation'})[e.kind];if(k)photoOwner.signal(k);if(e.kind==='hoshino-ask')return;}audio?.triggerAudio?.(e.kind,nearest?.pos||[C.x,C.y,C.z]);}")
 s=replace(s,"onAction:k=>audio?.triggerAudio?.(k,nearest?.pos||[C.x,C.y,C.z])","onAction:k=>{if(k==='receipt'&&nearest?.label?.includes('отпечатки'))photoOwner.signal('receipt');audio?.triggerAudio?.(k,nearest?.pos||[C.x,C.y,C.z]);}");return s
patch('main.js','photographerLife',controller)
def dialogue(s):
 a="add(L.close,close,stage===2);"
 return replace(s,a,"""if(place==='photo') add(lang==='en'?'Ask Hoshino about the contact sheet':'Спросить Хосино о контактном листе',()=>{emit('hoshino-ask');story.textContent=lang==='en'?(stage===2?'Hoshino: “Keep the paper sleeve. If you want another print, I can find the negative by that number.”':'Hoshino: “Look at the last frame. That narrow awning is Seki’s shop. I promised her a second print.”'):(stage===2?'Хосино: «Конверт не выбрасывай. Если понадобится ещё отпечаток, по номеру я найду негатив».':'Хосино: «Глянь на последний кадр. Узкий козырёк — это лавка Сэки. Я ей обещал второй отпечаток».');});\n   """+a)
patch('audio/street-interactions.js','hoshino-ask',dialogue)
print('Hoshino: existing photo shop + owned source + physical nine-joint skin, interior measured SH/PCF/GGX + allocated empty shadow tile; same E and quest.')
