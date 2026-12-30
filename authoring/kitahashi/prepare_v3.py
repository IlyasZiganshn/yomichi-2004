"""Attach the second whole-neighbourhood revision to an uncooked authored candidate.
No GPU texture cook, no native bake, no publication; both routes remain actual 3D.
"""
from pathlib import Path
import json,shutil,sys,subprocess
K=Path(__file__).resolve().parent;d=Path(sys.argv[1]).resolve()
subprocess.run([sys.executable,str(K/'courtyard/apply_pack.py'),str(d),str(K/'courtyard')],check=True)
src=K/'sky-measured';shutil.copyfile(src/'sky-angular.bin.gz',d/'sky-angular.bin.gz');shutil.copyfile(src/'CREDITS-SKY.txt',d/'imports/credits/CREDITS-SKY.txt');shutil.copyfile(src/'sky-radiance.json',d/'imports/credits/sky-radiance.json');p=d/'CREDITS.txt';p.write_text(p.read_text()+'\nimports/credits/CREDITS-SKY.txt\n')
p=d/'world.json';w=json.loads(p.read_text());m=json.loads((d/'imports/placements.json').read_text());w['district']['onlineModelTypes']=len(m['models']);w['district']['placements']=len(m['instances']);w['build']='Аки и Кита-хаси · Август 2004 · Летний двор';p.write_text(json.dumps(w,ensure_ascii=False,separators=(',',':')))

# Runtime index can contain a shared courtyard credit copied by the base assembler; list it exactly once.
p=d/'CREDITS.txt';lines=p.read_text().splitlines();seen=set();out=[]
for line in lines:
 if line.startswith('imports/credits/'):
  if line in seen:continue
  seen.add(line)
 out.append(line)
p.write_text('\n'.join(out)+'\n')
