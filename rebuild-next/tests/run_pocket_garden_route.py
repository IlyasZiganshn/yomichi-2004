"""Actual WARP west source-support walk, keyboard only; no teleports,
no simulated motion substituted. Distinct fixed facade/raised inspections."""
import hashlib,http.server,json,mimetypes,math,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('pocket-garden-route-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Exact source west roadway and loop, yards. Actual ordinary WASD from original spawn to cap and through return loop past T-junction; static inspections explicitly not gameplay.'}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  page=b.new_page(viewport={'width':760,'height':500});e=[];h=[];l=[]
  page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text)if x.type=='error'else None)
  page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=760&context=2&west=1&leaves=1&yards=1&loop=1&garden=1',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
  assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
  page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
  state=lambda:page.evaluate('AkiSliceQA.state()')
  before=state();receipt['before']=before;assert before['stats']['westTriangles']==32374 and before['stats']['westSupportTriangles']==2396 and before['stats']['gardenTriangles']==1716 and before['stats']['gardenSupportTriangles']==1016 and before['stats']['loopTriangles']==1704 and before['stats']['loopSupportTriangles']==620 and before['stats']['contextExtraPlacements']==793 and not before['stats']['candidateMode']
  src=json.loads(Path('generated/aki-slice/art/west-lane.json').read_text())
  center=src['centerRoute'];route=[(0,-17.7),(0,-18.5),(-3.0,-18.5),(-9.6,-18.5),(-10.30,-18.50),(-10.30,-19.95),(-10.4,-20.2),(-12.5,-20.6)]
  # Only ordinary input; targets follow actual filleted source centerline,
  # not control polygon shortcuts through shoulder/collider. Last center
  # sample is inset to keep the capsule inside the road cap.
  route.extend((center[i][0],center[i][2])for i in range(12,len(center)-3,11))
  route.append((center[-1][0],center[-1][2]))
  loop=json.loads(Path('generated/aki-slice/art/west-loop.json').read_text());lp=loop['centerRoute']
  route.extend((lp[i][0],lp[i][1])for i in range(7,42,8))
  route.append(tuple(lp[42]))
  garden=json.loads(Path('generated/aki-slice/art/pocket-garden.json').read_text());gp=garden['walkSamples']
  route.extend(tuple(gp[i])for i in (0,8,16,22,27))
  gardenVisitIndex=len(route)-1
  route.extend(tuple(gp[i])for i in (22,16,8,0))
  route.extend((lp[i][0],lp[i][1])for i in range(47,len(lp)-1,8));route.append(tuple(lp[-1]))
  # Pass the junction back onto the existing west street.
  route.extend([(-41.98186158050443,-17.149406275747445),(-38.302035978252185,-18.146737900264515)])
  receipt['routeTargetCount']=len(route)
  t0=time.monotonic();visited=[];failure=None;commands=[]
  def pulse(key,duration):
   # Send down/up as a single real Playwright keyboard operation; previous
   # separate wait_for_function calls held keys through several WARP frames.
   s=state();page.keyboard.press(key,delay=duration)
   page.wait_for_function('(n)=>AkiSliceQA.state().frames>n || !AkiSliceQA.state().playing',arg=s['frames'],timeout=60000)
   q=state();commands.append({'key':key,'durationMs':duration,'actualFrames':q['frames']-s['frames'],'deltaXZ':[q['x']-s['x'],q['z']-s['z']],'deltaYaw':q['yaw']-s['yaw']})
   return math.hypot(q['x']-s['x'],q['z']-s['z'])
  for i,(x,z) in enumerate(route):
   # feedback drives only ordinary key presses; no camera state writes.
   best=1e9;lastGood=time.monotonic()
   while True:
    s=state();dx=x-s['x'];dz=z-s['z'];dist=math.hypot(dx,dz)
    tol=.20 if 1<=i<=7 else (.27 if abs(i-gardenVisitIndex)<=4 else .60)
    if dist<tol:break
    if dist<best-.06:best=dist;lastGood=time.monotonic()
    if not s['playing'] or time.monotonic()-t0>3300 or time.monotonic()-lastGood>100:
     failure={'waypoint':i,'goal':[x,z],'state':s,'distance':dist};break
    # Keep ordinary spawn yaw; choose normal WASD input in camera axes.
    # Never rotate 180 deg for a small correction. A press may land across
    # zero frames on software raster, so grow duration only after a no-op.
    f=dx*math.sin(s['yaw'])-dz*math.cos(s['yaw']);a=dx*math.cos(s['yaw'])+dz*math.sin(s['yaw'])
    # Read-only collision lookahead exactly matches axis-separated
    # movement for each potential 0.216m/0.432m press. It cannot
    # write player state or substitute for actual browser input.
    advice=page.evaluate('''(goal)=>{
     const s=AkiSliceQA.state(),sn=Math.sin(s.yaw),cs=Math.cos(s.yaw),v={w:[sn,-cs],s:[-sn,cs],d:[cs,sn],a:[-cs,-sn]};
     const d0=Math.hypot(goal[0]-s.x,goal[1]-s.z);
     return Object.entries(v).map(([key,[dx,dz]])=>{
      let x=s.x,z=s.z;
      for(let k=0;k<6;k++){let xx=x+dx*.072,zz=z+dz*.072;
       if(!AkiSliceQA.blocked(xx,z))x=xx;
       if(!AkiSliceQA.blocked(x,zz))z=zz;
      }
      return {key,progress:d0-Math.hypot(goal[0]-x,goal[1]-z),movement:Math.hypot(x-s.x,z-s.z)}
     }).sort((a,b)=>b.progress-a.progress);
    }''',[x,z])
    key=advice[0]['key']
    major=abs(f)if key in ('w','s')else abs(a)
    duration=700 if major>4 else 420 if major>2 else 220 if major>.85 else 90
    if commands and commands[-1]['key']==key and math.hypot(*commands[-1]['deltaXZ'])<.015:
     duration=min(550,max(duration,commands[-1]['durationMs']+90))
    pulse(key,duration)
    commands[-1]['lookahead']=advice
   visited.append({'index':i,'goal':[x,z],'state':state(),'reached':failure is None})
   if i in [5,8,11,15,gardenVisitIndex,len(route)-1]:page.locator('#world').screenshot(path=str(out/f'walk-{i}.png'),timeout=90000)
   if failure:break
  after=state();receipt.update({'inputCommands':commands,'route':{'visited':visited,'after':after,'reached':failure is None,'elapsed':time.monotonic()-t0,'movedM':after['walking']-before['walking'],'failure':failure}})
  page.keyboard.press('Escape');page.wait_for_function("document.querySelector('#cover').hidden===false");page.evaluate("document.querySelector('#cover').hidden=true")
  receipt['inspections']=[]
  for i in (28,29,36,37,38,39,40,41,42,43,44,45,46,47):
   q=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i);receipt['inspections'].append(q);page.locator('#world').screenshot(path=str(out/f'west-view-{i}.png'),timeout=90000)
  receipt.update(pageErrors=e,httpErrors=h,consoleErrors=l,raisedStaticViewIndices=[22,29],gardenVisitIndex=gardenVisitIndex,gardenReached=any(q['index']==gardenVisitIndex and q['reached'] for q in visited))
  assert not e and not h and not l and after['stats']['glError']==0 and not after['stats']['contextLost'] and receipt['route']['movedM']>1
  receipt['status']='PASS' if failure is None else 'PARTIAL_ROUTE'
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
