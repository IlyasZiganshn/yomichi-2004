from pathlib import Path
import json,hashlib,gzip,re
D=Path('r22-south');sha=lambda b:hashlib.sha256(b).hexdigest()
models=[('south-r22-street-links','south-r20/junction8-street-links.glb.gz','infra/south-r22-street-links.glb.gz','Southern district physically graded residential streets, west byway actual reroute'),('west-private-frontage','garden-r21/west-private-frontage.glb.gz','architecture/west-private-frontage.glb.gz','Western private parcel closed cedar gate, source soil anchors'),('residential-parcel-edges','perimeter-r22/residential-parcel-edges.glb.gz','architecture/residential-parcel-edges.glb.gz','Actual south residential lot boundary masonry and cedar screen, visible physical edges')]
for mid,src,url,landmark in models:(D/'imports'/url).write_bytes(Path(src).read_bytes())
sh=json.load(open('south-r20/shrub-relocation.json'));nav=json.load(open('perimeter-r22/height-graph-receipt.json'));assert nav['wireSHA256']==sha((D/'walk-support-r22.bin').read_bytes()) and nav['exteriorLeakCells']==0 and nav['allSourceSeedsConnected'];assert json.load(open('perimeter-r22/contact-classification.json'))['unclassified']==[]
for mode in ['','evening/','night/']:
 p=D/(mode+'imports/placements.json');d=json.load(open(p));assert d['instances'][sh['instanceIndex']]==sh['priorPlacement'];d['instances'][sh['instanceIndex']]['position']=sh['proposedPosition']
 for mid,src,url,landmark in models:
  b=Path(src).read_bytes();raw=gzip.decompress(b);h=sha(raw);assert not any(v['id']==mid for v in d['models'])
  d['models'].append({'id':mid,'url':('../../imports/'if mode else '')+url+'?v=r22south','sourceSha256':h,'adaptedSourceSha256':h,'decodedBytes':len(raw),'transferBytes':len(b)})
  d['instances'].append({'model':mid,'position':[0,0,0],'scale':[1,1,1],'landmark':landmark})
 p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
 p=D/(mode+'world.json');w=json.load(open(p));w['walkSupport']={'version':1,'bytes':nav['wireBytes'],'sha256':nav['wireSHA256'],'sourceProofSHA256':sha(Path('perimeter-r22/height-graph-receipt.json').read_bytes()),'reachableAreaM2':nav['heightGraphCells']*.01,'scope':'physically enclosed source ground and visible body clearance. Existing core preserved.'};p.write_text(json.dumps(w,ensure_ascii=False,separators=(',',':'))+'\n')
 p=D/(mode+'main.js');s=p.read_text();s=s.replace("let walkLighting=null;","let walkLighting=null,walkSupport=null;\nimport {loadWalkSupport} from '"+('../'if mode else './')+"walk-support-r22.mjs?v=r22south';")
 start=s.index('function collision(x,z)');end=s.index('\n',start);old=s[start:end]
 assert 'crossing.blocksMove' in old and 'walkLoop' in old and 'world.solids' in old
 new="""function legacyWalkAllowed(x,z){if(x>=-16&&x<=16&&z>=-44&&z<=25.75)return true;let ok=false;const points=rend.world.walkLoop||[];for(let i=0;i+1<points.length&&!ok;i++){let [a,b]=points[i],[c,d]=points[i+1],dx=c-a,dz=d-b,t=Math.max(0,Math.min(1,((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz)));ok=Math.hypot(x-(a+t*dx),z-(b+t*dz))<3.65;}return ok||(rend.world.extraWalk||[]).some(([a,b,r])=>Math.hypot(x-a,z-b)<r)}
function collision(x,z){if(crossing.blocksMove(C,{x,z},.21))return true;if(!legacyWalkAllowed(x,z))return !(walkSupport?.canStep(x,z,C.x,C.z));const R=.21;return rend.world.solids.some(q=>q[5]<1.6&&q[4]>.24&&Math.abs(x-q[0])<q[2]/2+R&&Math.abs(z-q[1])<q[3]/2+R)}
function localWalkGround(x,z){return !legacyWalkAllowed(x,z)&&walkSupport?.reachable(x,z)?(walkSupport.support(x,z)??0):0}"""
 s=s[:start]+new+s[end:]
 assert "C.y+=((lo?1.04:1.605)-C.y)" in s;s=s.replace("C.y+=((lo?1.04:1.605)-C.y)","C.y+=((lo?1.04:1.605)+localWalkGround(C.x,C.z)-C.y)")
 assert "ground:gardenGround(C.x,C.z)" in s;s=s.replace("ground:gardenGround(C.x,C.z)","ground:(!legacyWalkAllowed(C.x,C.z)&&walkSupport?.reachable(C.x,C.z))?walkSupport.surfaceAt(C.x,C.z):gardenGround(C.x,C.z)")
 assert "if(graphicsUnavailable)return;if(!walkLighting)" in s;s=s.replace("if(graphicsUnavailable)return;if(!walkLighting)","if(graphicsUnavailable)return;walkSupport=await loadWalkSupport(rend.world.walkSupport);if(!walkLighting)")
 p.write_text(s)
 p=D/(mode+'render.js');s=p.read_text();s=re.sub(r'world\.json\?v=[\w-]+','world.json?v=r22south',s);p.write_text(s)
 p=D/(mode+'CREDITS.txt');p.write_text(p.read_text().rstrip()+'\n\nR22 physical public street network and parcel boundaries: measured source terrain, retained source houses; CC0 Poly Haven cedar/old_planks_02 and scanned concrete/asphalt existing licensed source maps. Period private frontage guidance: https://www.city.kyoto.lg.jp/sogo/page/0000013986.html; https://kyoto-bunkaisan.city.kyoto.lg.jp/kyotoisan/nintei-theme/kyoumachiya.html. No people or music added.\n')
print('R22 local functional diagnostic only; source transport stale until newly recomputed, do not deploy.')
