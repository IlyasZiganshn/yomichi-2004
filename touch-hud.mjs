// Buttons retain their native click/keyboard/assistive behavior. On touch, do not
// rely on browsers synthesizing a click after the player's previous camera swipe.
// Directly invoke the button's existing action on a qualified primary release.
// A compatibility click following the same release must never repeat that action.
export function installTouchHUD(doc=document,now=()=>performance.now()) {
  // A successful action can open a dialog or replace the control. A generated
  // compatibility click then targets its *new* backdrop, not the old button.
  // Intercept that same gesture at the stable document; a new pointerdown always
  // opens a new gesture and must be allowed even when it is less than 800ms later.
  let released=null;
  doc.addEventListener('pointerdown',e=>{if(e.isTrusted)released=null;},true);
  doc.addEventListener('click',e=>{
    if(!released||e.detail===0||now()-released.t>800||Math.hypot(e.clientX-released.x,e.clientY-released.y)>14)return;
    const sameTouch=e.pointerType!=='mouse'&&(e.pointerType==='touch'||e.sourceCapabilities?.firesTouchEvents||!e.pointerType);
    if(sameTouch){released=null;e.preventDefault();e.stopImmediatePropagation();}
  },true);
  const ids=['shot','pause','full','journal','use','start','player-hud','player-cover','map-cover','journal-cover'];
  for(const id of ids) {
    const el=doc.getElementById(id);if(!el)continue;
    let press=null;
    const touch=e=>e.isTrusted&&e.pointerType==='touch'&&e.isPrimary!==false;
    const same=e=>press&&press.id===e.pointerId;
    const motion=e=>{if(same(e)&&Math.hypot(e.clientX-press.x,e.clientY-press.y)>12)press.moved=true;};
    el.addEventListener('pointerdown',e=>{if(touch(e))press={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false};});
    el.addEventListener('pointermove',motion);
    for(const end of ['pointercancel','lostpointercapture'])el.addEventListener(end,e=>{if(same(e))press=null;});
    el.addEventListener('pointerup',e=>{
      if(!touch(e)||!same(e))return;motion(e);const cancelled=press.moved;press=null;
      if(el.disabled||typeof el.onclick!=='function')return;
      const b=el.getBoundingClientRect(),x=e.clientX,y=e.clientY;
      released={t:now(),x,y};
      if(cancelled||x<b.left||x>b.right||y<b.top||y>b.bottom)return;
      el.onclick.call(el,e);
    });
  }
}
