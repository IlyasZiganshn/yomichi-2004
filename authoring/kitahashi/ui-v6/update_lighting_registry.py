"""Insert only an independently sealed availability registry into a finished profile page.
Use after full profile gameplay; never rerun base UI installer on already patched code.
Recompute deployment manifest and repeat actual ordinary navigation after insertion.
"""
from pathlib import Path
import sys,json,re
from install_lighting_ui import validate,sha
D,Q=map(Path,sys.argv[1:]);p=D/'lighting-profile.json';profile=json.loads(p.read_text())
q=validate(json.loads(Q.read_text()),profile,sha(p))
q={**q,'siteRoot':'./' if profile['kind']=='day' else '../'}
f=D/'index.html';s=f.read_text();pattern=r'(<script type="application/json" id="lighting-availability">)(.*?)(</script>)'
match=list(re.finditer(pattern,s,re.S));assert len(match)==1
prev=json.loads(match[0].group(2));assert prev.get('siteRoot')==q['siteRoot'] and prev.get('version')==1
data=json.dumps(q,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e')
s=pattern and re.sub(pattern,lambda m:m.group(1)+data+m.group(3),s,count=1,flags=re.S)
f.write_text(s);print(profile['kind'],[x['id'] for x in q['profiles']],sha(f))
