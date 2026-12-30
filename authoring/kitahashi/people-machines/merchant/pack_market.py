from pathlib import Path
import json,hashlib,sys,struct
import compact as pk
R=Path(__file__).resolve().parent;S=R/'sources';B=R/'build';OUT=R/'export';A=OUT/'assets';A.mkdir(parents=True,exist_ok=True);(B/'source').mkdir(parents=True,exist_ok=True);pk.R=B;pk.dst=A
ha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pr=[]
for d in sorted(S.iterdir()):
 k=d.name;f=d/'model.glb';ln=B/'source'/(k+'.glb')
 if not ln.exists():ln.symlink_to(f.resolve())
 m=json.loads((d/'metadata.json').read_text());assert m['license']['slug']=='by' and m['isDownloadable']
 pk.pack(k);out=A/(k+'.glb');g,raw=pk.rd(out);src,_=pk.rd(f)
 assert len(g['materials']) and g['materials'][0]['pbrMetallicRoughness'].get('baseColorTexture') and g['materials'][0].get('normalTexture')
 a=g['accessors'];s=g['nodes'][0]['scale'];ps=[a[p['attributes']['POSITION']]for mesh in g['meshes']for p in mesh['primitives']];lo=[min(p['min'][i]*s[i]for p in ps)for i in range(3)];hi=[max(p['max'][i]*s[i]for p in ps)for i in range(3)];assert abs(lo[1])<.004
 pr.append({'id':k,'title':m['name'],'creator':m['user']['displayName'],'creatorUrl':m['user']['profileUrl'],'source':m['viewerUrl'],'historicalArchive':(d/'archive-url.txt').read_text().strip(),'sourceSHA256':ha(f),'adaptedSHA256':ha(out),'archiveEmbeddedLicense':src['asset']['extras']['license'],'license':'CC BY 4.0','licenseURL':m['license']['url'].replace('http:','https:'),'isDownloadableVerified':True,'bytes':out.stat().st_size,'triangles':sum(a[p['indices']]['count']//3 for mesh in g['meshes']for p in mesh['primitives']),'bounds':[lo,hi],'changes':'Scaled to a physical specimen; grounded, seam-aware simplification preserving the original base-colour and normal maps, quantized and texture-compressed offline. Historic food and packaging retained; local stall placements original.'})
(OUT/'market-provenance.json').write_text(json.dumps(pr,ensure_ascii=False,indent=2));(OUT/'AKI-MARKET-CREDITS.txt').write_text('REAL-WORLD PRODUCE, FOOD AND PAPER CHŌCHIN — Aki, Japan, August 2004\nAll meshes are attributed below. Modified game assets, not trademarks or endorsements.\n\n'+'\n\n'.join(f"{p['title']} by {p['creator']} ({p['creatorUrl']})\n{p['source']}\n{p['license']} • {p['licenseURL']}\nAdaptation: {p['changes']}"for p in pr)+'\n')
