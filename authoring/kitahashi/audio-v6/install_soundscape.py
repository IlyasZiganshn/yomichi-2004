"""Select actual sourced insect recordings for the exact baked time profile.
No music, external playback, or synthesized ambience. User tracks remain local.
"""
from pathlib import Path
import json, hashlib, shutil, sys, datetime
P=Path(__file__).resolve().parent
D=Path(sys.argv[1]).resolve()
doc=json.loads((D/'lighting-profile.json').read_text())
clock=datetime.datetime.fromisoformat(doc['localTime']).hour
mode='night' if clock>=20 or clock<5 else 'evening' if clock>=17 else 'day'
if mode=='day':
 print('Unchanged daytime cicada source, same decode count.')
 sys.exit(0)
key='night-insects' if mode=='night' else 'higurashi'
r=json.loads((P/'credits.json').read_text())[key+'.mp3']
src=P/(key+'.mp3');assert hashlib.sha256(src.read_bytes()).hexdigest()==r['runtimeSHA256']
target=D/'audio/assets'/src.name;shutil.copy2(src,target)
f=D/'audio/game-audio.js';s=f.read_text()
def once(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
once("const NAMES=['cicada',","const FIELD_INSECT="+json.dumps(key)+";\nconst NAMES=[FIELD_INSECT,")
once("let g=.93*(1-rain*.8);","let g="+('0.35' if mode=='night' else '0.72')+"*(1-rain*.8);")
once("loop('cicada','cicada',","loop('cicada',FIELD_INSECT,")
assert s.count("','cicada',[")==3
s=s.replace("','cicada',[","',FIELD_INSECT,[")
if mode=='night':
 once("loop('washer','washer',src.washer,1.6,room==='laundry'?.35:.135,world);","removeLoop('washer'); // laundry closes before this physical night profile")
f.write_text(s)
(D/'audio/assets/FIELD-TIME-CREDITS.json').write_text(json.dumps({src.name:r},ensure_ascii=False,indent=2)+'\n')
with (D/'CREDITS.txt').open('a') as c:
 c.write(f"\n{mode.title()} field recording: {r['title']} — {r['author']}, {r['location']}, {r['date']}. {r['page']} | {r['license']} | Adaptation: {r['changes']}. Full hashes: audio/assets/FIELD-TIME-CREDITS.json\n")
print(mode,key,r['runtimeSHA256'])
