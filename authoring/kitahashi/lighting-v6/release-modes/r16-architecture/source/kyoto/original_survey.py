from plateau_pack import *
from collections import defaultdict
# key (Kyoto tile, original feature), source-facing azimuth chosen on all four rendered elevations, parcel centre, desired orientation (front outward), target frontal width/depth/height. 
# Preserve surveyed shapes, and use nearby detail rather than large generic boxes. Heights of background rows follow measured local terrain; no panorama planes.
layout=[
 ('gate',79,110,180,16.65,15.65,0,6.57,9.08,6.45,'Tobacco-lane neighbour'),
 ('gate',71,57,0,18.14,31.83,180,6.18,9.15,6.57,'Timber arcade residence'),
 ('south',79,27,180,-1.77,33.3,180,8.62,6.65,6.71,'Residence before the junction'),
 ('south',79,219,0,11.39,34.35,180,7.02,5.42,5.68,'Small south-corner house'),
 ('north',72,105,0,-11.02,-69.37,0,5.82,6.65,5.26,'North lane townhouse'),
 ('north',79,154,0,1.2,-79,0,9.17,7.16,6.48,'Former shop behind the fruit seller'),
 ('north',71,52,0,13.45,-74,0,6.2,7.25,5.83,'Residence behind the drying lane'),
 ('northwest',72,119,0,-28.35,-58.25,90,7.10,12.05,7.38,'Old workshop house beyond the garden'),
 ('northwest',79,6,0,-29.75,-46.87,90,8.77,10,6.01,'Northern family house toward the tracks'),
 ('northeast',79,157,180,19.6,-56.2,-90,10.19,13.3,7.67,'Merchant yard to the east'),
 ('northeast',71,184,0,20.17,-44.9,-90,8.98,12.02,8.51,'Second-floor rooms by the eastern approach'),
 ('west',79,156,180,-21.88,-14.5,90,7.07,10.95,6.91,'West rear housing'),
 ('west',72,18,0,-20.71,-3.9,90,7.83,10.81,6.35,'West rear timber home'),
 ('west',71,31,0,-23.25,6.73,90,6.12,11.36,8.74,'West end apartments'),
 ('east',72,101,0,22.27,-12.3,-90,13.69,6.84,7.47,'Eastern tiled duplex'),
 ('east',71,156,0,22.8,1.57,-90,7.15,10.86,7.2,'Eastern family home and shutter bay'),
 ('exchange',72,96,180,36.27,7.8,0,10.62,6.25,7.13,'Tiled house beyond merchants'),
 ('exchange',79,226,180,48.47,7.01,0,7.37,7.13,7.44,'Gabled house behind manga cafe'),
 ('exchange',71,65,0,59.12,6.52,0,7.77,8.28,7.32,'Eastern rear-store dwelling'),
 ('exchange-south',79,240,0,26.17,44.99,180,10.77,8.84,6.76,'Apartment yard beyond the dojo'),
 ('exchange-south',71,1,0,43.72,43.1,180,6.70,9.68,8.14,'Rear housing in southern lane'),
 ('exchange-south',72,4,180,57.56,42.8,180,12.98,10.66,7.44,'Southern timber duplex')
]
RR=PD/'ready';RR.mkdir(exist_ok=True); rd=lambda f:json.loads(f.read_text()); save=lambda f,d:f.write_text(json.dumps(d,indent=2,ensure_ascii=False))
def terrain(x,z):
 # Survey intersects a generated native surface. Preserve recorded solved lot contours so the source cook has no circular dependency on game output.
 return rd(HOME/'metadata/survey-terrain-elevations.json')[f'{x:.2f},{z:.2f}']+.065
def trim(m,sel):
 ix=m['I'][sel];vi,ii=np.unique(ix,return_inverse=True);return {**m,'P':m['P'][vi],'N':m['N'][vi],'uv':m['uv'][vi],'col':None if m['col'] is None else m['col'][vi],'I':ii.reshape(-1,3).astype('i4')}
