"""Ordinary first-person pitch via trusted browser pointer events only.
This controller writes no game state, never injects a DOM event, never invokes QA,
never changes renderer/clock. It closes the loop on the observed WebGL camera.
Actual Chromium calibration must pass before the full ordinary tour can use it.
"""
import math

# Native observer only: Playwright delivered events still enter the real source
# `mousemove`/pointer lock handler. Keep actual event movement and trust in QA.
EVENT_WITNESS="""(()=>{window.__pitchInput=[];for(const type of ['mousemove','pointerdown','pointermove','pointerup','pointercancel','touchstart','touchmove','touchend'])document.addEventListener(type,e=>{if(type==='mousemove'&&!e.movementX&&!e.movementY)return;window.__pitchInput.push({type:e.type,pointerType:e.pointerType||((/^touch/).test(e.type)?'touch':'mouse'),dx:e.movementX||0,dy:e.movementY||0,clientX:e.clientX??e.touches?.[0]?.clientX??null,clientY:e.clientY??e.touches?.[0]?.clientY??null,trusted:e.isTrusted,locked:document.pointerLockElement?.id||null})},true);})();"""

def camera_pitch(s):
    f=s['fw'];assert f is not None and len(f)==3
    return math.asin(max(-1.,min(1.,f[1]/math.sqrt(sum(v*v for v in f)))))

