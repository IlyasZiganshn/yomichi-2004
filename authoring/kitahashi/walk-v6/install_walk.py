"""Idempotence is intentional via single known anchors: apply once to isolated cooked V5/V6.
No edits to source V5. Install after UI + optical/runtime installers, before manifest sealing.
"""
from pathlib import Path
import argparse,json,shutil,re
p=argparse.ArgumentParser();p.add_argument('runtime',type=Path);a=p.parse_args();d=a.runtime.resolve();assert d.name not in {'v5-playable','v5-source'},'Do not edit frozen V5'
def edit(name,fn):
 f=d/name;s=f.read_text();n=fn(s);assert n!=s,name;f.write_text(n)
def one(s,x,y):
 assert s.count(x)==1,(x[:100],s.count(x));return s.replace(x,y)
def main(s):
 s=one(s,"import {photographerLife} from './photographer-life.mjs';\n","")
 s=one(s,"import {residentLife} from './resident-life.mjs';\n","")
 s="import {createWalkMotion} from './walk-motion.mjs';\n"+s
 s=one(s,"const photoOwner=photographerLife();C.photographer=photoOwner.state();const neighbour=residentLife();C.neighbour=neighbour.state();","const walkMotion=createWalkMotion();")
 s=one(s,"if(photoOwner.blocks(x,z))return true;if(neighbour.blocks(x,z))return true;","")
 s=one(s,"[...rend.world.actions,neighbour.action,...machines.actions]","[...rend.world.actions,...machines.actions]")
 s=one(s,"if(k==='receipt'&&nearest?.label?.includes('отпечатки'))photoOwner.signal('receipt');","")
 s=one(s,"if(a.label?.includes('отпечатки'))photoOwner.signal(kh.canArchive?'archive':'pickup');","")
 s=one(s,"if(a===neighbour.action){toast(neighbour.speak(C,kh.state));return;}","")
 s=one(s,"C.neighbour=neighbour.step(dt,C,rend.world);C.photographer=photoOwner.step(dt,C);","")
 s=one(s,"if(e.placeId==='photo'){const k=({'photo-turn':'contact-sheet','receipt':'receipt','hoshino-ask':'conversation'})[e.kind];if(k)photoOwner.signal(k);if(e.kind==='hoshino-ask')return;}","")
 # Independent visual motion. C.y remains physical eye, not camera bob.
 s=one(s,"step+=dist;C.y+=( (lo?1.04:1.605)+Math.sin(step*7.3)*Math.min(1,dist/(dt||1))*.011-C.y)*(1-Math.exp(-12*dt));","C.y+=((lo?1.04:1.605)-C.y)*(1-Math.exp(-12*dt));walkMotion.advance(dist,dt,{enabled:headBob,crouched:lo,running:v>2.5});")
 s=one(s,"const rendered=rend.draw(C,t/1000,ocularDt);","const rendered=rend.draw(walkMotion.view(C,collision),t/1000,ocularDt);")
 s=one(s,"const arrival=$('arrival');","const motionPref=matchMedia('(prefers-reduced-motion: reduce)');let headBob=typeof saved.headBob==='boolean'?saved.headBob:!motionPref.matches;const arrival=$('arrival');")
 s=one(s,"scale:C.scale,audio:$('audio').checked","scale:C.scale,audio:$('audio').checked,headBob")
 s=one(s,"$('fov').oninput=e=>","const bobCheckbox=$('headbob');if(bobCheckbox){bobCheckbox.checked=headBob;bobCheckbox.onchange=e=>{headBob=e.target.checked;if(!headBob)walkMotion.reset();save()};}motionPref.addEventListener?.('change',e=>{if(typeof pref().headBob!=='boolean'){headBob=!e.matches;if(bobCheckbox)bobCheckbox.checked=headBob;if(!headBob)walkMotion.reset();}});\n$('fov').oninput=e=>")
 s=one(s,"ever=true;arrival.disabled=true;playing=true;last=0;","ever=true;arrival.disabled=true;playing=true;last=0;walkMotion.reset();")
 s=one(s,"playing,renderer:rend.diagnostics()","playing,headMotion:walkMotion.state(),renderer:rend.diagnostics()")
 assert 'photoOwner'not in s and 'neighbour.'not in s
 return s
