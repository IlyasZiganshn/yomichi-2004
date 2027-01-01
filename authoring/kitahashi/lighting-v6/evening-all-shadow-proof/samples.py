from pathlib import Path
import gzip,struct,json,hashlib
import numpy as np
D=Path(__file__).resolve().parent;R=D.parents[2];A=R/'v6-r7-native-evening/mixed-sun';C=R/'v6-r7-prepared-evening/authored';B=R/'v6-r7-native-evening/main';p=json.load(open(C/'lighting-profile.json'));rec=json.load(open(A/'mixed-ground-report.json'));lock=json.load(open(B/'optical-lock.json'));s=lambda b:hashlib.sha256(b).hexdigest();assert rec['lightingProfile']['sourceSHA256']==s((C/'lighting-profile.json').read_bytes()) and lock['canonicalGeometry']==rec['canonicalGeometry']=='122a1c6f7f350917b8f6c826597ececaf0b0ba417c7eeadd329c827e0aed925b';assert p['kind']=='evening' and p['localTime']=='2004-08-16T18:20:00+09:00' and p['solarEoverPi'][0]>0
data=(A/'mixed-ground.bin.gz').read_bytes();assert s(data)==rec['sha256'];raw=gzip.decompress(data);assert s(raw)==rec['rawHash'] and raw==(A/'mixed-ground.raw').read_bytes();magic,w,h,l=struct.unpack_from('<4I',raw);assert(magic,w,h,l)==(0x314d5359,640,1536,2);v=np.frombuffer(raw,'u1',offset=16).reshape(l,h,w,2);v0=v[0];valid=v0[:,:,1]>0;assert valid.sum()==974665 and int(v0[:,:,0][valid].max())==0
# Independent spatial stratification: 32×48 uniform physical world cells,
# closest valid texel to each cell center. Every part of valid region represented.
samples=[]
for iy in range(48):
 for ix in range(32):
  x0=ix*w//32;x1=(ix+1)*w//32;y0=iy*h//48;y1=(iy+1)*h//48
  ys,xs=np.where(valid[y0:y1,x0:x1]);assert len(ys)>0
  yy=ys+y0;xx=xs+x0;k=np.argmin((yy-(y0+y1-1)/2)**2+(xx-(x0+x1-1)/2)**2);x=int(xx[k]);y=int(yy[k]);X=8+(y+.5)/h*60;Z=4+(x+.5)/w*32;samples.append((x,y,X,Z,int(v0[y,x,1])))
# Edge cells nearest regional corners incl first/last valid sample.
for y in [0,1,h-2,h-1]:
 for x in [0,1,w-2,w-1]:
  if valid[y,x]:samples.append((x,y,8+(y+.5)/h*60,4+(x+.5)/w*32,int(v0[y,x,1])))
with (D/'samples.tsv').open('w') as f:
 f.write(' '.join(map(str,p['solarDirection']+[p['solarDiskRadiusRad']]))+'\n')
 for a in samples:f.write('\t'.join(map(str,a))+'\n')
(D/'atlas-binding.json').write_text(json.dumps(dict(canonicalGeometry=lock['canonicalGeometry'],inputDigest=rec['geometryDigest'],profileSHA256=s((C/'lighting-profile.json').read_bytes()),profileKind=p['kind'],localTime=p['localTime'],solarDirection=p['solarDirection'],solarElevationDegrees=p['solarElevationDegrees'],solarDiskRadiusRad=p['solarDiskRadiusRad'],solarEoverPi=p['solarEoverPi'],reportSHA256=s((A/'mixed-ground-report.json').read_bytes()),gzipSHA256=s(data),rawSHA256=s(raw),width=w,height=h,region0ValidTexels=int(valid.sum()),region0TotalTexels=w*h,region0MinVisibility=int(v0[:,:,0][valid].min()),region0MaxVisibility=int(v0[:,:,0][valid].max()),regionOneStats=rec['regionStats'][1],spatialStrata=[32,48],samples=len(samples)),indent=2))
print('Actual all-shadow atlas hash/counters verified:',len(samples),'spatial world samples')
