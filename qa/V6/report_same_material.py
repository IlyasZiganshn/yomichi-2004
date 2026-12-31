"""Final source appearance + actual eye ray report, substantial risk only."""
from pathlib import Path
import argparse,json,csv,collections
P=argparse.ArgumentParser();P.add_argument('audit',type=Path);P.add_argument('--angular-threshold',type=float,default=.00015);a=P.parse_args();p=a.audit;q=json.load(open(p/'appearance-ledger.json'));r=list(csv.DictReader(open(p/'visibility.tsv'),delimiter='\t'));assert len(r)==len(q['targets']);g=[]
for x in r:
 if x['clear']!='1':continue
 z=q['targets'][int(x['group'])];z.update(actualEyeXYZ=[float(x['eye'+k])for k in 'XYZ'],angularAreaSr=float(x['angularAreaSr']),raysBlocked=int(x['raysBlocked']));g.append(z)
sub=[x for x in g if x['angularAreaSr']>=a.angular_threshold];group=collections.defaultdict(list)
for x in sub:group[(x['ownerA'].get('model',x['ownerA']['label']),x['ownerB'].get('model',x['ownerB']['label']),x['material'].get('label',''))].append(x)
out={'scope':q['scope'],'appearanceStats':q['stats'],'clearAnyAngular':len(g),'substantialDirectPairCount':len(sub),'solidAngleThresholdSr':a.angular_threshold,'substantialGroups':len(group),'allSubstantial':sorted(sub,key=lambda x:x['angularAreaSr'],reverse=True),'groupSummary':[]}
for k,v in group.items():
 t=max(v,key=lambda x:x['angularAreaSr']);out['groupSummary'].append({'a':k[0],'b':k[1],'mat':k[2],'pairCount':len(v),'maxAngularArea':t['angularAreaSr'],'target':t})
out['groupSummary'].sort(key=lambda z:z['maxAngularArea'],reverse=True);(p/'substantial-direct.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('clear any',len(g),'significant',len(sub),'groups',len(group));print('appearance stats',q['stats'])
for x in out['groupSummary']:
 t=x['target'];print(round(x['maxAngularArea'],6),x['pairCount'],x['a'],'/',x['b'],x['mat'],'baseΔ',round(t['baseColorDeltaMedian'],3),'normalΔ',round(t['normalAngleMedianDeg'],1),'roughΔ',round(t['roughnessDeltaMedian'],3),'eye',t['actualEyeXYZ'],'target',t['pointXYZ'])
