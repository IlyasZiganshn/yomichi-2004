"""Decode city road polygons with GDAL, retaining only geometry and source GML IDs. The tile MVT is read in its real z/x/y hierarchy."""
import os,math,hashlib,json,sys,urllib.request,concurrent.futures
from pathlib import Path
H=Path(os.environ['YOMI_HORIZON_WORK']);D=H/'source';A=6378137.;L0,B0=135.7756,35.0035
def tile(x,z,L=16):
 lon=L0+x/(111319.5*math.cos(math.radians(B0)));lat=B0-z/110940;n=2**L;return int((lon+180)/360*n),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)*n/2)
def get(arg):
 t,b=arg;i,j=t;url=b.format(z=16,x=i,y=j);p=D/'16'/str(i)/(str(j)+'.mvt');p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():
  with urllib.request.urlopen(url,timeout=30)as r:p.write_bytes(r.read())
 return {'file':str(p.relative_to(D)),'url':url,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def run():
 from osgeo import ogr
 lock=json.load(open(D/'road-lock.json'));base=lock['source'];tiles=[tuple(map(int,[Path(e['file']).parent.name,Path(e['file']).stem])) for e in lock['tiles']];urls=[]
 with concurrent.futures.ThreadPoolExecutor(3)as e:urls=list(e.map(get,[(t,base['url'])for t in tiles]))
 assert [x['sha256']for x in urls]==[e['sha256']for e in lock['tiles']]
 out=[]
 for v in urls:
  p=D/v['file'];ds=ogr.Open(str(p));l=ds.GetLayer(0)
  for f in l:
   g=f.GetGeometryRef();pieces=[g]if g.GetGeometryName()=='POLYGON'else[g.GetGeometryRef(i)for i in range(g.GetGeometryCount())];r=[]
   for a in pieces:
    poly=[]
    for ix in range(a.GetGeometryCount()):
     ring=a.GetGeometryRef(ix);q=[]
     for x,y,*_ in ring.GetPoints():
      lon=math.degrees(x/A);lat=math.degrees(2*math.atan(math.exp(y/A))-math.pi/2);q.append([(lon-L0)*111319.5*math.cos(math.radians(B0))*(1+.00335*math.sin(math.radians(B0))**2),(B0-lat)*110940])
     if len(q)>=3:poly.append(q)
    if poly:r.append(poly)
   if r:out.append({'id':f.GetField('gml_id'),'p':r,'tile':v['file']})
 (D/'road-lock.json').write_text(json.dumps({'source':base,'tiles':urls},ensure_ascii=False,indent=2));(H/'roads.json').write_text(json.dumps(out,separators=(',',':')));print(len(out),[q['file']for q in urls])
if __name__=='__main__':run()
