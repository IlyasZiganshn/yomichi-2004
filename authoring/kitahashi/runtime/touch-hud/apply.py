from pathlib import Path
import sys,hashlib,shutil,json
K=Path(__file__).resolve().parent;D=Path(sys.argv[1]).resolve();P=D/'main.js';s=P.read_text();assert "$('shot').onclick=shot;"in s and 'btn.onclick=start' in s
module="import {installTouchHUD} from './touch-hud.mjs';\n";call="\n// Direct primary touch release in browsers that suppress compatibility clicks after look swipes.\ninstallTouchHUD();\n";old=hashlib.sha256(P.read_bytes()).hexdigest()
if module not in s:
 assert 'installTouchHUD'not in s;s=module+s.rstrip()+call;p=P.with_suffix('.touch.tmp');p.write_text(s);p.replace(P)
assert module in P.read_text()and call in P.read_text();target=D/'touch-hud.mjs';src=K/'touch-hud.mjs'
if not target.exists()or target.read_bytes()!=src.read_bytes():shutil.copyfile(src,target)
print(json.dumps({'mainBefore':old,'mainAfter':hashlib.sha256(P.read_bytes()).hexdigest(),'module':hashlib.sha256(src.read_bytes()).hexdigest()}))
