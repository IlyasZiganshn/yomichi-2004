"""Select high-contrast adjacent actual receiver witnesses and compare to two
independent 1024spp real four-bounce hemispherical estimates. No runtime edit."""
from pathlib import Path
import numpy as np,json,struct,gzip,hashlib,itertools
# Actual audited source and GLB optical sampling reused.
src=Path(__file__).with_name('audit.py').read_text();exec(src[:src.index('rowsout=[];views=')],globals())
d=json.load(open(out/'source-room-audit.json'));samples=d['samples'];rows=[];pairs=[]
for owner,material in [('legacy','Aki 22:0'),('aki-komatsu','aki-komatsu:MAT_PF_Final_building_white')]:
 q=[x for x in samples if x['model']==owner and x['material']==material and not(owner=='aki-komatsu' and x['pixel'][0]>=240 and x['pixel'][1]<62)]
 candidates=[]
 for a,b in itertools.combinations(q,2):
  if a['mixedFace']!=b['mixedFace'] or np.linalg.norm(np.array(a['pixel'])-b['pixel'])>18 or np.linalg.norm(np.array(a['p'])-b['p'])>.45:continue
  if max(a['albedoLuma'],b['albedoLuma'])/max(.001,min(a['albedoLuma'],b['albedoLuma']))>1.08:continue
  diff=abs(a['photoLuma']-b['photoLuma'])
  candidates.append((diff,a,b))
 taken=set()
 for diff,a,b in sorted(candidates,key=lambda x:-x[0]):
  if len(taken)>=16:break
  if tuple(a['pixel']) in taken or tuple(b['pixel'])in taken:continue
  pair=(len(rows),len(rows)+1);pairs.append(dict(label=owner,witnessIndices=pair,pixelDifference=diff));rows.extend([a.copy(),b.copy()]);taken.update([tuple(a['pixel']),tuple(b['pixel'])])
# Hoshino actual QA same source legacy party wall sourceFace13690/13691.
q=json.load(open('qa-v6/r7-visual-diagnostic/hoshino-inside-ordinary-probe/proof.json'))
for z in q['samples']:
 h=z['nearestOpaqueSource'];oldid=h[0]['sourceFace']
 if oldid not in (13690,13691) or not all(x['sourceFace']==oldid and x.get('model') is None for x in h):continue
 fi=int(np.searchsorted(legacyIds,oldid));assert legacyIds[fi]==oldid;P=np.mean([x['hitXYZ']for x in h],axis=0);T=G[fi,:9].reshape(3,3).astype(float);E=T[1:]-T[0];uv=np.linalg.lstsq(E.T,P-T[0],rcond=None)[0];u,v=uv;P=T[0]+uv@E;ng=np.cross(E[0],E[1]);ng/=np.linalg.norm(ng);ng*=1 if ng@(np.asarray(q['actualEyeXYZ'])-P)>0 else -1;mi=int(F[fi]['mi']);weights=np.array([1-u-v,u,v]);C,uv0=sample(mi,0,fi,weights,False);norm,_=sample(mi,2,fi,weights);cl=(weights@F[fi]['col'][:,:3])/255;tile=meta[mi][5];albedo=linear(np.clip(C[:3]if 14<=tile<=19 else cl*C[:3]/np.maximum(.1,np.asarray(meta[mi][18:21])),.008,1));chart=rc[oldid];field=interp(*map(int,chart[1:]),u,v)[:3]
 rows.append(dict(view='desktop-33-Hoshino-actual-public-counter.png',pixel=z['pixel'],photoRGB=z['actualRGB'],photoLuma=lum(z['actualRGB']),mixedFace=fi,oldTri=oldid,model='legacy',material=info['materialNames'][mi],albedoLuma=lum(albedo),normalTexel=norm[:3].tolist(),p=P.tolist(),ng=ng.tolist(),bary=[u,v],fieldLuma=lum(field),chartSize=int(chart[3]),fieldRGB=field.tolist()))
# Imported actual town E and actual contact premultiplied validity at exact point.
chartlay=json.load(open('v6-r7-prepared-day/charts/chart-layout.json'));fm={}
for c in chartlay['charts']:
 for t in c['triangles']:fm[t['face']]=(c,t)
