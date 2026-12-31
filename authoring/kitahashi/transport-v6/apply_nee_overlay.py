"""Apply night/evening real mesh emitter estimator to a SEPARATE mode source.
Never modify the day source or any V5. All original source edits checked."""
from pathlib import Path
import argparse,hashlib,json,shutil
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('day_source',type=Path);p.add_argument('mode_source',type=Path);p.add_argument('--check-only',action='store_true');a=p.parse_args()
H=Path(__file__).resolve().parent;O=H/'nee-overlay';B=a.day_source.resolve();S=a.mode_source.resolve()
assert S.is_dir() and B.is_dir() and S!=B and not S.name.startswith(('v5-','v4-','v3-')) and S.name!='source-v6'
rows=[]
for x in sorted(O.rglob('*')):
 if not x.is_file():continue
 r=x.relative_to(O);old=B/r;dest=S/r
 if dest.exists():assert sha(dest)==sha(x) or (old.exists() and sha(dest)==sha(old)),f'Conflicting mode source edit: {r}'
 rows.append({'path':r.as_posix(),'daySourceSHA256':sha(old)if old.exists()else None,'neeSourceSHA256':sha(x)})
if not a.check_only:
 for q in rows:
  x=O/q['path'];dest=S/q['path'];dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_suffix(dest.suffix+'.transport-nee-tmp');shutil.copyfile(x,tmp);tmp.replace(dest)
 (S/'authoring/kitahashi/native/V6-EMITTER-NEE-SOURCE.json').write_text(json.dumps(rows,indent=1))
print('Validated',len(rows),'exact separate emitter source overrides; applied=',not a.check_only)
