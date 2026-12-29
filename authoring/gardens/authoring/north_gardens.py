"""Aki5 lane extension: part of the same plant source/ABI. Physically keep all root contacts outside the real walked route."""
from pathlib import Path
import json,numpy as np,hashlib
import rail_gardens as rg
P=Path(__file__).resolve().parent.parent
layout=json.load(open(P/'authoring/northlane-layout.json'));p=np.array(layout['walkLoop']);st=p[:-1];en=p[1:];dv=en-st
def nearest(q):
   t=np.clip(np.sum((q-st)*dv,axis=1)/np.sum(dv*dv,axis=1),0,1);p=st+t[:,None]*dv;d=np.linalg.norm(q-p,axis=1);idx=np.argmin(d)
   return float(d[idx]),p[idx]
# Corrected existing positions for the new junction layout. Others remain unchanged.
rg.specs[2].update(root=(6.38,.033,-40.06),wallx=5.63,wallside=-1,capY=0.0)
rg.specs[6].update(root=(-16.56,-.04,-44.35),wallx=-15.70,wallside=1,capY=0.0)
rg.specs.extend([
dict(name='Loop Tada | Japanese maple at family side garden',root=(6.80,.014,-52.60),H=4.91,rad=.148,first=1.33,sp='momiji',arms=[(7,1.46,.86),(86,1.45,.87),(166,1.71,.74),(239,1.21,.92),(307,.77,1.03)],wallx=6.65,wallside=-1,capY=0.0),
dict(name='Loop weaver | garden keyaki just behind eaves',root=(-21.90,-.04,-56.31),H=6.86,rad=.253,first=2.21,sp='keyaki',arms=[(11,1.72,.88),(92,1.61,.95),(157,1.92,.82),(241,1.80,.90),(301,.88,1.04)],wallx=-21.13,wallside=1,capY=4.60),
dict(name='Loop raised beds | small green momiji by garden entrance',root=(-9.64,.011,-50.04),H=4.11,rad=.132,first=1.35,sp='momiji',arms=[(38,1.09,.85),(114,1.14,.80),(196,1.29,.87),(278,1.18,.78),(330,.77,1.04)],wallx=-9.64,wallside=-1,capY=0.0),
dict(name='Loop Komatsu | young broad maple outside fruit shop side',root=(2.86,.016,-65.32),H=4.15,rad=.141,first=1.27,sp='momiji',arms=[(45,1.11,.73),(124,.97,.85),(206,1.16,.95),(278,1.30,.81),(337,.74,1.04)],wallx=1.5,wallside=-1,capY=4.36),
dict(name='Loop old bungalow | mature keyaki beyond tiled roof',root=(-15.86,-.04,-69.88),H=6.52,rad=.253,first=2.10,sp='keyaki',arms=[(8,1.58,.88),(79,1.36,.98),(166,1.95,.81),(238,1.56,.85),(302,1.51,.94)],wallx=-14.29,wallside=1,capY=4.30),
dict(name='Loop distant home | late summer green cherry',root=(-5.78,-.04,-76.40),H=7.45,rad=.245,first=2.24,sp='sakura',arms=[(15,1.72,.76),(89,2.13,.92),(169,1.72,.84),(227,1.91,.80),(315,1.66,.97)],wallx=-4.7,wallside=1,capY=4.85)])
# Reuse the original geometry generation and only alter side-bed positions that would now cross a new lane.
import inspect
src=inspect.getsource(rg.main)
src=src.replace("(-12.8,-40.21,-11.2,-37.79,.014,'West home rear garden bed')","(-18.25,-43.70,-16.62,-41.53,.014,'West home rear garden bed clear of loop')").replace("(-11.85,-39.69,.028,.96)","(-17.92,-43.22,.028,.96)").replace("(-11.76,-38.22,.028,1.12)","(-17.11,-41.92,.028,.9)").replace("(-12.2,-38.98,.03,.84)","(-17.55,-42.52,.03,.84)")
src=src.replace("(1.94,-42.48,3.91,-38.12,.052,'Rear apartment planted private soil strip')","(6.18,-40.71,7.48,-38.36,.033,'Rear apartment relocated planted side garden')")
for old,new in [
("(2.66,-38.55,.065,1.02)","(7.10,-38.76,.046,.81)"),("(3.48,-40.01,.065,.76)","(7.16,-40.17,.046,.64)"),("(2.26,-41.94,.065,.77)","(6.74,-40.50,.046,.51)"),
("(3.65,-38.33,.065,.83)","(6.69,-38.55,.046,.71)"),("(2.62,-40.03,.065,.73)","(6.91,-39.49,.046,.61)"),("(3.55,-42.16,.065,.73)","(7.31,-38.81,.046,.55)")]:src=src.replace(old,new)
src=src.replace("    rm=['Back garden",'''    for a in [(5.68,-53.56,8.32,-51.45,.014,'Tada private side garden'),(-10.00,-51.02,-9.29,-49.21,.016,'Loop raised-bed access planting'),(2.30,-66.17,3.64,-64.63,.019,'Komatsu fruit shop side maple soil pocket'),(-17.25,-47.25,-15.92,-45.32,.008,'North west lane setback garden')]:border(*a)
    for ii,(x,z,y,H) in enumerate([(7.7,-52.06,.027,.74),(6.03,-51.88,.027,.68),(-9.52,-49.34,.029,.54),(3.25,-65.93,.031,.63),(2.48,-65.44,.031,.55),(-16.89,-47.02,.021,.81),(-16.23,-45.75,.021,.69)]):aucuba(x,z,y,H,70+ii)
    for ii,(x,z,y,H) in enumerate([(6.21,-53.12,.027,.63),(7.91,-53.02,.027,.86),(-9.76,-50.89,.029,.59),(3.40,-64.96,.031,.61),(-16.80,-46.11,.021,.72)]):fatsia(x,z,y,H,70+ii)
    rm=['Back garden''')
src=src.replace("    rm+=['R17 mature",'''    rm+=['R16 end garden soil','R16 end garden stone','R16 end garden treeBed']
    rm+=['R17 mature''').replace("P/'rail-gardens.json'","P/'rail-gardens-loop.json'")
# Prevent low branches from extending into the exactly walked 4.9m lane. For roots and solid
# trunk mesh, no geometry is moved if the trunk is already clear.
orig=rg.face
def safe_face(v,col,name,uv,role):
   if role in (180,181,182,183,184,185,186,187):
       v=[p.copy()for p in v]
       for a in v:
           if name.startswith('Loop Tada') and a[2]<-54.35 and a[1]<5.16:a[2]=-54.35-.12*(1-np.exp(-(-54.35-a[2])/.21))
           if a[2]>-36.4 or a[1]>=2.88:continue
           dd,q=nearest(a[[0,2]])
           if dd<2.79 and dd>.03:
               a[[0,2]]=q+(a[[0,2]]-q)*2.79/dd
   orig(v,col,name,uv,role)
# Change all emitters (including generated bark) in the coordinated loop version only.
rg.face=safe_face;rg.bg.face=safe_face
exec(compile(src,'north-layout','exec'),rg.__dict__)
rg.main()