contact=json.load(open(rt/'imports/contact-atlas.json'));cw,ch=contact['width'],contact['height'];CA=np.frombuffer(gzip.decompress((rt/'imports'/contact['bin']).read_bytes()),'<f2').reshape(2,ch,cw,4).astype(float)
sites=np.array(irr['positions']);SH=np.array(irr['sh9']).reshape(-1,9,3);rw,rh=irr['radiance']['levels'][0];dat=gzip.decompress((rt/'imports'/irr['radiance']['bin']).read_bytes());RNG=np.frombuffer(dat,'<f2',len(sites)*rw*rh*4).reshape(len(sites),rh,rw,4).astype(float)
Y,X=np.mgrid[0:24,0:32];lat=((Y+.5)/24-.5)*np.pi;phi=((X+.5)/32-.5)*2*np.pi;xx=np.cos(lat)*np.cos(phi);yy=np.sin(lat);zz=np.cos(lat)*np.sin(phi);B=np.stack([np.ones_like(xx)*.28209479,.48860251*yy,.48860251*zz,.48860251*xx,1.09254843*xx*yy,1.09254843*yy*zz,.31539157*(3*zz*zz-1),1.09254843*xx*zz,.54627422*(xx*xx-yy*yy)],axis=-1);SHtex=np.maximum(.001,np.einsum('hwk,nkc->nhwc',B,SH)).astype('<f2').astype(float)
def tx(A,u,v):
 h,w=A.shape[:2];x=u*w-.5;y=np.clip(v*h-.5,0,h-1);i=math.floor(x);j=int(y);a=x-i;b=y-j;return (1-b)*((1-a)*A[j,i%w]+a*A[j,(i+1)%w])+b*((1-a)*A[min(j+1,h-1),i%w]+a*A[min(j+1,h-1),(i+1)%w])
def latlong(n):return ((math.atan2(n[2],n[0])/(2*np.pi)+.5)%1,math.asin(np.clip(n[1],-1,1))/np.pi+.5)
def smooth(lo,hi,x):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def town(P,n):
 P=P+n*.08;lo=np.array([-32,-2,-82]);dims=np.array([53,10,66]);cell=np.clip(np.floor((P-lo)/2).astype(int),0,dims-1);center=lo+(cell+.5)*2;ids=np.argsort(((sites-center)**2).sum(1),kind='stable')[:4];q=P-sites[ids];r2=np.maximum(.03,(q*q).sum(1));r=np.sqrt(r2);dn=q/r[:,None];lim=np.array([tx(RNG[i],*latlong(v))[3]for i,v in zip(ids,dn)]);eps=np.clip(.14+.075*r,.2,.68);op=1-smooth(eps,eps+.6,r-lim);hemi=np.clip(.5-.5*(dn@n),.1,1);w=hemi/(.7+r2)*smooth(0,1,np.maximum(0,1-r2/(r2.max()+2.25)));visible=w@op;w*=1+(.02+.98*op-1)*smooth(.001,.025,visible);w/=max(.0000001,w.sum());E=sum(v*tx(SHtex[i],*latlong(n))for i,v in zip(ids,w));return E,cell,ids,w
jobs=[]
for q in rows:
 fi=q['mixedFace'];t=G[fi,:9].reshape(3,3).astype(float);N=np.cross(t[1]-t[0],t[2]-t[0]);N/=np.linalg.norm(N);ng=np.array(q['ng']);side=1 if N@ng>0 else -1;u,v=q['bary'];jobs.append(struct.pack('<2i2f',fi,side,u,v))
 if q['oldTri']is None:
  n=ng;P=np.asarray(q['p']);E,cell,ids,w=town(P,n);q.update(shLuma=lum(E),probeGridCell=cell.tolist(),probeIds=ids.tolist(),probeWeights=w.tolist());b=np.zeros(4)
  if fi in fm:
   c,t=fm[fi];sg=0 if n@np.asarray(t['G'])>0 else 1;xy=np.asarray(c['offset'])+P@np.array(c['basis']).T/c['pitch']-np.array(c['origin']);b=tx(CA[sg],xy[0]/cw,xy[1]/ch)
  q['contactAlpha']=float(b[3]);q['contactLuma']=lum(b[:3]);q['fieldLuma']=lum(E*(1-b[3])+b[:3])
(out/'independent.jobs').write_bytes(b''.join(jobs));(out/'independent-point-metadata.json').write_text(json.dumps({'pairs':pairs,'points':rows,'inputDigest':info['inputDigest'],'scope':'Selected adjacent actual source receiver/photo contrast pairs; exact Hoshino QA source ray geometry; imported Komatsu old SH and actual contact contribution.'},indent=2));print('points',len(rows),'pairs',len(pairs))
