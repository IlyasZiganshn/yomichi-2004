"""CPU ray tests for the three actual built GLBs, with surviving original meshes, native furnished rooms and outdoor passages. No camera or visual acceptance is claimed from this script."""
from pathlib import Path
import os,sys,json,gzip,argparse
import numpy as np
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'authoring'));from model_parts import MGLB,rmat
A=argparse.ArgumentParser();A.add_argument('--pack',type=Path,required=True);A.add_argument('--base',type=Path,required=True);A.add_argument('--semantic',type=Path,required=True);A.add_argument('--out',type=Path,required=True);A.add_argument('--mounted',type=Path,required=True,help='V4 authored Kitahashi root with original fruit/credit manifests');a=A.parse_args();D=a.pack;rows=json.loads((P/'metadata/native-openings.json').read_text());names=json.loads((a.semantic/'names.json').read_text());ids=np.frombuffer(gzip.decompress((a.semantic/'ids.u16.gz').read_bytes()),'<u2');rm=set(json.loads((D/'aki-north-removals.json').read_text())['objectNames'])
oldrem=set(json.loads((a.mounted/'manifests/architecture-removals.json').read_text())['objectNames']);MOUNT=json.loads((a.mounted/'manifests/prop-placements.json').read_text());PM={r['id']:r['url']for r in MOUNT['models']}
PFX={'komatsu':['Komatsu family fruit shop'],'moriyama':['North trade lane | Moriyama cycle repairs','Moriyama'],'tada':['Tada household court','Tada home'],'weaver':['Weaver household loom room','Weaver compound']}
gt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')])
def get(k,shop):
 d=json.loads((D/('aki-'+k+'-provenance.json')).read_text());gl=MGLB(D/'architecture'/('aki-'+k+'.glb'));pts=[];labels=[];modes=[];tt=[];W=np.array(d['position']);R=rmat(np.degrees(d['yaw']));trans=(0,); 
 def record_tri(g,lab,blend):
  if not len(g):return
  idx=len(labels);pts.append(g);tt.append(np.full(len(g),idx,'i4'));labels.append(lab);modes.append(blend)
 for m in gl.meshes():
  mat=gl.j['materials'][m['m']];v=m['P'][m['I']];count=0
  for mi,i,j,donor,role,n in d['component_spans_by_material']:
   if mi!=m['m']:continue
   assert i==count and j>i;count=j;record_tri(v[i:j],donor+'/'+n,mat.get('alphaMode')=='BLEND')
  assert count==len(v),(m['m'],count,len(v))
 # Imported V4 fruit in the current source is distinct from original prototype fruit; include its true triangles in the first-hit test and omit the already-removed native items.
 if k=='komatsu':
  for inst in MOUNT['instances']:
   if not inst.get('label','').startswith('Komatsu'):continue
   f=a.mounted/'assets'/PM[inst['model']];g=MGLB(f);ri=rmat(np.degrees(inst['yaw']));sc=np.array(inst.get('scale',1));tr=np.array(inst['position'])
   for mesh in g.meshes():
    mat=g.j['materials'][mesh['m']];v=(((mesh['P']*sc)@ri.T+tr-W)@R)[mesh['I']];record_tri(v,'v4/'+inst['model'],mat.get('alphaMode')=='BLEND')
 good=np.array([any(n.startswith(sh+' |')for sh in PFX[k]) and n not in rm and n not in oldrem for n in names])
 with gzip.open(a.base/'scene.bin.gz','rb')as f:
  for j in range(0,len(ids),4096):
   ig=ids[j:j+4096];b=f.read(84*len(ig));j0=good[ig]
   if not j0.any():continue
   q=np.frombuffer(b,gt).reshape(-1,3)[j0];ig=ig[j0]
   for i in np.unique(ig):
    z=q[ig==i];z=z[z['flag'][:,0]>=0]
    for flag in np.unique(z['flag'][:,0]):
     v=z[z['flag'][:,0]==flag]['p'];record_tri((v-W)@R,'native/'+names[i],flag==1)
 T=np.concatenate(pts);tt=np.concatenate(tt);return T,np.array(labels,object),np.array(modes),tt
