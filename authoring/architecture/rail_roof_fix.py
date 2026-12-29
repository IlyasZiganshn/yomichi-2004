"""Aki3.1: remove only obsolete roof of demolished R13 eastern store; solid, correct retained independent far R19."""
import json,os,gzip,hashlib
from pathlib import Path
import rail_court as R
from build_street import box,quad,face
S=R.S;D=Path(__file__).resolve().parent
def go():
 old=json.load(open(D/'rail-court.json'));S.G.clear();S.cut.clear();S.panes.clear()
 R.lot('Kosen east | sheet-metal repair works',7.14,-32.25)
 c=-.61;r=2.69;f=-.03;b=5.26
 def skin(n,l,r,v,w,h0,h1,depth):
  quad(n+' corrugated sheet top',(l,v,h0),(r,v,h0),(r,w,h1),(l,w,h1),156)
  quad(n+' continuous light-coloured interior soffit',(l,w,h1-depth),(r,w,h1-depth),(r,v,h0-depth),(l,v,h0-depth),140)
  quad(n+' outer front drip board',(l,v,h0-depth),(r,v,h0-depth),(r,v,h0),(l,v,h0),138)
  quad(n+' back edge',(l,w,h1),(r,w,h1),(r,w,h1-depth),(l,w,h1-depth),138)
  for x,xout in [(l,-.038),(r,.038)]:
   quad(n+' weather sealed side barge',(x,v,h0),(x,w,h1),(x,w,h1-depth),(x,v,h0-depth),138)
 def infill(n,x,out):
  # Enclose ALL volume up to underside, including the previously missing 12cm at the rafter plate.
  for X,sgn in [(x+out/2,1),(x-out/2,-1)]:
   P=[(X,f-.12,2.92),(X,2.70,2.92),(X,2.70,3.59),(X,f-.12,3.015)]
   if sgn*(1 if out>0 else -1)<0:P=P[::-1]
   face(n+' cement-board sheathing '+str(sgn),P,140)
  for v,H in [(f-.12,3.015),(2.70,3.59)]:box(n+' real end plate',x-.032,v-.027,2.917,x+.032,v+.027,H,135)
  box(n+' structural wallhead',x-.061,f+.02,2.889,x+.061,2.66,2.96,135)
 skin('front pitched sheet assembly',c-.19,r+.17,f-.35,2.67,3.08,3.67,.076)
 skin('rear pitched sheet assembly',c-.19,r+.17,2.69,b+.16,3.12,2.99,.068)
 for x,out in [(c-.068,-.07),(r-.056,.07)]:infill('side roof enclosed',x,out)
 for x in [c+.018,c+1.10,r-1.13,r-.10]:box('bolted purlin heel',x-.032,f+.09,2.958,x+.032,f+.22,3.019,137)
 old['geo']=[g for g in old['geo']if g[3]not in{'Kosen east | sheet-metal repair works | main lean roof sunset slope','Kosen east | sheet-metal repair works | main lower roof','Kosen east | sheet-metal repair works | shed triangular end infill'}]+S.G
 raw=os.environ.get('YOMICHI_R21_SCENE',D.parents[1]/'sources/r21-scene.json.gz')
 src=json.load(gzip.open(raw,'rt'));removed={g[3]for g in src['geo'] if g[3].startswith('R20 close east shed ')}
 old['removeObjects']=sorted(set(old['removeObjects'])|removed);old['provenance']+=' Aki3.1 enclosed sawtooth front and rear skin; removed nine overlapping R20 close east shed closure meshes. Separate geographically distant R20 end family wing belongs to retained R19 eastern family house and stays.'
 p=D/'rail-court-v2.json';p.write_text(json.dumps(old,ensure_ascii=False,separators=(',',':')));print(len(old['geo']),len(removed),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=='__main__':go()
