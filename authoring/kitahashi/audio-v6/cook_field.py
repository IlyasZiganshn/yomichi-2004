"""Render licensed natural insect recordings for looping, never music.
Decode to mono, preserve temporal content, equal-power crossfade actual ends,
conservative RMS target; no added synthesized samples.
"""
from pathlib import Path
import subprocess,numpy as np,hashlib,json,math
P=Path(__file__).resolve().parent;H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=[
 ('higurashi.ogg','higurashi.mp3','Σ64','Tanna japonensis v01.ogg','2011-07-17','Asao, Kawasaki, Kanagawa, Japan','https://commons.wikimedia.org/wiki/File:Tanna_japonensis_v01.ogg','https://creativecommons.org/licenses/by/4.0/','https://upload.wikimedia.org/wikipedia/commons/3/3b/Tanna_japonensis_v01.ogg',.9),
 ('night-insects.ogg','night-insects.mp3','ISAKA Yoji (Cory)','Suzumushi 06z3286.ogg','2006-09-08','Amarube, Hyogo, Japan','https://commons.wikimedia.org/wiki/File:Suzumushi_06z3286.ogg','https://creativecommons.org/licenses/by/2.1/jp/deed.en','https://upload.wikimedia.org/wikipedia/commons/7/7d/Suzumushi_06z3286.ogg',.7)]
rows={}
for src,dst,author,title,date,loc,page,license,url,fade in meta:
 p=P/src;rate=32000;x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-ac','1','-ar',str(rate),'-']),'<f4').astype(np.float64)
 n=int(fade*rate);assert len(x)>n*3 and np.isfinite(x).all()
 theta=np.linspace(0,np.pi/2,n,endpoint=True);blend=x[-n:]*np.cos(theta)+x[:n]*np.sin(theta);y=np.r_[blend,x[n:-n]]
 rms=np.sqrt(np.mean(y*y));gain=min(.88/max(abs(y).max(),1e-9),10**(-23/20)/max(rms,1e-9));y=(y*gain).astype('<f4')
 q=P/dst;subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(rate),'-ac','1','-i','-','-c:a','libmp3lame','-b:a','96k',str(q)],input=y.tobytes(),check=True)
 r={'title':title,'author':author,'date':date,'location':loc,'page':page,'license':license,'url':url,'sourceSHA256':H(p),'runtimeSHA256':H(q),'sourceDuration':len(x)/rate,'loopDuration':len(y)/rate,'loopFadeSeconds':fade,'rmsDbFS':20*math.log10(np.sqrt(np.mean(y.astype(float)**2))),'peak':float(np.max(abs(y))),'changes':'mono downmix, 32kHz, actual-source equal-power seam crossfade, gain normalization, MP3 packaging; no new music'}
 rows[dst]=r;print(dst,r['loopDuration'],r['rmsDbFS'],r['peak'],r['runtimeSHA256'])
(P/'credits.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