def build():
 cat={r['id']:r for r in rd(HOME/'metadata/survey-selection.json')};allmeta=[];models=[];instances=[];solids=[];places=defaultdict(list)
 for l in layout:places[l[0]].append(l)
 for reg,ls in places.items():
  anchor=np.array([np.mean([r[4]for r in ls]),0,np.mean([r[5] for r in ls])]);name='kyoto-'+reg;W=Writer();atlas=Image.new('RGB',(1024,512),('#756f68'));refs=[];gr=defaultdict(list);notes=[];midx={}
  # Every image chart belongs to the originating model. One district atlas avoids one full resolution tile per model; room for 3 or 4 PBR charts per sector.
  def surface(key):
   if key in midx:return midx[key]
   if key=='survey':
    mat={'name':'Photogrammetric facade colour','pbrMetallicRoughness':{'roughnessFactor':.88,'metallicFactor':0}};W.j['materials'].append(mat);midx[key]=len(W.j['materials'])-1
   else:
    # regional shared maps, preserving physically realistic pigment/material reflectance without repeating large roof photographs.
    tid={'tile':'grey_roof_tiles','plaster':'plastered_wall','board':'japanese_wooden_wall'}[key];refs.append(tid);im=Image.open(SCAN/(tid+'_diff.jpg'));ti=W.tex(im,'surf'+tid,False,384);mat={'name':'Measured '+key,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':{'tile':[.56,.59,.63,1],'plaster':[.77,.74,.68,1],'board':[.63,.60,.55,1]}[key],'baseColorTexture':{'index':ti},'roughnessFactor':.84,'metallicFactor':0}};W.j['materials'].append(mat);midx[key]=len(W.j['materials'])-1
   return midx[key]
  for sn,l in enumerate(ls):
   _,num,b,ang,cx,cz,dest,wx,wz,ht,label=l;id=f'kyoh_data_data{num}__{b}';meta=cat[id];g=GLB(SUR/(id+'.glb'));ms=g.meshes();R=rmat(-ang);D=rmat(dest)
   for m in ms:m['P']=m['P']@R.T;m['N']=m['N']@R.T
   lo,hi=bounds(ms);dim=hi-lo;cent=(lo+hi)*.5;cent[1]=lo[1];sz=np.array([wx,ht,wz])/dim
   # Highest terrain is kept as the level of the actual structure at mid-lot. These surveyed masonry houses already contain solid bases; allow gently sloping land to bury a little of the footing.
   elev=max(.035,terrain(cx,cz)-.065)
   if reg in ('gate','south','north'):elev=.075
   row=sn//2;col=sn%2;cell=[col*512,row*256,512,256]
   mats=list({m['m']for m in ms if 'baseColorTexture' in g.j['materials'][m['m']]['pbrMetallicRoughness']});ns=max(1,len(mats));rect={}
   for ix,mi in enumerate(mats):
    pp=g.j['materials'][mi]['pbrMetallicRoughness'];ti=pp['baseColorTexture']['index'];im=g.image(g.j['textures'][ti]['source']).convert('RGB');ww=cell[2]//ns;xx=cell[0]+ww*ix;yy=cell[1];destIm=im.resize((ww-6,cell[3]-6),Image.Resampling.LANCZOS);atlas.paste(destIm,(xx+3,yy+3));rect[mi]=[xx+3,yy+3,ww-6,cell[3]-6]
   for m in ms:
    p=m['P']=(m['P']-cent)*sz;m['N']=m['N']/sz;m['N']/=np.maximum(1e-9,np.linalg.norm(m['N'],axis=1))[:,None];I=m['I'];ts=p[I];fn=np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0]);fn/=np.maximum(np.linalg.norm(fn,axis=1),1e-7)[:,None];y=ts[:,:,1].mean(1);roof=(np.abs(fn[:,1])>.53)&(y>ht*.56)
    mi=m['m'];img=None
    if mi in mats:
     pp=g.j['materials'][mi]['pbrMetallicRoughness'];bi=g.j['textures'][pp['baseColorTexture']['index']]['source'];img=np.asarray(g.image(bi).convert('RGB').resize((256,256)),'f4');uv=m['uv'][I];cb=uv.mean(1);sp=np.stack([cb,cb*.45+uv[:,0]*.55,cb*.45+uv[:,1]*.55,cb*.45+uv[:,2]*.55],1);ij=(np.clip(sp,0,.999)*256).astype(int);sm=img[ij[:,:,1],ij[:,:,0],:];flat=(sm.max(1)-sm.min(1)).max(1)<3.5
    else:flat=np.ones(len(I),bool)
    plain=flat&(~roof)&(np.abs(fn[:,1])<.44);rest=~(plain|roof);wood=(meta['year']<=1960 and sn%2==1)
    for key,sel in [('tile',roof),('board'if wood else 'plaster',plain),('survey'if mi in mats else 'plaster',rest)]:
     if not sel.any():continue
     q=trim(m,sel)
     if key=='survey':
      xx,yy,ww,hh=rect[mi];q['uv']=(np.clip(q['uv'],0,1)*[ww,hh]+[xx,yy])/[1024,512];q['col']=None
     else:q=triplanar(q,'lath'if key=='board' else key)
     q['P']=q['P']@D.T+np.array([cx,elev,cz])-anchor;q['N']=q['N']@D.T;gr[surface(key)].append(q)
   span=[wx,wz]if dest%180==0 else[wz,wx];solids.append([cx,cz,round(span[0]*.86,3),round(span[1]*.85,3),ht,elev,'Kyoto adapted parcel: '+label])
   meta2={k:meta[k] for k in ['id','gml_id','year','nt','url']};notes.append({**meta2,'position':[cx,elev,cz],'street':reg,'label':label,'footprint_metres':span,'height_metres':ht,'facade_rotation':[ang,dest],'tile_sha256':hashlib.sha256((PS/(meta['file'].replace('.glb','.b3dm'))).read_bytes()).hexdigest()})
  if 'survey'in midx:W.j['materials'][midx['survey']]['pbrMetallicRoughness']['baseColorTexture']={'index':W.tex(atlas,'facades',False,1024)}
  for mid,group in gr.items():W.prim(mid,group)
  dest=RR/(name+'.glb');W.save(dest);models.append({'id':'arch-'+name,'url':'architecture/'+dest.name});instances.append({'model':'arch-'+name,'position':anchor.tolist(),'yaw':0,'scale':[1,1,1],'label':reg+' surveyed Kyoto neighbourhood'});g=GLB(dest);t=sum(len(m['I'])for m in g.meshes());allmeta.append({'name':'3D city model of Kyoto (2025), '+reg+' parcel adaptation','author':'City of Kyoto / Project PLATEAU (MLIT), Japan','source_metadata_url':rd(PS/'kyoh-meta.json')['url'],'page':'https://www.mlit.go.jp/plateau/','license':{'label':'CC BY 4.0','url':'https://creativecommons.org/licenses/by/4.0/'},'license_confirmation':'https://www.mlit.go.jp/plateau/faq/','adapted_file':dest.name,'adapted_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'adapted_bytes':dest.stat().st_size,'triangles':t,'draws':len(g.meshes()),'texture_sources':refs,'buildings':notes,'modifications':'Selected real construction dates to 2004, converted surveyed geometry from ECEF to level, oriented and fitted houses to fictional lots; re-atlased facade images. Replaced directional roof photographs and untextured party walls with metric CC0 scans. 2025 measurement is not evidence of an unchanged facade since 2004.'})
  print(name,len(ls),t,dest.stat().st_size,flush=True)
 save(RR/'changes.json',rd(HOME/'metadata/survey-removed.json'));save(RR/'placements.json',{'models':models,'instances':instances,'solids':solids});save(RR/'provenance.json',allmeta);(RR/'CREDITS.txt').write_text('Surveyed buildings: edited from 3D City Model of Kyoto (Project PLATEAU, City of Kyoto / MLIT, FY2025), Higashiyama ward LOD3. CC BY 4.0 https://creativecommons.org/licenses/by/4.0/. Original data: '+rd(PS/'kyoh-meta.json')['url']+' . License: https://www.mlit.go.jp/plateau/faq/ . Buildings individually credited by GML ID, construction year and derivative SHA in ARCHITECTURE-provenance.json. This is an independently transformed fictional neighbourhood, not an official representation of the city. Additional CC0 tile, plaster and wood scans by Poly Haven (see ARCHITECTURE-materials.json).\n')
if __name__=='__main__':build()
