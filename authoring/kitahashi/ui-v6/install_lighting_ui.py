#!/usr/bin/env python3
"""Optional date/time + availability UI for a physically baked lighting page.

Run only after independent UI, walk and engine lighting-profile installers.
Without --availability it updates local time from the actual compiled optical
profile and leaves the selector hidden. Never generates/bakes/selects a sky.
With --availability, all rows must be from make_lighting_availability.py.
The registry must already have sealed native and ordinary QA receipts; a final
combined page still needs real UI QA and its own regenerated final manifest.
"""
from pathlib import Path
import argparse,hashlib,json,re,datetime
P=Path(__file__).resolve().parent;L=P/'lighting'
IDS={'day':'./','evening':'evening/','night':'night/'}
SHA=re.compile(r'^[a-f0-9]{64}$',re.I)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parse_time(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00',v):raise ValueError('expected exact JST ISO time')
    datetime.datetime.fromisoformat(v);return v
def validate(q,profile,profile_sha):
    if q.get('version')!=1 or q.get('default')!='day' or not isinstance(q.get('profiles'),list):raise ValueError('invalid availability schema')
    seen=set()
    for r in q['profiles']:
        ident=r.get('id')
        if ident not in IDS or ident in seen or r.get('href')!=IDS[ident] or r.get('status')!='PASS':raise ValueError(f'unverified/unsafe profile row {ident}')
        parse_time(r.get('localTime'))
        for k in ('profileSHA256','nativeReceiptSHA256','opticalManifestSHA256','qaReportSHA256'):
            if not isinstance(r.get(k),str) or not SHA.fullmatch(r[k]):raise ValueError(f'missing proof {ident} {k}')
        seen.add(ident)
    if 'day' not in seen:raise ValueError('default day must have real receipt')
    matched=[r for r in q['profiles'] if r['id']==profile['kind'] and r['profileSHA256']==profile_sha and r['localTime']==profile['localTime']]
    if len(matched)!=1:raise ValueError('registry does not bind this actual profile')
    return q
def once(s,a,b):
    n=s.count(a)
    if n!=1:raise ValueError(f'anchor {a[:100]} occurs {n} times')
    return s.replace(a,b,1)
def install(d,availability=None,check=False):
    d=Path(d).resolve();assert d.name not in {'v5-playable','v5-source'},'Do not edit frozen V5'
    f=d/'lighting-profile.json';profile=json.loads(f.read_text());assert profile.get('kind') in IDS;parse_time(profile.get('localTime'))
    dt=datetime.datetime.fromisoformat(profile['localTime']);months=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];short=['янв.','фев.','мар.','апр.','мая','июн.','июл.','авг.','сен.','окт.','ноя.','дек.'];days=['月曜日','火曜日','水曜日','木曜日','金曜日','土曜日','日曜日'];clock=dt.strftime('%H:%M');label=f'{dt.day} {months[dt.month-1]} {dt.year}'
    if 'lightingProfile:PROFILE' not in (d/'render.js').read_text():raise ValueError('engine does not return the actual compiled profile')
    q=validate(json.loads(Path(availability).read_text()),profile,sha(f)) if availability else {'version':1,'default':'day','profiles':[]}
    q={**q,'siteRoot':'./' if profile['kind']=='day' else '../'}
    h=(d/'index.html').read_text();m=(d/'main.js').read_text();k=(d/'kitahashi.mjs').read_text()
    h=once(h,'<link rel="stylesheet" href="kitahashi.css">','<link rel="stylesheet" href="kitahashi.css">\n<link rel="stylesheet" href="lighting-ui.css">')
    h=once(h,'<time datetime="2004-08-12T14:30">12 августа 2004 <span>14:30</span></time>',f'<time id="walk-time" datetime="{profile["localTime"]}">{label} <span>{clock}</span></time>')
    h=once(h,'<span lang="ja">木曜日</span>',f'<span id="walk-weekday" lang="ja">{days[dt.weekday()]}</span>')
    h=once(h,'<strong>12 авг.</strong><small>2004 · 14:30</small>',f'<strong id="plate-date">{dt.day} {short[dt.month-1]}</strong><small id="plate-clock">{dt.year} · {clock}</small>')
    h=once(h,'<fieldset><legend>Звук</legend>', '''<fieldset id="lighting-setting" hidden><legend>Освещение</legend>
          <div class="setting-row"><label for="lighting-mode">Время суток</label><select id="lighting-mode"></select></div>
          <button id="lighting-apply" type="button" disabled>Начать прогулку в это время</button>
          <p id="lighting-note" role="status" aria-live="polite"></p>
        </fieldset>
        <fieldset><legend>Звук</legend>''')
    data=json.dumps(q,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e')
    h=once(h,'<script type="module" src="main.js"></script>',f'<script type="application/json" id="lighting-availability">{data}</script>\n<script type="module" src="main.js"></script>')
    m=once(m,"import {mountWalkUI,createPocketPlayer} from './pocket-player.mjs';","import {mountWalkUI,createPocketPlayer} from './pocket-player.mjs';\nimport {mountLightingSelector} from './lighting-selector.mjs';\nlet walkLighting=null;")
    m=once(m,"rend=await openScene(cv,t=>st.textContent=t);","rend=await openScene(cv,t=>st.textContent=t);walkLighting=mountLightingSelector({profile:rend.lightingProfile});")
    m=once(m,"clock:'14:30',rain:0","clock:walkLighting?.clock||'14:30',rain:0")
    m=once(m,"a.download='Yomichi-2004-August-1430.png';","a.download=walkLighting?.photoName||'Yomichi-2004-August-1430.png';")
    m=once(m,"{inventory:()=>interactions?.inventory||{},audioEnabled:","{inventory:()=>interactions?.inventory||{},dateLabel:()=>walkLighting?.dateLabel||'12 августа 2004',audioEnabled:")
    k=once(k,"inventory=()=>({}),afterClose=()=>{},audioEnabled=()=>true,onAction=()=>{}","inventory=()=>({}),afterClose=()=>{},dateLabel=()=> '12 августа 2004',audioEnabled=()=>true,onAction=()=>{}")
    k=once(k,"text('Дневник прогулки · 12 августа 2004',","text('Дневник прогулки · '+dateLabel(),")
    patch={'index.html':h,'main.js':m,'kitahashi.mjs':k,'lighting-selector.mjs':(L/'lighting-selector.mjs').read_text(),'lighting-ui.css':(L/'lighting-ui.css').read_text()}
    if not check:
        for name,s in patch.items():(d/name).write_text(s)
    print(json.dumps({'kind':profile['kind'],'localTime':profile['localTime'],'selectorAvailable':len(q['profiles'])>=2,'rows':[x['id'] for x in q['profiles']],'profileSHA256':sha(f),'checkOnly':check,'files':{n:hashlib.sha256(s.encode()).hexdigest() for n,s in patch.items()}},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('runtime',type=Path);p.add_argument('--availability',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args();install(a.runtime,a.availability,a.check)
