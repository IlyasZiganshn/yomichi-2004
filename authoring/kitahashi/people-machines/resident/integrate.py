"""Run on the district output AFTER the static Kitahashi pass, before packaging. Idempotent.
Writes four uniquely anchored runtime additions; refuses to replace unknown game code.
"""
from pathlib import Path
import sys,shutil,json
R=Path(__file__).resolve().parent;D=Path(sys.argv[1]).resolve()
def rep(s,a,b):
 if s.count(a)!=1:raise RuntimeError(f'Unexpected integration boundary: {a[:120]} ({s.count(a)})')
 return s.replace(a,b,1)
def read(p):return (D/p).read_text()
def write(p,s):
 p=D/p
 if p.is_symlink():p.unlink()
 p.write_text(s)
for k in ['resident-life.mjs','resident-render.mjs']:shutil.copyfile(R/k,D/k)
shutil.copytree(R/'deliver/imports/residents',D/'imports/residents',dirs_exist_ok=True);(D/'imports/credits').mkdir(exist_ok=True)
for n in ['RESIDENT-CREDITS.txt','resident-provenance.json']:shutil.copyfile(R/n,D/'imports/credits'/n)
c=read('CREDITS.txt')
if 'imports/credits/RESIDENT-CREDITS.txt' not in c:write('CREDITS.txt',c.rstrip()+'\nimports/credits/RESIDENT-CREDITS.txt\n')
s=read('crossing-render.js')
if 'residentSunMatrix' not in s:
 s=rep(s,'uniform int crossingShadowOn;', '''uniform int crossingShadowOn;uniform mat4 residentSunMatrix;uniform int residentShadowOn;
// Rolling stock and animated pedestrian occupy disjoint depth-atlas tiles.
// Existing train precision/resolution is unchanged; pedestrian covers only 2.9 m.
float residentVisibility(vec3 P,vec3 N){
 if(residentShadowOn==0)return 1.;vec3 p=(residentSunMatrix*vec4(P+N*.002,1.)).xyz*.5+.5;
 if(min(min(p.x,p.y),p.z)<.006||max(max(p.x,p.y),p.z)>.994)return 1.;
 vec2 uv=vec2(.8+.2*p.x,.25*p.y),e=1./vec2(crossingSRes*1.25,crossingSRes);float z=p.z-.00038;
 return .25*(texture(crossingSM,vec3(uv+e*vec2(-.75,-.35),z))+texture(crossingSM,vec3(uv+e*vec2(.35,-.75),z))+texture(crossingSM,vec3(uv+e*vec2(.75,.35),z))+texture(crossingSM,vec3(uv+e*vec2(-.35,.75),z)));}''')
 s=rep(s,'if(crossingShadowOn==0)return 1.;','float person=residentVisibility(P,N);if(crossingShadowOn==0)return person;')
 s=rep(s,'||p.z<=0.||p.z>=1.)return 1.;','||p.z<=0.||p.z>=1.)return person;')
 s=rep(s,'p.xy+vec2(x,y)/crossingSRes,p.z-.0005));return s/9.;','(p.xy+vec2(x,y)/crossingSRes)*vec2(.8,1.),p.z-.0005));return person*s/9.;')
 s=rep(s,'g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,N,N);','g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,N+N/4,N);')
 s=rep(s,"function bindShadow(p){","let residentLM=null;function bindShadow(p){flag(p,'residentShadowOn',residentLM?1:0);if(residentLM)mat(p,'residentSunMatrix',residentLM);")
 s=rep(s,'return{renderShadow(s){','''return{residentShadow(matrix,submitPose){residentLM=matrix;g.bindFramebuffer(g.FRAMEBUFFER,sf);g.viewport(N,0,N/4,N/4);g.enable(g.SCISSOR_TEST);g.scissor(N,0,N/4,N/4);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);submitPose();g.disable(g.SCISSOR_TEST);},renderShadow(s){''')
 s=rep(s,"g.clear(g.DEPTH_BUFFER_BIT);st.shadow=submit(dp,I,dynLM,'shadow');","g.enable(g.SCISSOR_TEST);g.scissor(0,0,N,N);g.clear(g.DEPTH_BUFFER_BIT);g.disable(g.SCISSOR_TEST);st.shadow=submit(dp,I,dynLM,'shadow');")
 write('crossing-render.js',s)
s=read('render.js')
if 'createResidentRenderer' not in s:
 s="import {createResidentRenderer} from './resident-render.mjs';\n"+s
 s=rep(s,'let sfDirty=true,', 'const resident=await createResidentRenderer(g,{program,bytes,SUN,WHITE,lm,sm:sh,imports,moving,dyn:dynamicShadowGLSL,imp:importedShadowGLSL});\nlet sfDirty=true,')
 s=rep(s,'moving.renderShadow(c.crossing);','moving.renderShadow(c.crossing);resident.shadow(c.neighbour);')
 s=rep(s,'imports.draw(vM,vP,clip,false,passMirror);','imports.draw(vM,vP,clip,false,passMirror);resident.draw(vM,vP,clip);')
 s=rep(s,'crossing:moving.diagnostics(),','resident:resident.stats(),crossing:moving.diagnostics(),')
 write('render.js',s)
s=read('main.js')
if 'import {residentLife}' not in s:
 s="import {residentLife} from './resident-life.mjs';\n"+s
 s=rep(s,'function collision(x,z){','const neighbour=residentLife();C.neighbour=neighbour.state();\nfunction collision(x,z){if(neighbour.blocks(x,z))return true;')
 s=rep(s,'for(let a of rend.world.actions){','for(let a of [...rend.world.actions,neighbour.action]){')
 s=rep(s,'let a=nearest;if(a.placeId', "let a=nearest;if(a===neighbour.action){toast(neighbour.speak(C,kh.state));return;}if(a.placeId")
 s=rep(s,'focusAction();audio?.updateAudio','C.neighbour=neighbour.step(dt,C,rend.world);focusAction();audio?.updateAudio')
 write('main.js',s)
print('Resident: integrated mesh + rig + 3 motion clips, route, contact, dialogue, atlas and HDR.')
