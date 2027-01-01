import sys
from pathlib import Path
D=Path(sys.argv[1])
for mode in ('','evening','night'):
 p=D/mode
 f=p/'index.html';s=f.read_text()
 a='<label class="toggle-setting"><input type="checkbox" id="headbob" checked>Качание камеры</label>'
 assert a in s;s=s.replace(a,a+'\n          <label class="toggle-setting quiet-hud-setting"><input type="checkbox" id="quiet-hud" checked>Чистый вид во время прогулки (H)</label>',1)
 a='<dt>P</dt><dd>Сохранить фото</dd>';assert a in s;s=s.replace(a,a+'<dt>H</dt><dd>Показать / скрыть панель</dd>',1)
 s=s.replace('WASD · Esc</span>','WASD · H · Esc</span>',1).replace('href="style.css"','href="style.css?v=r16b"',1)
 s=s.replace('main.js?v=r16a','main.js?v=r16b',1);f.write_text(s)
 f=p/'style.css';s=f.read_text();s+="""
/* Quiet walk: all controls stay keyboard-accessible; touch layout remains unchanged. */
@media (pointer:fine) and (hover:hover){
 #hud .walk-tools,#hud #plate{transition:opacity .25s ease}
 #hud[data-quiet-view="1"] .walk-tools,#hud[data-quiet-view="1"] #plate{opacity:0;pointer-events:none}
 #hud[data-quiet-view="1"] .walk-tools:focus-within{opacity:1;pointer-events:auto}
}
@media (pointer:coarse),(hover:none){.quiet-hud-setting{display:none}}
@media (prefers-reduced-motion:reduce){#hud .walk-tools,#hud #plate{transition:none}}
""";f.write_text(s)
 f=p/'main.js';s=f.read_text();s=s.replace("from './render.js?v=r16a';","from './render.js?v=r16b';",1)
 a="const motionPref=matchMedia('(prefers-reduced-motion: reduce)');";assert a in s
 s=s.replace(a,"""const finePointer=matchMedia('(pointer:fine) and (hover:hover)');let quietView=saved.quietView!==false,quietTimer=0;const quietControl=$('quiet-hud');
function setQuiet(on){hud.dataset.quietView=on&&finePointer.matches?'1':'0';}
function armQuiet(){clearTimeout(quietTimer);setQuiet(false);if(quietView&&finePointer.matches)quietTimer=setTimeout(()=>{if(playing)setQuiet(true)},8000);}
function toggleQuiet(){clearTimeout(quietTimer);quietView=hud.dataset.quietView!=='1';if(quietControl)quietControl.checked=quietView;setQuiet(quietView);save();}
if(quietControl){quietControl.checked=quietView;quietControl.onchange=()=>{quietView=quietControl.checked;clearTimeout(quietTimer);if(playing)setQuiet(quietView);save()};}
finePointer.addEventListener?.('change',()=>{if(playing)armQuiet()});
"""+a,1)
 a="audio:$('audio').checked,headBob";assert a in s;s=s.replace(a,a+",quietView",1)
 a="function stop(){if(!playing)return;playing=false;";assert a in s;s=s.replace(a,"function stop(){if(!playing)return;clearTimeout(quietTimer);setQuiet(false);playing=false;",1)
 a="if(playing){audio?.setAudioEnabled?.($('audio').checked);requestAnimationFrame(frame)}";assert a in s;s=s.replace(a,"if(playing){audio?.setAudioEnabled?.($('audio').checked);armQuiet();requestAnimationFrame(frame)}",1)
 a="if(!playing)return;if(['KeyW'";assert a in s;s=s.replace(a,"if(!playing)return;if(e.code==='KeyH'&&finePointer.matches){e.preventDefault();if(!e.repeat)toggleQuiet();return;}if(['KeyW'",1)
 f.write_text(s)