class TrustedPitch:
    def __init__(self,page,state,frames):
        self.p=page;self.state=state;self.frames=frames
        self.w=page.viewport_size['width'];self.h=page.viewport_size['height'];self.cx=round(self.w*.5);self.cy=round(self.h*.5)
        self.x=self.cx;self.y=self.cy;self.synced=False;self.rows=[];self.cdp=None;self.dragMode=None

    def _lock(self):
        if self.p.evaluate("document.pointerLockElement?.id==='world'"):
            # A locator click on a UI may have moved Playwright's physical mouse
            # since our previous turn. The next sync is a real movement, then we
            # observe whatever direction the real game chose before correction.
            return True
        self.p.mouse.click(self.cx,self.cy)
        self.p.wait_for_function("document.pointerLockElement?.id==='world'",timeout=8000)
        self.synced=False
        return True

    def _move(self,x,y):
        before=self.state(self.p);idx=self.p.evaluate('window.__pitchInput.length');self.p.mouse.move(x,y);self.x=x;self.y=y
        self.frames(1)
        after=self.state(self.p);events=self.p.evaluate('i=>window.__pitchInput.slice(i)',idx)
        r={'actualBefore':camera_pitch(before),'actualAfter':camera_pitch(after),'yawBefore':before['yaw'],'yawAfter':after['yaw'],'dispatchXY':[x,y],'events':events,'playerXYBefore':[before['x'],before['z']],'playerXYAfter':[after['x'],after['z']]}
        r['pitchDelta']=r['actualAfter']-r['actualBefore'];r['actualLockEvents']=sum(e['locked']=='world'and e['trusted'] for e in events)
        assert all(e['trusted'] for e in events),'untrusted event observed during pitch aim'
        self.rows.append(r);return r

    def _recenter(self):
        # If the browser backend clips the synthetic cursor at a viewport edge,
        # emulate the ordinary user releasing pointer lock and recapturing it at
        # the center. Escape/Enter/click are trusted visible UI actions only.
        before=self.state(self.p);self.p.keyboard.press('Escape')
        self.p.wait_for_function("document.pointerLockElement===null",timeout=8000)
        self.p.mouse.move(self.cx,self.cy);self.x=self.cx;self.y=self.cy
        paused=self.p.evaluate("!document.querySelector('#cover').hidden")
        if paused:self.p.locator('#start').press('Enter');self.p.wait_for_function("document.querySelector('#cover').hidden",timeout=15000)
        self._lock();self._move(self.cx,self.cy)
        self.rows[-1]['ordinaryPointerRecenter']={'escapeReleased':True,'resumeViaVisibleStart':bool(paused),'pitchBeforeRecenter':camera_pitch(before)}

    def aim_locked(self,target,tolerance=.045):
        target=max(-1.20,min(1.15,float(target)));first=self.state(self.p);begin=len(self.rows)
        if abs(camera_pitch(first)-target)<=tolerance:
            return {'wanted':target,'actual':camera_pitch(first),'passed':True,'events':[],'source':'no input needed; actual camera already framed'}
        self._lock();self._move(self.cx,self.cy)
        # CDP pointer-lock event movement can follow the last dispatched position
        # or the locked anchor depending on Chromium backend. Observe actual
        # effect and use that to choose the coordinate origin, never assume pitch.
        base=.00032*float(self.p.locator('#sens').input_value());origin='last';failed=0;resets=0
        for i in range(24):
            st=self.state(self.p);now=camera_pitch(st);err=now-target
            if abs(err)<=tolerance:
                return {'wanted':target,'actual':now,'passed':True,'events':self.rows[begin:],'source':'actual trusted pointer lock native aim'}
            dy=int(max(-175,min(175,round(err/base))))
            if not dy:dy=1 if err>0 else -1
            py=(self.y if origin=='last'else self.cy)+dy
            row=self._move(self.cx,py)
            ended=row['actualAfter'];progress=abs(ended-target)<abs(now-target)-.001
            if progress:failed=0
            else:failed+=1;origin='anchor'if origin=='last'else'last'
            if failed>=4:
                if resets>=2:break
                self._recenter();failed=0;resets+=1;origin='last'
        return {'wanted':target,'actual':camera_pitch(self.state(self.p)),'passed':False,'events':self.rows[begin:],'source':'native pointer aim stalled; no direct camera correction attempted'}


    def _release_lock_via_map(self):
        if not self.p.evaluate("document.pointerLockElement?.id==='world'"):return False
        # Native headless CDP absolute mouse motion under lock was actually
        # measured to emit alternating recenter deltas summing to zero. Use an
        # existing visible ordinary UI action that intentionally releases lock,
        # then the game's native unlocked pointer drag (pen/touch), not a JS
        # pointer lock change or hidden camera setter.
        self.p.keyboard.press('m')
        self.p.wait_for_function("document.querySelector('dialog[open]')!==null && document.pointerLockElement===null",timeout=20000)
        self.p.keyboard.press('Escape')
        self.p.wait_for_function("!document.querySelector('dialog[open]')&&document.querySelector('#cover').hidden&&document.pointerLockElement===null",timeout=20000)
        self.frames(1)
        return True

    def _drag(self,dy,mode):
        before=self.state(self.p);idx=self.p.evaluate('window.__pitchInput.length');cx=self.cx;cy=self.cy;ny=max(7,min(self.h-7,cy+int(dy)))
        if self.cdp is None:self.cdp=self.p.context.new_cdp_session(self.p)
        if mode=='pen':
            common={'x':cx,'y':cy,'pointerType':'pen'};self.cdp.send('Input.dispatchMouseEvent',{'type':'mousePressed','button':'left','buttons':1,'clickCount':1,'force':.65,**common})
            try:self.cdp.send('Input.dispatchMouseEvent',{'type':'mouseMoved','button':'none','buttons':1,'force':.65,'x':cx,'y':ny,'pointerType':'pen'})
            finally:self.cdp.send('Input.dispatchMouseEvent',{'type':'mouseReleased','button':'left','buttons':0,'clickCount':1,'x':cx,'y':ny,'pointerType':'pen'})
        else:
            def touch(t,px,py):self.cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[]if t=='touchEnd'else[{'x':px,'y':py,'id':1,'radiusX':2,'radiusY':2,'force':.75}]})
            touch('touchStart',cx,cy)
            try:touch('touchMove',cx,ny)
            finally:touch('touchEnd',cx,ny)
        self.frames(1);after=self.state(self.p);events=self.p.evaluate('i=>window.__pitchInput.slice(i)',idx)
        valid=[e for e in events if e.get('pointerType')==mode and e.get('type')in ('pointermove','touchmove')and e['trusted'] and e.get('locked') is None]
        result={'mode':mode,'actualBefore':camera_pitch(before),'actualAfter':camera_pitch(after),'yawBefore':before['yaw'],'yawAfter':after['yaw'],'dispatchXYfromTo':[[cx,cy],[cx,ny]],'events':events,'actualNativeLookEvents':len(valid),'actualLockEvents':0,'playerXYBefore':[before['x'],before['z']],'playerXYAfter':[after['x'],after['z']]}
        result['pitchDelta']=result['actualAfter']-result['actualBefore'];assert all(e['trusted']for e in events),'untrusted input event observed'
        self.rows.append(result);print('trusted native drag',mode,round(result['actualBefore'],4),'->',round(result['actualAfter'],4),'trusted look events',len(valid),flush=True);return result

    def aim(self,target,tolerance=.045):
        # Cloud ordinary hybrid keyboard + native pen/touch pointer drag. The
        # separate ordinary keyboard focus/W/P smoke proves desktop controls;
        # physical mouse on user hardware remains not tested.
        target=max(-1.20,min(1.15,float(target)));first=self.state(self.p);begin=len(self.rows)
        if abs(camera_pitch(first)-target)<=tolerance:return {'wanted':target,'actual':camera_pitch(first),'passed':True,'events':[],'source':'actual camera already framed'}
        released=self._release_lock_via_map();modes=[self.dragMode]if self.dragMode else ['pen','touch']
        for mode in modes:
            if not mode:continue
            stuck=0
            for _ in range(9):
                now=camera_pitch(self.state(self.p));err=now-target
                if abs(err)<=tolerance:self.dragMode=mode;return {'wanted':target,'actual':now,'passed':True,'events':self.rows[begin:],'source':'actual trusted unlocked native '+mode+' drag (ordinary keyboard+pointer, no game writes)','releasedPointerLockByOrdinaryMap':released,'physicalMouseHardwareTested':False}
                base=.00064*float(self.p.locator('#sens').input_value());dy=round(max(-.38*self.h,min(.38*self.h,err/base)))
                if not dy:dy=1 if err>0 else -1
                row=self._drag(dy,mode);progress=abs(row['actualAfter']-target)<abs(now-target)-.005
                if progress and row['actualNativeLookEvents']>0:stuck=0;self.dragMode=mode
                else:stuck+=1
                if stuck>=2:break
            if self.dragMode==mode:break
        return {'wanted':target,'actual':camera_pitch(self.state(self.p)),'passed':False,'events':self.rows[begin:],'source':'native pen/touch drag failed in cloud; no direct camera correction attempted','releasedPointerLockByOrdinaryMap':released,'physicalMouseHardwareTested':False}
