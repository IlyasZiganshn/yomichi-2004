"""Build Yomichi's local SFX assets. No source contacts at game runtime.
Dependencies: Python 3 with numpy, scipy, ffmpeg with libmp3lame."""
import os, re, sys, html, json, hashlib, subprocess as sp, urllib.request as ur
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks
from scipy.ndimage import uniform_filter1d
B=Path(__file__).resolve().parent
raw=B/'sources';out=B/'assets';raw.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
bank=[
 ('leaf','lunchmoney',378725,'Leaves Rustling in Wind - Zoom H6.wav'),
 ('rail','MrAuralization',162068,'Railroad Crossing Japan'),
 ('ac','TimBahrij',234918,'ambient low hum (aircon)'),
 ('washer','ANARKYA',423267,'Washing Machine [spinning cycle]'),
 ('tile','IENBA',834027,'Footsteps On Tile'),
 ('fridge','p0lter',413566,'Refrigerator Hum'),
 ('drink','Emma7073',250194,'Vending machine'),
 ('gravel','Nox_Sound',556002,'Footsteps_Mountain_Boots_Gravel_Mono.wav'),
 ('wood','Nox_Sound',533044,'Footsteps_Boots_Wood_Mono.wav'),
 ('asphalt','Rimmer',648336,'Walking asphalt.wav'),
 ('door','Diramus',346776,'wooden sliding door'),
 ('rain','cartoonrob',590976,'Rain_Light_001.wav'),
 ('paper','OwlStorm',320148,'Paper Sketchbook Page Flips 1'),
]
def get(u,cache):
 p=raw/cache
 if not p.exists():
  req=ur.Request(u,headers={'User-Agent':'Mozilla/5.0 (Yomichi game audio credits; sound effects only)'})
  with ur.urlopen(req,timeout=40) as f:dat=f.read(45000001)
  if len(dat)>45000000:raise RuntimeError('file size limit')
  p.write_bytes(dat)
 return p
