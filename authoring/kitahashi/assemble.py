"""Seal the licensed, fully connected Kitahashi update on the verified 5c ABI.
Usage: python assemble.py <compatible 5c build> <new dist>. May run in-place once after build.py.
The shipped source/project keeps every upstream source license and downloaded model provenance.
"""
from pathlib import Path
import collections,copy,hashlib,gzip,json,shutil,sys,math,subprocess
import numpy as np
K=Path(__file__).resolve().parent
def rd(p):return json.loads(p.read_text())
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError(f'Expected a single game hook, got {s.count(a)}: {a[:150]}')
 return s.replace(a,b,1)
def gz(p,b):
 with p.open('wb')as f:
  with gzip.GzipFile(fileobj=f,mode='wb',filename='',mtime=0,compresslevel=6)as o:o.write(b)
def main(base,out):
 base=base.resolve();out=out.resolve()
 if base!=out:
  if out.exists():print('Replacing GENERATED files only; source and rollback untouched:',out)
  shutil.copytree(base,out,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git','downloads','manifest.sha256.json'))
 d=out/'imports';d.mkdir(exist_ok=True);M=K/'manifests';W=rd(base/'world.json');assert W['build'].startswith('Aki 5'),'Refuse applying to a district twice'
 G=bytearray(gzip.decompress((base/'scene.bin.gz').read_bytes()));dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);V=np.frombuffer(G,dtype=dt).reshape(-1,3)
 ids=np.frombuffer(gzip.decompress((M/'ids.u16.gz').read_bytes()),dtype='<u2');N=rd(M/'names.json');assert len(ids)==len(V)==406979
 removal=rd(M/'nature-removals.json');assert hashlib.sha256(G).hexdigest()==removal['oldSceneSHA256']
 removed=np.zeros(len(ids),dtype=bool)
 for lo,hi in removal['ranges']:removed[lo:hi]=True
 # A native exact primitive still keeps its canonical triangle index for baking/pump rig,
 # but is no longer submitted to any colour, occlusion or shadow draw.
 extras=rd(M/'architecture-removals.json') if (M/'architecture-removals.json').is_file() else {}
 namesToRemove=set(extras.get('objectNames',[]) if isinstance(extras.get('objectNames',[]),list)else[n for v in extras['objectNames'].values()for n in v])
 for lo,hi in extras.get('ranges',[]):removed[lo:hi]=True
 removed|=np.isin(ids,[i for i,n in enumerate(N)if n in namesToRemove]);VM=V['p']
 # The street extends across the old T-junction. Only discard kerbs entirely
 # in the replaced east stretch; preserve the original approach.
 kerbs=(ids==N.index('Junction fitted kerbstone')) & (VM[:,:,0].min(1)>=10.75)
 removed|=kerbs
 areas=[];aux=nlist=removal.get('objectNames',{})
 # Conservative cached shadow invalidation based on the actual old crown extent projected toward ground.
 # Limit count spatially by merging adjacent source bounding boxes inside same scene sectors.
 for ix in range(-3,3):
  for iz in range(-6,4):
   xc=VM[:,:,0].mean(1);zc=VM[:,:,2].mean(1);sel=removed&(xc>=ix*12)&(xc<(ix+1)*12)&(zc>=iz*12)&(zc<(iz+1)*12)
   if np.count_nonzero(sel)<1:continue
   block=VM[sel];p=block.reshape(-1,3);proj=p[:,[0,2]]-p[:,[1]]*np.array([-.5919413,.2592542])/.7631466;pool=np.concatenate((proj,p[:,[0,2]]));lo=pool.min(0)-.35;hi=pool.max(0)+.35
   if lo[0]<15 and hi[0]>-23:areas.append([*lo.tolist(),*hi.tolist()])
 V['flag'][removed]=-1;V['p'][removed]=[0,-12,0]
 # Local grade: the source background is a large sloping farmland mesh, never an intended
 # visible road/decor model. Lower only vertices underneath the new level public parcels.
 terrain=ids==N.index('Far land | unbroken ground rising behind houses');pos=V['p'];region=terrain & (pos[:,:,0].max(1)>=10.8)&(pos[:,:,0].min(1)<=65.1)&(pos[:,:,2].max(1)>=9.)&(pos[:,:,2].min(1)<=40.)
 # Far ground is irregularly triangulated: lower all vertices of each intersecting triangle,
 # including shared vertices outside the rectangle, guaranteeing zero visible terrain intrusions.
 coords=set(map(tuple,pos[region][:,:,[0,2]].reshape(-1,2)));sel=np.array([tuple(v) in coords for v in pos[terrain][:,:,[0,2]].reshape(-1,2)]).reshape(-1,3);p2=pos[terrain].copy();p2[:,:,1][sel]=np.minimum(p2[:,:,1][sel],-.18);pos[terrain]=p2
 gz(out/'scene.bin.gz',G);shutil.copytree(K/'assets',d,dirs_exist_ok=True);shutil.copytree(K/'credits',d/'credits',dirs_exist_ok=True)
 # On a rebuild the semantically excluded buildings are excluded from the original collision set too, not from new colliders.
 W['solids']=[q for q in W['solids']if q[6]not in set(extras.get('removeSolids',[]))]
 packs=['nature','prop','infra','architecture'];models=[];instances=[]
 for nm in packs:
  p=M/(nm+'-placements.json')
  if not p.exists():continue
  q=rd(p);models+=q['models'];instances+=q['instances'];W['solids']+=q.get('solids',[]);W['extraWalk']+=q.get('extraWalk',[])
  for suff,key in [('solids','solids'),('actions','actions')]:
   pg=M/(nm+'-'+suff+'.json')
   if pg.exists():W[key]+=rd(pg)
 # The freestanding green phone is superseded by a real source-model booth.
 if any(i['model']=='green-booth' for i in instances):
  instances=[i for i in instances if i['model']!='ky-payphone'];models=[i for i in models if i['id']!='ky-payphone'];W['solids']=[v for v in W['solids'] if v[6]!='1986 green public telephone']
  for a in W['actions']:
   if a.get('placeId')=='kitahashi-call':a['pos']=[25.45,1.25,22.04]
 W['captureSites']=[{'position':[25.45,1.55,22.18],'label':'Green phone booth entrance'},{'position':[57.16,1.53,18.55],'label':'Merchant house interior'}]
 W['build']='Аки и Кита-хаси · Август 2004';W['district']={'name':'北橋商店街','newActions':sum(1 for a in W['actions'] if str(a.get('placeId','')).startswith('kitahashi-')),'oldTrianglesReplaced':int(removed.sum()),'onlineModelTypes':len(models),'placements':len(instances),'bounds':[-21,-73,64,36]};wr(out/'world.json',W);wr(d/'placements.json',{'models':models,'instances':instances,'replacedShadowAreas':areas})
 # Recalculate the opaque occluder table from exact surviving native polygons.
 # A removed building must never occlude a retained object.
 subprocess.run([sys.executable,str(K.parent/'visibility/prepare_occlusion.py'),str(out),str(out/'opaque-rects.json')],check=True)
 # Skip excluded static triangles at packet creation. This applies to both main depth
 # and directional-light passes; there is no ghost building invisible to the player.
 p=out/'chunks.js';s=(base/'chunks.js').read_text();s=rep(s,'let base=i*84,layer=', 'let base=i*84;if(dv.getInt8(base+15)===-1)continue;let layer=');p.write_text(s)
 p=out/'main.js';s=(base/'main.js').read_text();s="import {mountKitahashi} from './kitahashi.mjs';\n"+s
 s=rep(s,'let C={x:-.28,y:1.605,z:14.15,yaw:.035,pitch:.051,','const entrances={market:{x:10.60,z:23.95,yaw:1.5685,pitch:.100},aki:{x:-.28,z:14.15,yaw:.035,pitch:.051}};\nlet C={...entrances.market,y:1.605,')
 s=rep(s,"$('fov').value=C.fov;","const arrival=$('arrival');let originalEntrance='market';arrival.onchange=()=>{if(ever)return;originalEntrance=entrances[arrival.value]?arrival.value:'market';Object.assign(C,entrances[originalEntrance]);delete C.lockExposure;preview();};\n$('fov').value=C.fov;")
 s=rep(s,'function focusAction(){',"const kh=mountKitahashi($('interactions'),{inventory:()=>interactions?.inventory||{},audioEnabled:()=>$('audio').checked,onAction:k=>audio?.triggerAudio?.(k,nearest?.pos||[C.x,C.y,C.z])});\nfunction focusAction(){")
 s=rep(s,"function interact(){if(!playing||!nearest)return;let a=nearest;","function interact(){if(!playing||!nearest)return;let a=nearest;if(a.placeId?.startsWith('kitahashi-')||(kh.canArchive&&a.label.includes('отпечатки'))){keys.clear();if(document.pointerLockElement)document.exitPointerLock();kh.interact(a.placeId||'kitahashi-archive');return;}")
 s=rep(s,"if(e.code==='Escape'){if(interactions?.isOpen)","if(e.code==='Escape'){if(kh.isOpen){kh.close();return;}if(interactions?.isOpen)")
 s=s.replace("if(interactions?.isOpen)return;","if(interactions?.isOpen||kh.isOpen)return;").replace("if(interactions?.isOpen)r=f=0;","if(interactions?.isOpen||kh.isOpen)r=f=0;").replace("!interactions?.isOpen)look","!interactions?.isOpen&&!kh.isOpen)look")
 s=rep(s,"ever=true;playing=true;","ever=true;arrival.disabled=true;playing=true;")
 s=rep(s,"function inRoom(){","function inRoom(){if(C.x>=55.18&&C.x<=59.12&&C.z>=16.75&&C.z<=19.83)return 'merchant';")
 s=rep(s,"btn.onclick=start;","function openJournal(){if(!playing||interactions?.isOpen||kh.isOpen)return;keys.clear();joystick.fill(0);if(document.pointerLockElement)document.exitPointerLock();kh.interact('kitahashi-journal');} $('journal').onclick=openJournal; btn.onclick=start;")
 s=rep(s,"if(interactions?.isOpen||kh.isOpen)return;if(['KeyW'","if(interactions?.isOpen||kh.isOpen)return;if(e.code==='KeyJ'){e.preventDefault();if(!e.repeat)openJournal();return;}if(['KeyW'")
 s=rep(s,"ground:C.inside?'wood':'asphalt'","ground:C.inside?'wood':(C.x>11&&C.z>20.9&&C.z<27&&Math.abs(C.z-23.95)>2.35)?'tile':'asphalt'")
 s=rep(s,"if(qa)window.YomichiQA={","if(qa)window.YomichiQA={kitahashi:()=>({state:kh.state,open:kh.isOpen,inventory:interactions?.inventory||{},focus:nearest?.placeId||nearest?.label}),")
 p.write_text(s);shutil.copyfile(K/'runtime/kitahashi.mjs',out/'kitahashi.mjs');shutil.copyfile(K/'runtime/kitahashi.css',out/'kitahashi.css')
 p=out/'index.html';s=(base/'index.html').read_text();s=rep(s,'</head>','<link rel="stylesheet" href="kitahashi.css"></head>');s=rep(s,'Тихий переулок','Улицы Аки и Кита-хаси');s=rep(s,'В конце улицы дрожит летний воздух.<br>У фотолаборатории ещё открыто.','Под аркой Кита-хаси только открыли лавки.<br>В фотоателье на соседней улице ждёт конверт № 18.')
 s=rep(s,'<label>Поле зрения','<label>Точка входа <select id="arrival"><option value="market">У торговых ворот Кита-хаси</option><option value="aki">На старой улице Аки</option></select></label><label>Поле зрения')
 s=rep(s,'<button id="shot"','<button id="journal" aria-label="Дневник прогулки (J)" title="Дневник прогулки (J)">▤</button><button id="shot"');s=rep(s,'P: фото · Esc: пауза','P: фото · J: дневник · Esc: пауза');p.write_text(s)
 txt=(base/'CREDITS.txt').read_text().replace('The main facades, interiors, shop signs, bicycles, utility distribution poles, rail geometry and garden layouts were newly authored.','The original Aki infrastructure and some preserved fixtures were authored for the project. Kitahashi and renovated Aki facades, vegetation, transport props, public utilities and inhabitants incorporate licensed third-party models, adapted and attributed below.');links=sorted(p.name for p in (d/'credits').glob('*') if p.suffix.lower() in('.txt','.md'));(out/'CREDITS.txt').write_text(txt+'\n\nKITAHASHI: freely licensed external models, attributions and adaptations\n'+'\n'.join('imports/credits/'+f for f in links)+'\n')
 # Do not ship unused variants as dead weight. Source provenance remains in the repository.
 referenced={m['url'] for m in models}
 for f in d.rglob('*.glb'):
  if f.relative_to(d).as_posix() not in referenced:f.unlink()
 subprocess.run([sys.executable,str(K/'runtime/audio_district.py'),str(out/'audio/game-audio.js')],check=True)
 subprocess.run([sys.executable,str(K/'engine/integrate_imports.py'),str(out)],check=True)
 print('assembled',W['district'],flush=True)
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
