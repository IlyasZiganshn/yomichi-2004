from modelio import *
import collections
# All exported fronts face +Z and their nose is on z=0; rotated instances are placed by their leading eave/stoop, not centre.
v=[
('house2',[-3.82,.073,-15.47],90,[1,1,1],'W4 two-story lived-in home'),
('house1',[-4.10,.07,-21.26],90,[.88,1,.88],'W5 family residence'),
('machiya',[4.30,.08,-13.88],-90,[.92,1,.95],'E4 timber residence'),
('house3',[5.17,.07,-20.955],-90,[.61,1,.75],'E5 glass and concrete studio'),
('flowers',[9.85,.09,20.82],0,[.95,.89,.93],'Corner florist below the apartments'),
('store',[24.95,.075,21.05],0,[1.03,.93,.93],'Narrow Showa street cafe'),
('house1',[31.45,.075,18.99],0,[1.04,1,1],'Residence behind historic tobacco counter'),
('kyorest',[40.47,.075,21.05],0,[1.,1,1],'Family restaurant and noren'),
('kyomanga',[49.42,.075,20.97],0,[1,1,1],'2004 manga reading cafe'),
('chuo',[57.16,.075,20.95],0,[1,1,1],'Restored merchant house'),
('kyodojo',[25.9,.075,26.80],180,[.95,1,.92],'Neighborhood dojo'),
('heiwa',[35.2,.075,26.94],180,[.94,.98,.89],'Old shopping arcade food counter'),
('apartments',[35.2,.075,30.39],180,[.72,1,.82],'Rented apartments above and behind the old arcade'),
('timber',[42.47,.075,26.95],180,[1.07,1,.95],'Two-storey wooden merchant shop'),
('takeout',[48.72,.075,26.92],180,[1.06,1.12,1],'Wooden food counter and open lunch window'),
('village',[56.70,.075,26.82],180,[.91,1,.95],'Former timber village workshop'),
('inn',[63.57,.08,24.18],-90,[1.24,1.25,1.15],'Old inn terminating the eastern street'),
('house2',[-18.1,.1,24.14],90,[1.18,1.08,1.1],'Western end view: neighboring lane'),
('apartments',[8.4,.10,37.2],180,[.80,.97,.81],'Residential silhouette beyond former yards'),
]
def pose(q):return round(float(q),3)
def write():
 sels=[t for t in v if (QA/(t[0]+'-ready.json')).exists()];files=sorted(set(t[0]for t in sels)); models=[{'id':'arch-'+k,'url':'architecture/'+k+'.glb'} for k in files];inst=[];walls=[];walk=[];proofs=[]
 for k in files:
  q=json.loads((QA/(k+'-ready.json')).read_text());proofs.append(q)
 for k,pos,deg,sz,label in sels:
  q=json.loads((QA/(k+'-ready.json')).read_text());lo,hi=np.array(q['bounds_min'])*sz,np.array(q['bounds_max'])*sz;d=hi-lo;d[[0,2]]*=.86 if k=='flowers' else .88 if k in ['chuo','kyorest','kyomanga','kyodojo','takeout','inn','village','timber'] else .93; c=(lo+hi)/2;center=rmat(deg)@c+pos;dw,dd=(d[2],d[0]) if abs(deg)==90 else (d[0],d[2]);w=[pose(center[0]),pose(center[2]),pose(dw),pose(dd),pose(d[1]),pose(pos[1]),'Licensed building: '+label];walls.append(w)
  inst.append({'model':'arch-'+k,'position':pos,'yaw':math.radians(deg),'scale':sz,'label':label})
 # Main-street legacy houses and their collision volumes must be removed along with new placements; do not remove working interiors/gardens.
 rr=json.load(gzip.open(SITE_PATH/'sources/r21-scene.json.gz'));remove=sorted({r[3]for r in rr['geo'] if any(r[3].startswith(s+' ')for s in ['W4','W5','E4','E5'])}); cuts=[s+' fenced residence volume'for s in ['W4','W5','E4','E5']]
 for name,d in [('placements',{'models':models,'instances':inst}),('geometry-changes',{'removeObjects':remove,'removeCuts':cuts,'cut':walls,'extraWalk':walk}),('provenance',{'title':'Yomichi CC BY architectural and photographic assets','license_text':'https://creativecommons.org/licenses/by/4.0/','models':proofs})]: (OUT/(name+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2))
 credits=['YOMICHI 2004 – architectural models','Source models are licensed individually, predominantly CC BY 4.0. No authors endorse this adaptation.','Modifications: standardized metric origins, placement, textures, materials and optimized geometry.']
 for q in proofs:credits+=['',f"{q['name']} — {q['author']} ({q['author_url']})",q['page'],q['license']['url'].replace('http:','https:')]
 credits+=['','Additional CC0 scanned materials: Poly Haven (https://polyhaven.com/license). See materials.json.','Asset subset distributed from Allen Institute for AI, Objaverse (ODC-By 1.0 dataset), https://huggingface.co/datasets/allenai/objaverse. Underlying assets retain their individual CC BY licenses.'];(OUT/'CREDITS.txt').write_text('\n'.join(credits)+'\n')
 refs={x for q in proofs for x in q.get('texture_sources',[])};allm=[] 
 for path in [SITE_PATH/'authoring/architecture/scan-manifest.json',SITE_PATH/'authoring/architecture/next-materials/manifest.json']:
  allm.extend(j for j in json.loads(path.read_text()) if j.get('id') in refs)
 (OUT/'materials.json').write_text(json.dumps(allm,indent=2));print('packed',len(models),len(inst),sum(x['adapted_bytes']for x in proofs),len(remove)); 
SITE_PATH=Path(os.environ.get('YOMICHI_SOURCE',str(HOME)))
if __name__=='__main__':write()