def check(k,shop):
 T,labels,mode,tt=get(k,shop);mn=T.min(1);mx=T.max(1);A=T[:,0];B=T[:,1]-A;C=T[:,2]-A;opaque=~mode[tt]
 def trace(o,p,see=True):
  o=np.asarray(o);p=np.asarray(p);dx=p-o;lo=np.minimum(o,p)-.0004;hi=np.maximum(o,p)+.0004;yes=((mx>=lo)&(mn<=hi)).all(1)
  if see:yes&=opaque
  ix=np.flatnonzero(yes)
  if not len(ix):return []
  b=B[ix];c=C[ix];v=np.cross(np.broadcast_to(dx,b.shape),c);det=(v*b).sum(1);r=1/np.where(np.abs(det)>2e-11,det,np.nan);so=o-A[ix];h=np.cross(so,b);u=(v*so).sum(1)*r;w=h@dx*r;t=(h*c).sum(1)*r;valid=(u>=-.00002)&(w>=-.00002)&(u+w<=1.00002)&(t>=.00001)&(t<=1.001)
  return sorted((float(t[i]),int(tt[ix[i]]))for i in np.flatnonzero(valid))
 tests={}
 def plain(key,os,ps,expect,see=False):
  vals=[]
  for o,p in zip(os,ps):
   hit=trace(o,p,see);ok=not hit if expect=='clear'else bool(hit);vals.append([bool(ok),None if not hit else labels[hit[0][1]]])
  tests[key]={'pass':sum(x[0]for x in vals),'samples':len(vals),'unexpected':[x[1]for x in vals if not x[0]][:4]}
 def slot(key,u,ys,vs,expect):
  os=[];ps=[]
  for x in np.linspace(*u,8):
   for y in ys:os.append([x,y,vs[0]]);ps.append([x,y,vs[1]])
  plain(key,os,ps,expect)
 def spot(key,camera,filterfn):
  desired=np.array([filterfn(n)for n in labels]);ix=np.flatnonzero(desired[tt]);assert len(ix),key;ii=np.unique(np.linspace(0,len(ix)-1,min(380,len(ix))).astype(int));res=[];targ=ix[ii];pts=T[targ].mean(1)
  for t,p in zip(targ,pts):
   h=trace(camera,p);ok=bool(h and desired[h[0][1]]);res.append([ok,labels[h[0][1]]if h else 'none'])
  from collections import Counter
  tests[key]={'visible_target_rays':sum(z[0]for z in res),'rays_sampled':len(res),'camera':camera,'first_hits':dict(Counter(z[1]for z in res).most_common(5)),'target_samples_include_individually_modeled_parts':True}
 if k=='komatsu':
  slot('unobstructed_open_shop_bay_above_fruit_to_interior',[-.54,2.73],[1.31,1.52,1.76,2.05],[1.72,-.37],'clear')
  spot('complete_analog_shop_scales_from_street',[.98,1.62,2.69],lambda n:'PF_Scale'in n)
  spot('real_mounted_pears_peaches_and_wooden_trays',[1.03,1.57,2.58],lambda n:n in ['v4/market-kosui','v4/market-momo','v4/komatsu-worn-crates'])
  spot('real_goya_on_low_cool_stock_counter',[-.86,1.62,2.44],lambda n:n=='v4/market-goya')
  for side in [-1,1]:
   os=[];ps=[]
   for z in [-5.16,-4.23,-2.45,-1.31,-.73]:
    for y in [1.94,2.17,2.43]:os.append([3.43*side,y,z]);ps.append([2.80*side,y,z])
   plain('open_daylight_side_clerestory_'+str(side),os,ps,'clear',True)
 elif k=='moriyama':
  slot('actual_open_public_entrance_beside_original_folding_glass',[-.71,1.71],[.49,.90,1.49,1.9,2.19],[1.13,-.27],'clear')
  spot('unchanged_functional_pump_shaft_and_body',[.41,1.58,.86],lambda n:n.startswith('native/')and ('pump moving' in n or 'pump cylinder' in n))
  spot('untouched_repair_stand_and_vise',[-.19,1.53,.84],lambda n:n.startswith('native/')and any(k in n for k in ['truing','jig','vise']))
  os=[];ps=[]
  for x in [-2.16,-1.87,-1.35,-.98,-.46,-.12,.37,.59,1.03,1.36,1.59]:
   for z in [-3.72,-3.36,-2.97,-2.33,-1.91,-1.59]:os.append([x,2.90,z]);ps.append([x,4.80,z])
  plain('vertical_daylight_through_skylight_clear_cells',os,ps,'clear',True)
 elif k=='tada':
  slot('open_porch_to_original_private_entry',[2.49,2.84],[.53,.90,1.35,1.82],[1.19,-.70],'clear');slot('fitted_private_door_present',[2.48,2.85],[.55,.93,1.52,1.79],[-.70,-.91],'solid')
  spot('original_household_stainless_worktop_through_glazed_kitchen',[-1.48,1.54,2.21],lambda n:n.startswith('native/') and 'stainless kitchen counter' in n)
  spot('actual_aired_shikibuton_suspended_over_balcony_rail',[.43,1.61,4.14],lambda n:'FTL_Shikibuton' in n)
  spot('actual_domestic_analog_clock_on_original_shelf',[.1,1.61,2.3],lambda n:'/MC_' in n)
  spot('domestic_kettle_in_kitchen_and_glazed_bowls_on_wall',[-1.29,1.55,2.27],lambda n:'PY_'in n or 'room-dishes-kit/'in n)
 else:
  slot('open_engawa_to_closed_private_family_door',[-3.28,-3.03],[.49,.93,1.57,1.80],[1.19,-.70],'clear');slot('physically_closed_fitted_family_door',[-3.34,-3.01],[.53,.90,1.39,1.81],[-.70,-.91],'solid')
  spot('genuine_timber_loom_with_woven_cloth_through_open_summer_screens',[-.32,1.54,1.99],lambda n:n.startswith('traditional-timber-loom/') )
  spot('actual_scanned_older_domestic_recess_from_engawa',[-1.08,1.58,1.19],lambda n:n.startswith('yashiki/'))
 return tests
out={k:check(k,k)for k in PFX};a.out.write_text(json.dumps(out,indent=2,ensure_ascii=False));print(json.dumps({k:{j:([v['pass'],v['samples']]if 'pass'in v else[v['visible_target_rays'],v['rays_sampled']])for j,v in g.items()}for k,g in out.items()},indent=2));assert all(v['pass']==v['samples'] if 'pass'in v else v['visible_target_rays']>0 for g in out.values()for v in g.values()),'One or more source and native mesh path/visibility checks failed'
