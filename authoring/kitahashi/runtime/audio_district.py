"""Connect existing independently licensed field recordings to additional actual
neighbourhood positions; no new unsupported sounds or music. 3D emitters are
quietly culled beyond range and staggered in recorded time."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
a=" loop('vending','fridge',src.vending,1.25,.40,exterior,1.85);"
b=a+'''
 // Different tree groups in the original rail/residential district and new arcade.
 // Phases and near-field gains differ, not doubled mono ambience at the listener.
 const extra=[
  ['north-canopy','leaf',[-6.95,3.6,-58.72],4.5,.24,1.8],
  ['north-cicada','cicada',[2.86,3.7,-65.32],5.8,.36*g,9.3],
  ['south-garden','cicada',[16.55,4.2,31.18],5.5,.35*g,6.2],
  ['arcade-edge','leaf',[29.8,3.2,10.9],6.4,.24,12.2],
  ['eastern-cicada','cicada',[56.95,4.2,35.9],6.8,.32*g,18.6],
  ['eastern-leaf','leaf',[42.2,4.5,10.2],6.2,.22,8.9],
  ['kitahashi-vending','fridge',[43.12,.72,21.83],1.15,.37,7.9],
  ['shop-unit','ac',[35.2,2.5,27.85],1.3,.24,10.4]
 ];
 for(const [id,key,pos,ref,amp,offset] of extra){const dis=Math.hypot(loc.x-pos[0],loc.z-pos[2]),fade=clamp((42-dis)/10,0,1);if(fade>.001)loop(id,key,pos,ref,amp*fade,exterior,offset);else removeLoop(id)}
'''
assert s.count(a)==1;s=s.replace(a,b)
s=s.replace("let d=newRoom?.25+.75*depth:0;","let d=newRoom==='merchant'?clamp(.28+(20.0-loc.z)*.18,.28,.88):newRoom?.25+.75*depth:0;")
p.write_text(s)
