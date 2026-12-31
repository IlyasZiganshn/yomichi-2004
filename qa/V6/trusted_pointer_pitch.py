"""Ordinary first-person pitch via trusted browser pointer events only.
This controller writes no game state, never injects a DOM event, never invokes QA,
never changes renderer/clock. It closes the loop on the observed WebGL camera.
Actual Chromium calibration must pass before the full ordinary tour can use it.
"""
import math

# Native observer only: Playwright delivered events still enter the real source
# `mousemove`/pointer lock handler. Keep actual event movement and trust in QA.
EVENT_WITNESS="""(()=>{window.__pitchInput=[];document.addEventListener('mousemove',e=>{window.__pitchInput.push({dx:e.movementX,dy:e.movementY,clientX:e.clientX,clientY:e.clientY,screenX:e.screenX,screenY:e.screenY,trusted:e.isTrusted,locked:document.pointerLockElement?.id||null})},true);})();"""

def camera_pitch(s):
    f=s['fw'];assert f is not None and len(f)==3
    return math.asin(max(-1.,min(1.,f[1]/math.sqrt(sum(v*v for v in f)))))

class TrustedPitch:
    def __init__(self,page,state,frames):
        self.p=page;self.state=state;self.frames=frames
        self.w=page.viewport_size['width'];self.h=page.viewport_size['height'];self.cx=round(self.w*.5);self.cy=round(self.h*.5)
        self.x=self.cx;self.y=self.cy;self.synced=False;self.rows=[]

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

    def aim(self,target,tolerance=.045):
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
