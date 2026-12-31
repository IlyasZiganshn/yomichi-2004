#!/usr/bin/env python3
"""Small exact CSS/HTML-only immersive viewport focus correction.
Use an isolated copy or explicitly root-approved source overlay/runtime.
No JS/gameplay/geometry/audio edits. --check never writes.
"""
from pathlib import Path
from html.parser import HTMLParser
import argparse,hashlib,json,re
SHA=lambda b:hashlib.sha256(b.encode('utf-8')).hexdigest()
EXPECTED_STYLE='8dff2762f150e416c79663cbc07cdbe4ce5fae3807a855aa589bd2c5bcc0c5b1'
CSS_OLD='button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,a:focus-visible,canvas:focus-visible{outline:3px solid var(--focus);outline-offset:3px}\ncanvas:focus-visible{outline-offset:-3px}'
CSS_NEW='''button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
/* Focus on the walk is represented by a discreet, labelled HUD badge rather
   than a coloured border across the entire viewport. The game's Start/Continue
   still focuses its canvas, Tab reaches HUD controls, Esc returns to the menu. */
#world:focus-visible{outline:none}
#walk-focus-hint{display:none}
#world:focus-visible ~ #hud:not([hidden]) #plate{background:#202923;box-shadow:0 0 0 2px #f3f0e7,0 0 0 4px #202923}
#world:focus-visible ~ #hud:not([hidden]) #walk-focus-hint{display:inline;font-family:inherit;font-size:.72rem;font-weight:600;white-space:nowrap;color:#f3f0e7;border-left:1px solid #c2c3b9;padding-left:6px}
@media(forced-colors:active){#world:focus-visible ~ #hud:not([hidden]) #plate{outline:2px solid Highlight;outline-offset:2px;box-shadow:none}}'''
CANVAS_OLD='<canvas id="world" aria-label="Японская улица, вид от первого лица" tabindex="0"></canvas>'
CANVAS_NEW='<canvas id="world" aria-label="Японская улица, вид от первого лица" aria-describedby="world-keyboard-help" tabindex="-1"></canvas>\n<p id="world-keyboard-help" class="sr-only">Во время прогулки WASD и стрелки управляют движением. Tab переводит фокус к кнопкам, Esc возвращает в меню паузы.</p>'
PLATE=r'(<div id="plate">[^\n]*?</small>)(</div>)'
HINT='<span id="walk-focus-hint" aria-hidden="true">WASD · Esc</span>'

def once(s,old,new):
    assert s.count(old)==1,(old,s.count(old));return s.replace(old,new)
class Inventory(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.ids={};self.focusable=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs);i=d.get('id')
        if i:assert i not in self.ids,i;self.ids[i]=(tag,d)
        if tag in ('a','button','input','select','summary','textarea')or d.get('tabindex') is not None:self.focusable.append((tag,d))
def proof_html(a,b):
    old,new=Inventory(),Inventory();old.feed(a);new.feed(b)
    assert set(new.ids)-set(old.ids)=={'world-keyboard-help','walk-focus-hint'}
    assert set(old.ids)<=set(new.ids)
    for i,row in old.ids.items():
        if i!='world':assert new.ids[i]==row,(i,new.ids[i],row)
    assert len(old.focusable)==len(new.focusable)
    for x,y in zip(old.focusable,new.focusable):
        if x[1].get('id')!='world':assert x==y
    assert new.ids['world'][1]['tabindex']=='-1' and new.ids['world'][1]['aria-describedby']=='world-keyboard-help'
    for id in ['start','pause','player-cover','player-hud','shot','map-cover','journal-cover','journal']:
        assert new.ids[id][0]=='button'
    return {'unchangedExistingIds':len(old.ids)-1,'unchangedNonCanvasFocusableElements':len(old.focusable)-1,'canvasProgrammaticallyFocusable':True,'canvasRemovedFromCoveredTabOrder':True}
def apply(root,check=False):
    root=Path(root).resolve();f=root/'style.css';h=root/'index.html'
    old=f.read_text();html=h.read_text();before={'style.css':SHA(old),'index.html':SHA(html)}
    assert before['style.css']==EXPECTED_STYLE,('unexpected source style hash',before)
    css=once(old,CSS_OLD,CSS_NEW)
    updated=once(html,CANVAS_OLD,CANVAS_NEW);updated,n=re.subn(PLATE,lambda m:m.group(1)+HINT+m.group(2),updated);assert n==1
    assert once(css,CSS_NEW,CSS_OLD)==old
    assert once(once(updated,HINT,''),CANVAS_NEW,CANVAS_OLD)==html
    assert css.count('canvas:focus-visible')==0 and css.count('button:focus-visible')==2 # global, HUD
    p=proof_html(html,updated)
    def channel(v):
        v=v/255;return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    def luminance(rgb):return sum(f*channel(v)for f,v in zip((.2126,.7152,.0722),rgb))
    contrast=(luminance((243,240,231))+.05)/(luminance((32,41,35))+.05)
    assert contrast>9
    output={'style.css':SHA(css),'index.html':SHA(updated)}
    if not check:f.write_text(css);h.write_text(updated)
    return {'checkOnly':check,'beforeSHA256':before,'afterSHA256':output,'htmlProof':p,'neutralFocusBandsContrastRatio':contrast,'focusBandThicknessCSSpx':[2,2],'fullViewportOutlineRemoved':True,'gameplayChanged':False}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args();print(json.dumps(apply(a.root,a.check),ensure_ascii=False,indent=2))
