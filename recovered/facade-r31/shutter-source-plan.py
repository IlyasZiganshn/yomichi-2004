from pathlib import Path
import json,math,gzip,struct,hashlib,numpy as np
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
R=Path('r28-architecture');D=Path('facade-r31');records=json.load(open('architecture-r26/source-street-frontages.json'));models={m['id']:m for m in json.load(open(R/'imports/placements.json'))['models']}
cache={}
def decode(mid):
 if mid in cache:return cache[mid]
 m=models[mid];b=gzip.decompress((R/'imports'/m['url'].split('?')[0]).read_bytes());assert hashlib.sha256(b).hexdigest()==m['sourceSha256'];n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);raw=b[28+n:]
 def acc(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];return np.frombuffer(raw,dt,a['count']*{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']],v['byteOffset']+a.get('byteOffset',0)).reshape(a['count'],-1)
 ts=[];ms=[]
 for p in j['meshes'][0]['primitives']:
  T=acc(p['attributes']['POSITION'])[acc(p['indices']).reshape(-1,3)];ts.append(T);ms.extend([j['materials'][p['material']]['name']]*len(T))
 cache[mid]=np.concatenate(ts).astype(float),np.array(ms);return cache[mid]
rows=[]
for q in records:
 h=q['house'];style=h['brief'][0]
 if style not in ('family','machiya'):continue
 T,mat=decode(q['modelId']);a=math.radians(h['yaw']);M=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]);C=np.array([h['centerLocal'][0],h['elevation'],h['centerLocal'][1]]);A=(T-C)@M
 for fac in h['frontAndReturnOpenings']:
  side=fac['side'];story=fac['story']
  if story==0 or side!=q['nearest']['side']:continue
  V=[A,np.stack([-A[:,:,2],A[:,:,1],A[:,:,0]],axis=2),np.stack([-A[:,:,0],A[:,:,1],-A[:,:,2]],axis=2),np.stack([A[:,:,2],A[:,:,1],-A[:,:,0]],axis=2)][side]
  wall=h['bodyDepth']/2 if side%2==0 else h['bodyWidth']/2;U=h['bodyWidth'] if side%2==0 else h['bodyDepth']-.30
  N=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]);norm=np.linalg.norm(N,axis=1)
  mask=(np.max(np.abs(V[:,:,2]-wall),axis=1)<2e-5)&(N[:,2]>.999*norm)&(norm>1e-8)&(np.abs(V[:,:,0].mean(1))<U/2+.01)&((np.char.find(mat,'plaster')>=0)|(np.char.find(mat,'wood-')>=0))
  surface=unary_union([Polygon(t[:,:2])for t in V[mask]if Polygon(t[:,:2]).is_valid])
  for opening in fac['openings']:
   x0,x1,y0,y1,typ=opening
   if typ!='sliding' and typ!='window':continue
   panel=(x1-x0)/2+.055
   if panel<.42 or panel>1.35 or y0+h['elevation']<2.50:continue
   for sign in [-1,1]:
    # Storage case sits on the opaque wall beside a two-leaf window. Keep 15 mm seam/gap.
    lo,hi=(x0-panel-.035,x0-.015)if sign<0 else(x1+.015,x1+panel+.035)
    if lo<-U/2+.06 or hi>U/2-.06:continue
    area=box(lo,y0-.015,hi,y1+.015);coverage=surface.intersection(area).area/area.area
    # Check exact existing source geometry inside case volume just beyond wall; omit all contacts with wall itself.
    inside=np.all((V[:,:,0]>lo+1e-4)&(V[:,:,0]<hi-1e-4)&(V[:,:,1]>y0-.015+1e-4)&(V[:,:,1]<y1+.015-1e-4)&(V[:,:,2]>wall+.002)&(V[:,:,2]<wall+.19),axis=1)
    accepted=coverage>.99999 and not inside.any()
    rows.append({'model':q['modelId'],'house':h['name'],'year':h['constructionYear'],'type':style,'side':side,'story':story,'window':opening,'caseSide':'left'if sign<0 else'right','caseBoundsUV':[lo,y0-.015,hi,y1+.015],'sourcePlaneV':wall,'outerDepth':.19,'opaqueWallCoverage':coverage,'existingSourceFacesStrictlyInsideVolume':int(inside.sum()),'sourceSHA256':models[q['modelId']]['sourceSha256'],'preliminaryAccepted':accepted})
out={'scope':'Source-exact preliminary housing placement; no new geometry, not a full intersection test. Only real opaque wall coverage and source volume interior face check. Need manufacture-accurate original geometry and full triangle/world/nav QA before install.','references':[{'url':'https://www.city.kyoto.lg.jp/sogo/page/0000035741.html','note':'Kyoto city planning report 2000: traditional exterior composition differs with house type, period and neighborhood.'},{'url':'https://www.city.kyoto.lg.jp/tokei/cmsfiles/contents/0000161/161706/kyomachiyadekirukotoshu-R3.pdf#page=55','note':'Exterior wooden rain-shutter storage case mounted on column, exact facade component.'},{'url':'https://www.lixil.co.jp/corporate/csr/report/pdf/tostem/2005-allpages.pdf#page=59','note':'Tostem historical chronology: 1979 Dan insulated rain shutter sash; 1986 aluminum sash and blind shutters.'},{'url':'https://www2.lixil.co.jp/rp/dfw/lixila1330ex/metalproductinfo/ui/drawing/DrawList.aspx?pageFrom=local_category&pgindex=1&shouhinCategory=%E7%AA%93%E3%83%BB%E3%82%B7%E3%83%A3%E3%83%83%E3%82%BF%E3%83%BC&shouhinSeries=%E9%9B%A8%E6%88%B8%E3%82%B5%E3%83%83%E3%82%B7%EF%BC%A4%EF%BD%81%EF%BD%8E%EF%BC%88%E5%86%85%E4%BB%98%EF%BC%89&zumenCategory=%E5%9F%BA%E6%9C%AC%E5%9B%B3','note':'LIXIL DAN historical storage box product drawings with 1974–1981 dated products. No exact product identity claimed.'}],'rows':rows}
(D/'R31-SHUTTER-SOURCE-PLAN.json').write_text(json.dumps(out,indent=2));print('candidate sides',len(rows),'initial support',sum(r['preliminaryAccepted']for r in rows));print([(r['house'],r['side'],r['story'],r['caseSide'],round(r['opaqueWallCoverage'],3),r['preliminaryAccepted'])for r in rows])
