"""Source-exact R29 day facade lightmap experiment. No runtime modification."""
import numpy as np,json,hashlib,gzip,subprocess,sys,collections
from pathlib import Path
D=Path('surface-r29');mode=sys.argv[2] if len(sys.argv)>2 else 'day';assert mode in ('day','evening','night');cap=Path('r28-bake')/mode;exe=Path('r28-bake-tools/chart-samples');workers=int(sys.argv[1])if len(sys.argv)>1 else 4
p=np.load(D/'day-receiver-map.npz');tex=p['tex'];owner=p['owner'];dtype=np.dtype([('p','<f4',3),('ng','<f4',3),('ns','<f4',3),('face','<u4')]);J=np.fromfile(D/'day-front.jobs',dtype=dtype);assert len(J)==136239
proof=json.load(open(D/'DAY-RECEIVER-PROOF.json'));assert proof['jobsSHA256']==hashlib.sha256(J.tobytes()).hexdigest()=='3af442f71ca4cdf8f498f25cd86b7c20769eebc080152d688c42a658868022d8'
sourceMeta=json.load(open(cap/'capture-input.json'))
expected={'day':('89532d199b430cf33df8d3a9f5f57e217627da6946e35f97add97441fe77797c','59140a7c484f1df7d9ee322add3e220d7eeb3e790de27d2e98c362cf988454e9'),'evening':('3b28550b6a9a7f23ee41fc6debb7d594bcb706c259b0fba4b58d0b83f49bc7fd','3a64c48fcd3aae8b2cbac0968cf4a9971a406762cf06367140a723f3e4016aa2'),'night':('04aeee6c7dc8bbde07b195871365f0a3ef8413ab50cfa9e2e093e8e89579e434','f42db481b3afbdef383df1db1f25cfa1674e7f6de20b56661f948806e7f24ce1')}
assert (sourceMeta['inputDigest'],sourceMeta['canonicalGeometry'])==expected[mode] and sourceMeta['triangles']==4467831
assert hashlib.sha256((cap/'mixed.f32').read_bytes()).hexdigest()=='ecba67fed2994f15543dbb756beed5ca82e7e38cb1df84bdf17e06cb495993c2'
hp=json.load(open(D/'day-holdout-plan.json'));h0=json.load(open(D/'DAY-PROTOTYPE-HOLDOUT.json'));hard={q['chart']for q in h0['rows']if not q['pass64']};L=np.array([.2126,.7152,.0722]);jc=np.full(len(J),-1,np.int32);jc[tex[tex>=0]]=owner[tex>=0];assert jc.min()>=0
def run(name,indices,spp,salt):
 ids=np.asarray(indices,dtype=int);f=D/(name+'.jobs');out=D/(name+'.raw');J[ids].tofile(f);subprocess.run([str(exe),'ray',str(cap),str(f),str(out),str(spp),str(workers),str(salt),str(cap/'moving-native-triangles.txt')],check=True);a=np.fromfile(out,'<f4').reshape(-1,4);assert len(a)==len(ids) and np.isfinite(a).all()and (a>=0).all()and (a[:,3]==1).all()and a[:,:3].max()<65504
 return a,{'name':name,'receivers':len(ids),'spp':spp,'salt':salt,'rays':len(ids)*spp,'outputSHA256':hashlib.sha256(out.read_bytes()).hexdigest()}
values=np.zeros((len(J),4),'<f4');evidence=[]
for name,charts,spp,salt in [('ordinary-256',set(range(31))-hard,256,72013),('hard-512',hard,512,91019)]:
 ids=np.flatnonzero(np.isin(jc,list(charts)));values[ids],rec=run(name,ids,spp,salt);evidence.append(rec)
# Independent physical visibility checks already sampled; rerun in durable job.
vf=D/'day-holdout-visibility.jobs';vo=D/'production-visibility.raw';subprocess.run([str(exe),'visibility',str(cap),str(vf),str(vo),'64',str(workers),'991',str(cap/'moving-native-triangles.txt')],check=True);vis=np.fromfile(vo,'u1');assert len(vis)==1942
sample=np.array(hp['selected']);held,rec=run('independent-512',sample,512,128171);evidence.append(rec)
def assess(chart,arr,indices):
 v=values[indices,:3]@L;h=arr[:,:3]@L;r=abs(v-h)/np.maximum(.035,np.maximum(v,h));visibility=sum(int(vis[x['visStart']:x['visEnd']].any())for x in hp['ranges']if x['chart']==chart);med=float(np.median(r));p90=float(np.percentile(r,90));return {'chart':chart,'samples':len(r),'visibleSamples':visibility,'median':med,'p90':p90,'accepted':visibility>0 and med<=.18 and p90<=.45}
rows=[]
for chart in range(31):
 ix=np.flatnonzero(jc[sample]==chart);q=assess(chart,held[ix],sample[ix]);q['primarySpp']=512 if chart in hard else 256;rows.append(q)
fails={q['chart']for q in rows if not q['accepted']and q['visibleSamples']>0}
if fails:
 ids=np.flatnonzero(np.isin(jc,list(fails)));values[ids],rec=run('rescued-1024',ids,1024,201931);evidence.append(rec);ix=np.flatnonzero(np.isin(jc[sample],list(fails)));rr,rec=run('independent-rescue-1024',sample[ix],1024,272917);evidence.append(rec)
 for c in fails:
  k=np.flatnonzero(jc[sample[ix]]==c);rows[c]=assess(c,rr[k],sample[ix][k]);rows[c]['primarySpp']=1024
accepted={q['chart']for q in rows if q['accepted']};valid=np.isin(jc,list(accepted));A=np.zeros((2,1024,1024,4),'<f2');mask=tex>=0;ok=np.zeros_like(mask);ok[mask]=valid[tex[mask]];A[0][ok]=values[tex[ok]].astype('<f2');assert np.all(A[~(A[...,3]>0)]==0) and np.isfinite(A).all()
raw=A.tobytes();z=gzip.compress(raw,6,mtime=0);O=D/('production-'+mode);O.mkdir(exist_ok=True);(O/'new-front-atlas.bin.gz').write_bytes(z)
out={'sourceInputDigest':sourceMeta['inputDigest'],'sourceCanonicalGeometry':sourceMeta['canonicalGeometry'],'mode':mode,'receiverSHA256':proof['jobsSHA256'],'width':1024,'height':1024,'layers':2,'encoding':'rgba16f-linear-irradiance-valid','rawHash':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(z).hexdigest(),'validTexels':int(ok.sum()),'acceptedCharts':len(accepted),'totalCharts':31,'allReceivers':len(J),'visibility':int(vis.sum()),'visibilityTotal':len(vis),'rows':rows,'evidence':evidence,'scope':'Separate R29 new front-side diffuse atlas physically traced on exact R28 source for the selected mode. No prior atlas data included, no runtime installation. Invalid chart sides remain RGBA zero. Later combine with R28 physically accepted existing atlas after source-lock proof, and actual renderer visual validation.'};(O/'new-front-atlas.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k not in ['rows','evidence','scope']},flush=True);assert len(accepted)>=28
