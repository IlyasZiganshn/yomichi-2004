"""Rebind a verified static plan to the exact sealed runtime world only if
physical collision and all interaction positions/ranges are byte-semantically
identical. Runtime copy may differ in metadata, display sky or labels only.
If topology differs, fail: full independent map_route.py must rerun."""
import json,hashlib,argparse
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('auditedWorld',type=Path);P.add_argument('runtimeWorld',type=Path);P.add_argument('auditedRoute',type=Path);P.add_argument('output',type=Path);a=P.parse_args()
S=json.load(open(a.auditedWorld));T=json.load(open(a.runtimeWorld));R=json.load(open(a.auditedRoute));H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert R['worldSha256']==H(a.auditedWorld)and R['staticallyConnected']
def topology(w):return {'walkLoop':w['walkLoop'],'extraWalk':w['extraWalk'],'solids':w['solids'],'bounds':w['district']['bounds'],'actionsPhysical':[(q['pos'],q.get('range',1.7))for q in w['actions']]}
assert topology(S)==topology(T),'Physical runtime topology differs: rerun actual full map planner'
R['world']=str(a.runtimeWorld);R['worldSha256']=H(a.runtimeWorld);R['reusedExactGeometryRouteFromWorldSha256']=H(a.auditedWorld);R['exactCollisionAndActionRangeTopologyIdentical']=True;R['physicalTopologySha256']=hashlib.sha256(json.dumps(topology(T),ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()
assert len(R['actionReachability'])==len(T['actions'])
for row,old,new in zip(R['actionReachability'],S['actions'],T['actions']):
 assert row['label']==old['label'] and row['target']==[new['pos'][0],new['pos'][2]]
 row['label']=new['label']
R['upperDiagnosticOnly']=[s for s in T.get('captureSites',[])if s['position'][1]>2]
a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_text(json.dumps(R,ensure_ascii=False,indent=2));print('Exact topology unchanged; rebound world',R['worldSha256'],'goals',len(R['route']),'actions',len(R['actionReachability']))
