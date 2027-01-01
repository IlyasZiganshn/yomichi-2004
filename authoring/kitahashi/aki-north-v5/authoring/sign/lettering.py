"""Generate the original Komatsu family sign as relieved glyph meshes, not a flat photograph.
Input: licensed local Noto Serif CJK Bold collection (Japanese index 0), unmodified. TrueType paths are tessellated, retaining holes.
Only derived five glyph contours and text identity ship; no dependency on a full font to rebuild the GLBs.
"""
import json,math,sys,hashlib
from pathlib import Path
from fontTools.ttLib import TTCollection
from fontTools.pens.basePen import BasePen
import numpy as np
if len(sys.argv)!=3:raise SystemExit('lettering.py NotoSerifCJK-Bold.ttc OUTPUT.json')
f=Path(sys.argv[1]);assert hashlib.sha256(f.read_bytes()).hexdigest()=='1505ee3b9c0890fae6302ee0e9c6fd74d690f4a55a6ace1d9944f3f6352d622d'
t=TTCollection(str(f),lazy=True).fonts[0];gs=t.getGlyphSet();mp=t.getBestCmap()
class Pen(BasePen):
 def __init__(self,gs):super().__init__(gs);self.c=[];self.r=[]
 def _moveTo(self,p):self.r=[p]
 def _lineTo(self,p):self.r.append(p)
 def _curveToOne(self,p1,p2,p3):
  p0=np.array(self.r[-1]);p1,p2,p3=map(np.array,[p1,p2,p3]);n=max(2,min(16,math.ceil((np.linalg.norm(p1-p0)+np.linalg.norm(p2-p1)+np.linalg.norm(p3-p2))/34)))
  for u in np.linspace(0,1,n+1)[1:]:self.r.append(tuple((1-u)**3*p0+3*u*(1-u)**2*p1+3*u*u*(1-u)*p2+u**3*p3))
 def _closePath(self):
  r=[]
  for x,y in self.r:
   z=[round(x,3),round(y,3)]
   if not r or z!=r[-1]:r.append(z)
  if r[0]==r[-1]:r.pop()
  self.c.append(r)
 def _endPath(self):self._closePath()
title='小松青果店';out={}
for ch in title:p=Pen(gs);gs[mp[ord(ch)]].draw(p);out[ch]=p.c
Path(sys.argv[2]).write_text(json.dumps({'title':title,'glyph_units_per_em':t['head'].unitsPerEm,'copyright':'SIL OFL 1.1, Noto Serif CJK JP Bold','parent_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'glyphs':out},ensure_ascii=False,separators=(',',':')))
