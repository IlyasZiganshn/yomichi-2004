from tri_cross import *
import tri_cross,alpha_check,cross_owner
receipts=json.loads(Path('architect-10/cross/pruned/receipt.json').read_text());origread=tri_cross.read
by={r['newId']:r for r in receipts}
def patched_read(mid):
 if mid not in by:return origread(mid)
 r=by[mid];p=Path('architect-10/cross/pruned')/r['model']['url'].split('?')[0];b=gzip.decompress(p.read_bytes());n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
tri_cross.read=patched_read;alpha_check.read=patched_read
for r in receipts:instances[r['index']]['model']=r['newId']
rows=json.loads(Path('architect-10/cross/masked-alpha.json').read_text());srcrows=json.loads(Path('architect-10/cross/nature.json').read_text());out=[]
for r in srcrows:
 if not any(a['index']==r['b'] and r['a'] in a['obstructingBuildingIndices'] for a in receipts):continue
 rec=inspect(r);print(r['a'],r['b'],rec['strictCrossingPairs'],rec['materialCounts'][:3],flush=True);out.append(rec)
assert all(not any('[MASK]' in str(y[1]) for y in r['materialCounts'])for r in out)
geom=[]
for rec in receipts:
 d,b=patched_read(rec['newId']);bad=0;uvbad=0;nerr=0;nt=0
 for m,p in walk(d):
  if d['materials'][p['material']].get('alphaMode')!='MASK':continue
  i=accessor(d,b,p['indices']).reshape(-1,3);a=accessor(d,b,p['attributes']['POSITION'])[i].astype(float);n=accessor(d,b,p['attributes']['NORMAL']).astype(float)
  area=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)*.5;bad+=int((area<1e-10).sum())
  u=accessor(d,b,p['attributes']['TEXCOORD_0'])[i].astype(float);u0=u[:,1]-u[:,0];u1=u[:,2]-u[:,0];areauv=abs(u0[:,0]*u1[:,1]-u1[:,0]*u0[:,1])*.5
  uvbad+=int((areauv<1e-10).sum());nerr+=int((abs(np.linalg.norm(n,axis=1)-1)>1e-4).sum());nt+=len(i)
 geom.append({'index':rec['index'],'leafTriangles':nt,'degenerate':bad,'collapsedUV':uvbad,'normalNonunit':nerr})
print('geom',geom)
Path('architect-10/cross/pruned/post-audit.json').write_text(json.dumps({'crossings':out,'geometry':geom},indent=2))