def job(row):
 k,author,sid,title=row;page=f'https://freesound.org/people/{author}/sounds/{sid}/'
 s=get(page,k+'.html').read_text()
 u=re.search(r'https://cdn\.freesound\.org/previews/[\d/]+_[\d]+-hq\.mp3',s).group(0)
 lic=re.search(r'https?://creativecommons\.org/(?:publicdomain/zero|licenses/by)/[0-9.]+/',s).group(0).replace('http:','https:')
 path=get(u,k+'.mp3');return dict(id=k,author=author,title=title,source=page,original=u,license=lic,original_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
with ThreadPoolExecutor(5) as ex: refs=list(ex.map(job,bank))
k='cicada';name='Platypleura_kaempferi_v01.ogg'
fhash=hashlib.md5(name.encode()).hexdigest()
page='https://commons.wikimedia.org/wiki/File:'+name
orig='https://upload.wikimedia.org/wikipedia/commons/'+fhash[0]+'/'+fhash[:2]+'/'+name
s=get(page,'cicada.html').read_text()
assert 'creativecommons.org/licenses/by/3.0' in s
p=get(orig,'cicada.ogg')
refs.insert(0,dict(id=k,author='Σ64',title='Platypleura kaempferi v01.ogg',source=page,license='https://creativecommons.org/licenses/by/3.0/',original=orig,original_sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
def run(cmd,indata=None):return sp.run(cmd,input=indata,stdout=sp.PIPE,check=True).stdout
sr=32000
def load(k):
 return np.frombuffer(run(['ffmpeg','-v','error','-i',str(raw/(k+('.ogg' if k=='cicada' else '.mp3'))),'-map','0:a:0','-ac','1','-ar',str(sr),'-f','f32le','pipe:1']),dtype='<f4')
def encode(k,y,db):
 y=np.array(y,dtype='<f4');y-=y.mean();peak=np.max(np.abs(y))
 gain=min(10**(db/20)/max(1e-7,np.sqrt(np.mean(y*y))),.85/max(.001,peak));y*=gain
 run(['ffmpeg','-v','error','-y','-f','f32le','-ac','1','-ar',str(sr),'-i','pipe:0','-map_metadata','-1','-c:a','libmp3lame','-b:a','72k',str(out/(k+'.mp3'))],y.tobytes())
 print(k,round(len(y)/sr,2),round(20*np.log10(np.sqrt(np.mean(y*y))),1))
def excerpt(y,start,dur):return y[int(start*sr):int((start+dur)*sr)].copy()
for r in refs:
 k=r['id'];y=load(k);r['outputs']=[];meta={}
 if k in ('cicada','leaf','ac','fridge','rain','washer'):
  t,d,overlap,db={'cicada':(2,32,1.4,-15.5),'leaf':(.75,26,1.75,-16.5),'ac':(5,16,1.3,-15),'fridge':(.65,17,1.1,-16),'rain':(1,22,1.5,-16),'washer':(.45,14,.7,-17)}[k]
  sub=excerpt(y,t,d);n=min(int(overlap*sr),len(sub)//4);window=np.linspace(0,np.pi/2,n);seam=sub[-n:]*np.cos(window)+sub[:n]*np.sin(window);sub=np.concatenate([sub[n:-n],seam])
  encode(k,sub,db);meta[k]=dict(start=t,seconds=len(sub)/sr,loopcrossfade=n/sr)
 elif k in ('asphalt','gravel','wood','paper','door','tile'):
  # Detect each distinct contact, join the heel and toe as one sample.
  env=uniform_filter1d(np.abs(y),int(.018*sr))[::int(.005*sr)]
  pk,_=find_peaks(env,height=max(.001,env.max()*(.07 if k=='asphalt' else .085)),distance=(.44 if k=='asphalt' else .47)/.005,prominence=env.max()*.035)
  print('onsets',k,np.round(pk*.005,2))
  m={'asphalt':6,'wood':5,'gravel':6,'paper':3,'door':2,'tile':6}[k]
  use=pk[:m] if k!='asphalt' else pk[1:m+1]
  for i,peak in enumerate(use):
   p=peak*.005; prev=pk[np.flatnonzero(pk==peak)[0]-1]*.005 if peak!=pk[0] else -.9
   st=max(0,p-(.125 if k=='asphalt' else .20), .5*(p+prev))
   length={'door':.78,'paper':.44,'asphalt':.385,'gravel':.49,'wood':.40,'tile':.44}[k]
   segment=excerpt(y,st,length);nf=min(len(segment)//4,int(.025*sr))
   segment[:nf]*=np.linspace(0,1,nf);segment[-nf:]*=np.linspace(1,0,nf)
   o=k+str(i);encode(o,segment,-19 if k in ('asphalt','wood','gravel','tile') else -18);meta[o]=dict(start=st,seconds=len(segment)/sr)
 elif k=='rail':
  # Retain the true Japanese warning signal and passing train as one timed event.
  # Choose interval containing the loudest rolling-energy period, with run-in and run-out.
  energy=uniform_filter1d(y*y,int(1.0*sr))[::sr];peak=int(np.argmax(energy))
  st=max(0, min(len(y)/sr-36,peak-20));segment=excerpt(y,st,36)
  for edge,n in [('a',int(2.5*sr)),('b',int(3*sr))]:
   if edge=='a':segment[:n]*=np.linspace(0,1,n)
   else:segment[-n:]*=np.linspace(1,0,n)
  encode(k,segment,-15);meta[k]=dict(start=st,seconds=len(segment)/sr)
 else:
  segment=y.copy();nf=int(.030*sr);segment[:nf]*=np.linspace(0,1,nf);segment[-nf:]*=np.linspace(1,0,nf)
  encode(k,segment,-17);meta[k]=dict(start=0,seconds=len(segment)/sr)
 r['outputs']={o+'.mp3':{**inf,'sha256':hashlib.sha256((out/(o+'.mp3')).read_bytes()).hexdigest()} for o,inf in meta.items()}
(out/'credits.json').write_text(json.dumps(dict(changes='Edited excerpts; downmix to mono, level matching, fades; ambient loops crossfaded. Runtime places recordings in the 3D scene. No music.',sources=refs),indent=2,ensure_ascii=False))
(out/'CREDITS.txt').write_text('YOMICHI 2004 — field recordings and foley\n\nChanges: excerpts, fades/crossfades, downmix, level matching, MP3 encoding and in-game spatialisation. Filenames and source checksums: credits.json. No endorsement implied.\n\n'+'\n\n'.join(f'{r["title"]} — {r["author"]}\n{r["source"]}\n{r["license"]}' for r in refs)+'\n')