def render(s):
 s=one(s,"import {createPhotographer} from './photographer-render.mjs';\n","")
 s=one(s,"import {createResidentRenderer} from './resident-render.mjs';\n","")
 s,n=re.subn(r'^const (?:resident|photographer)=await create(?:ResidentRenderer|Photographer)\([^\n]*\);\n','',s,flags=re.M);assert n==2,n
 s=one(s,"resident.shadow(c.neighbour);photographer.shadow(c.photographer);","")
 s=one(s,"resident.draw(vM,vP,clip);photographer.draw(vM,vP,clip,cullM);","")
 s=one(s,"resident:resident.stats(),photographer:photographer.stats(),","people:{active:0},")
 return s
def story(s):
 replacements={
 'Покажи конверт хозяйке старой лавки на улице Кита-хаси.':'Сверь конверт со старой витриной на улице Кита-хаси.',
 'Хозяйка поставила копию под стекло рядом с кассой. На твоём конверте остался фиолетовый оттиск «北橋». У Хосино теперь можно получить ещё один отпечаток для себя.':'Копия под стеклом рядом с кассой. На твоём конверте остался фиолетовый оттиск «北橋». В фотоателье есть ещё один отпечаток на память.',
 'Ты прикладываешь снимок к стеклу. Вот выщербленный край доски. Вот ладонь у занавески. Хозяйка кивает: «Это мой отец, ещё до того, как заменили раму».':'Ты прикладываешь снимок к стеклу. Вот выщербленный край доски, вот старая деревянная рама. Рядом лежит штемпель и место для бумажной копии.',
 'Оставить хозяйке дубликат':'Оставить дубликат у прилавка',
 'Хозяйка откладывает книгу счетов.':'Рядом раскрыта книга счетов.',
 'У кассы остался прямоугольный след от рамки. «Хосино проявлял ту плёнку. Если идёшь к его фотоателье на старой улице, спроси про конверт № 18».':'У кассы остался прямоугольный след от рамки. На бумажной записке: «Фотоателье на старой улице, конверт № 18».',
 'После короткого гудка слышно, как на другом конце откладывают ножницы. «Да, конверт восемнадцать у нас. Старая улица, зелёная вывеска у поворота. Сегодня открыто».':'Слышна запись автоответчика фотоателье: «Старая улица, зелёная вывеска у поворота. Отпечатки в конвертах на стойке».',
 'Хосино замечает фиолетовый штамп. Он достаёт из сушилки ещё один отпечаток и ставит на обороте сегодняшнюю дату.':'На полке лежит дополнительный отпечаток с сегодняшней датой. На бумажной табличке: «На память».',
 'Никто не отвечает. Проверь местный номер на карточке.':'Линия занята. Проверь номер на карточке.'
 }
 for x,y in replacements.items():s=one(s,x,y)
 return s
def inter(s):
 s,n=re.subn(r"^   if\(place==='photo'\) add\(lang==='en'\?'Ask Hoshino[^\n]*\n","",s,flags=re.M);assert n==1
 return s
for name,fn in [('main.js',main),('render.js',render),('kitahashi.mjs',story),('audio/street-interactions.js',inter)]:edit(name,fn)
# Add setting if standalone installation without UI redesign.
h=d/'index.html';s=h.read_text()
if 'id="headbob"' not in s:
 anchor='<label><input type="checkbox" id="audio" checked> Звуки улицы</label>'
 s=one(s,anchor,anchor+'<label><input type="checkbox" id="headbob" checked> Качание камеры</label>');h.write_text(s)
w=d/'world.json';j=json.loads(w.read_text())
for q in j['actions']:
 if q.get('placeId')=='kitahashi-shop':q['label']='Рассмотреть прилавок лавки';q['text']='Небольшой застеклённый прилавок старой лавки.'
w.write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')))
# The four modules and five actual person assets are no longer needed by runtime.
for n in ['resident-life.mjs','resident-render.mjs','photographer-life.mjs','photographer-render.mjs']:
 (d/n).unlink(missing_ok=True)
r=d/'imports/residents'
if r.exists():shutil.rmtree(r)
shutil.copy2(Path(__file__).with_name('walk-motion.mjs'),d/'walk-motion.mjs')
print('Installed independent comfort motion and removed people runtime, draws, collision and dialogue. Old licensed source remains in recovery branch for rollback.')
