"""Independent actual full-world source check. Rebuild each retained tree from the delivered GLBs, compare against all surviving native/import geometry and the other NEW canopies; do not rely on the solver's original constraints."""
from pathlib import Path
import numpy as np,sys,json,struct,subprocess,tempfile,hashlib
from geometry import readmesh,transform,enclosure
D=Path(__file__).resolve().parents[1]
def run(raw,kit,bake,delta,target):
 data=json.loads(delta.read_text());g=json.loads((raw/'imports/placements.json').read_text());catalog={v['id']:raw/'imports'/v['url']for v in g['models']};catalog.update({v['id']:D/'pack'/v['url'] for v in data['models']});d=data['rows'];meta=json.loads((bake/'capture-input.json').read_text());tri=np.memmap(bake/'mixed.f32','<f4','r').reshape(-1,12)[:,:9].reshape(-1,3,3);f=np.memmap(bake/'face-info.bin',dtype=np.dtype([('mi','<i4'),('rest','u1',72)]),mode='r')['mi'];mat=meta['materialNames'];pos=0;BG=[];newgeom=[];b0={};label={r['old']['landmark']:r['id'] for r in d};dtype=np.dtype([('p','<f4',(3,3)),('id','<i4')]);
 def layer(u,t):a=np.zeros(len(u),dtype);a['p']=u;a['id']=t;return a
 for n,nTri in meta['byModel'].items():
  ins=[r for r in g['instances']if r['model']==n]; sl=slice(pos,pos+nTri);pos+=nTri;groups=[] 
  if any(a.get('landmark') in label for a in ins):
   assert nTri%len(ins)==0;hop=nTri//len(ins)
   for ii,o in enumerate(ins):groups.append((slice(sl.start+ii*hop,sl.start+(ii+1)*hop),label.get(o.get('landmark'))))
  else:groups=[(sl,None)]
  for seg,k in groups:
   t=tri[seg]
   if k is not None:
    ty=np.array([int(('leaf'in mat[u].lower()or'leaves'in mat[u].lower()))for u in f[seg]]);b0[k]=layer(t,ty);continue
   lo=t.min(1);hi=t.max(1);ok=(hi[:,0]>-12)&(lo[:,0]<12)&(hi[:,2]>-22)&(lo[:,2]<22)&(hi[:,1]>.3)&(lo[:,1]<15); 
   if ok.any():BG.append(layer(t[ok],0))
 old=b0;tmp=tempfile.TemporaryDirectory();T=Path(tmp.name);p=T/'proof';subprocess.run(['g++','-std=c++17','-O3','-w',str(D/'authoring/clear-doors.cpp'),'-o',str(p)],check=True)
 modern={}
 for row in d:
  o=row['new'];gg=transform(readmesh(catalog[o['model']],kit),o,kit);modern[row['id']]=np.concatenate([layer(u,int('leaf'in nm.lower()or'leaves'in nm.lower()))for u,nm in gg]);
 out={'nativeDigest':meta['inputDigest'],'retainedStaticTrianglesInDistrictRectangle':sum(len(x)for x in BG),'heightFilter':'exact finite triangle tests: .65m to canopy; actual soil and separate near-root sections checked by substrate measurements','worldPrisms':'1.72m-wide boulevard corridor at y .20..1.82; actual shop/home threshold approach and central sign 3D boxes in clear-doors.cpp. All leaf cards conservatively treated as solid incl transparent texels.','results':{}}
 layers=np.concatenate(BG)
 for tag,collection in [('before',old),('after',modern)]:
  out['results'][tag]={}
  for k,v in collection.items():
   born=v['p'];low=born.min((0,1));high=born.max((0,1));sl=np.all(layers['p'].max(1)>=low,axis=1)&np.all(layers['p'].min(1)<=high,axis=1);bg=np.concatenate([layers[sl]]+[c for h,c in collection.items()if h!=k]);fn=T/'scene.bin'
   with fn.open('wb')as fp:fp.write(struct.pack('<ii',len(bg),len(v)));bg.tofile(fp);v.tofile(fp)
   res=subprocess.check_output([str(p),str(fn),'0','0','0'],input='0 0 1 1 1 0 0 1\n',text=True);r=list(map(int,res.split()));out['results'][tag][k]={'boundsM':[low.round(4).tolist(),high.round(4).tolist()],'woodContactPairsOrPrismFaces':r[0],'foliageContactPairsOrPrismFaces':r[1],'measuredTriangles':len(v),'broadPhaseSceneTriangles':len(bg)};print(tag,k,r[:2],flush=True)
 target.write_text(json.dumps(out,indent=2));return out
if __name__=='__main__':
 run(*map(Path,sys.argv[1:]))
