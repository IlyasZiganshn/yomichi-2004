#!/usr/bin/env python3
"""Reproducible scene-linear sky fields. A low-resolution solid-angle average is the exact native input.
Day is the original measured CC0 sky, byte-identical. Evening is a clear spherical-atmosphere
single-scatter reference, not a photographed local weather forecast; night is a new-moon sky,
photometric airglow and catalogued stars. See SKY-SOURCES.md for assumptions and sources.
"""
from __future__ import annotations
import argparse,csv,datetime as dt,gzip,hashlib,json,math,pathlib,shutil
import numpy as np
from scipy.ndimage import map_coordinates
D=pathlib.Path(__file__).resolve().parent
V5_SUN=np.array([-.5919413022675578,.7631466064581747,.2592542221857912]); V5_RGB=np.array([3.791770896,3.4980663,2.849058445])
LAT,LON=35.01,135.77 # explicitly fictional central-Honshu location; +X east, -Z north
LOCAL=dt.timezone(dt.timedelta(hours=9)); DAY=(2004,8,16)
DAY_DISK=.00464257581; LUMA=np.array([.2126,.7152,.0722])
# Approx representative photopic conversion. 100,000 lux direct-normal daylight / (pi * V5 E/pi luminance)
DAY_UNIT_CD=100000/(math.pi*np.dot(V5_RGB,LUMA))
R=6371.; TOP=6471.; OBS=R+.002; HR,HM=8.,1.2
# Molecular Rayleigh coefficient, Mie scattering/absorption aerosol model, ozone absorption km^-1.
BR=np.array([.005802,.013558,.0331]); BM_S=np.array([.003996]*3); BM_E=np.array([.00444]*3); BO=np.array([.00065,.001881,.000085]); G=.8
CAT_URL='https://raw.githubusercontent.com/astronexus/HYG-Database/3bf37f4b2d5460e1278286320d1d62fab9b493c1/hyg/CURRENT/hygdata_v41.csv'
CAT_LICENSE='CC BY-SA 4.0'; CAT_LICENSE_URL='https://creativecommons.org/licenses/by-sa/4.0/'

def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def jsonwrite(p,v):pathlib.Path(p).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def date(h,m):return dt.datetime(*DAY,h,m,tzinfo=LOCAL)
def phase(t):
    # NOAA GML fractional-year equations. Geometric solar elevation, no artificial horizon lift.
    u=t.astimezone(dt.timezone.utc); hours=u.hour+u.minute/60+u.second/3600
    y=2*math.pi/(366 if u.year%4==0 else 365)*(u.timetuple().tm_yday-1+(hours-12)/24)
    eq=229.18*(.000075+.001868*math.cos(y)-.032077*math.sin(y)-.014615*math.cos(2*y)-.040849*math.sin(2*y))
    de=.006918-.399912*math.cos(y)+.070257*math.sin(y)-.006758*math.cos(2*y)+.000907*math.sin(2*y)-.002697*math.cos(3*y)+.00148*math.sin(3*y)
    ha=math.radians((hours*60+eq+4*LON)%1440/4-180)
    return horizon(de,ha)
def horizon(dec,ha):
    lat=math.radians(LAT); north=np.sin(dec)*math.cos(lat)-np.cos(dec)*np.cos(ha)*math.sin(lat)
    east=-np.cos(dec)*np.sin(ha); up=np.sin(dec)*math.sin(lat)+np.cos(dec)*np.cos(ha)*math.cos(lat)
    return np.stack([east,up,-north],axis=-1)
def jd(t):return t.timestamp()/86400+2440587.5
def lmst(t):
    # USNO approximate GMST, neglect UT1-UTC <.9s, longitude east positive.
    j=jd(t); j0=math.floor(j-.5)+.5; h=(j-j0)*24; d0=j0-2451545; T=(j-2451545)/36525
    return math.radians((6.697375+.065709824279*d0+1.0027379*h+.0000258*T*T+LON/15)%24*15)
def density(h):
    h=np.maximum(h,0.);return np.stack([np.exp(-h/HR),np.exp(-h/HM),np.maximum(0,1-np.abs(h-25)/15)],axis=-1)
def lengths(p,d):
    b=np.sum(p*d,axis=-1); pp=np.sum(p*p,axis=-1); a=b*b+TOP*TOP-pp
    s=np.maximum(0,-b+np.sqrt(np.maximum(0,a)))
    ground=(b<0)&(b*b+R*R-pp>0)
    return s,ground
def optical_depth(p,d,n=32):
    length,ground=lengths(p,d); q=np.linspace(0,1,n+1)**2; mid=(q[:-1]+q[1:])*.5; widths=np.diff(q)
    xyz=p[...,None,:]+d[...,None,:]*(length[...,None,None]*mid[:,None]); h=np.linalg.norm(xyz,axis=-1)-R
    od=(density(h)*widths[:,None]).sum(axis=-2)*length[...,None]
    return od,ground
def atten(od):return np.exp(-(od[...,0,None]*BR+od[...,1,None]*BM_E+od[...,2,None]*BO))
def solar_trans(s):
    od,ground=optical_depth(np.array([0.,OBS,0.]),s,n=128);return np.zeros(3) if ground else atten(od)
TOA=V5_RGB/solar_trans(V5_SUN) # extraterrestrial direct E/pi normalized to original daytime radiometry

def scatter_grid(s,w=192,h=96,n=64):
    # Uniform phi + uniform y, equal solid angle. Spherical ray integration with actual Earth shadow.
    u=(np.arange(w)+.5)*2*math.pi/w; v=(np.arange(h)+.5)/h
    cc=np.sqrt(1-v*v)[:,None]; d=np.stack(np.broadcast_arrays(cc*np.cos(u),v[:,None],cc*np.sin(u)),axis=-1).reshape(-1,3)
    p=np.array([0.,OBS,0.]); q=np.linspace(0,1,n+1)**2; mid=(q[:-1]+q[1:])*.5; widths=np.diff(q)
    out=[]
    for i in range(0,len(d),128):
        rays=d[i:i+128]; L,ground=lengths(p,rays); xyz=p+rays[:,None,:]*(L[:,None,None]*mid[:,None]); hgt=np.linalg.norm(xyz,axis=-1)-R
        rho=density(hgt); step=L[:,None]*widths; viewOD=np.cumsum(rho*step[...,None],axis=1)-.5*rho*step[...,None]; tr=atten(viewOD)
        od,blocked=optical_depth(xyz,s,n=32); sunTr=atten(od)*(~blocked)[...,None]
        mu=rays@s; pr=3/(16*math.pi)*(1+mu*mu); pm=(1-G*G)/(4*math.pi*np.power(1+G*G-2*G*mu,1.5))
        scat=rho[...,0,None]*BR*pr[:,None,None]+rho[...,1,None]*BM_S*pm[:,None,None]
        out.append(np.sum(tr*sunTr*scat*step[...,None],axis=1)*(math.pi*TOA))
    return np.concatenate(out).reshape(h,w,3)
def catalogue(src,out):
    """Separate adapted factual dataset; retain CC BY-SA license and exact upstream fingerprint."""
    rows=[]
    with open(src,newline='') as f:
        for r in csv.DictReader(f):
            if not r['mag'] or not r['rarad'] or not r['decrad']:continue
            m=float(r['mag']);
            if r['id']=='0' or not math.isfinite(m) or m>6.5:continue
            rows.append([int(r['id']),float(r['rarad']),float(r['decrad']),m])
    j={'version':1,'source':CAT_URL,'sourceSHA256':sha(src),'author':'David Nash / Astronexus, HYG v4.1','license':CAT_LICENSE,'licenseUrl':CAT_LICENSE_URL,'adaptation':'V magnitude <=6.5, Sol excluded, four columns id, J2000 RA rad, declination rad, apparent magnitude; no artificial points','columns':['id','raRadJ2000','decRadJ2000','vMag'],'stars':rows}
    data=json.dumps(j,separators=(',',':')).encode();pathlib.Path(out).write_bytes(gzip.compress(data,compresslevel=9,mtime=0));print('catalogue',len(rows),sha(out))
def star_sky(path,t,W,H):
    j=json.loads(gzip.decompress(path.read_bytes())); assert j['source']==CAT_URL and j['license']==CAT_LICENSE
    a=np.array(j['stars']); sky=horizon(a[:,2],lmst(t)-a[:,1]); sel=sky[:,1]>.005; sky=sky[sel]; mag=a[sel,3]
    # Photopic V-band zero magnitude point-source illuminance ~2.54e-6 lux. Atmosphere extinction is RGB.
    xyz=np.broadcast_to(np.array([0.,OBS,0.]),sky.shape); od,ground=optical_depth(xyz,sky,n=64); flux=2.54e-6*np.power(10.,-.4*mag)[:,None]*atten(od)
    flux=flux/DAY_UNIT_CD; x=np.mod(np.arctan2(sky[:,2],sky[:,0])/(2*math.pi),1)*W-.5; y=sky[:,1]*H-.5
    # Angular flux conserved through bilinear PSF deposition; HDR texture pixels are equal solid angle.
    res=np.zeros((H,W,3),dtype=np.float64); ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);fx=x-ix;fy=y-iy
    for dx in [0,1]:
        for dy in [0,1]:
            weight=(fx if dx else 1-fx)*(fy if dy else 1-fy); np.add.at(res,(np.clip(iy+dy,0,H-1),(ix+dx)%W),flux*weight[:,None]*(W*H/(2*math.pi)))
    actual=(res.sum(axis=(0,1))*2*math.pi/(W*H)).tolist();expect=flux.sum(axis=0).tolist();assert np.allclose(actual,expect,rtol=1e-10)
    return res,{'catalogueSHA256':sha(path),'visibleStars':len(mag),'catalogueTotal':len(a),'maxMag':6.5,'integratedFluxSceneUnits':actual,'siderealTimeDegrees':math.degrees(lmst(t)),'northPoleAltitudeDegrees':LAT}
def write_sky(path,rgb):
    a=np.empty((*rgb.shape[:2],4),dtype='<f2');a[:,:,:3]=np.clip(rgb,0,60000);a[:,:,3]=1;path.write_bytes(gzip.compress(a.tobytes(),compresslevel=7,mtime=0));return sha(path)
def horiz(rgb):
    h,w=rgb.shape[:2];return (rgb*np.arange(.5/h,1,1/h)[:,None,None]).mean(axis=(0,1))*2

def run(kind,src,out,stars):
    out.mkdir(parents=True,exist_ok=False); disk=DAY_DISK
    if kind=='day':
        for f in ['sky-display.bin.gz','sky-display.json','sky-angular.bin.gz','sky-radiance.json']:shutil.copyfile(src/f,out/f)
        s=V5_SUN;direct=V5_RGB;scale=1;time=date(14,30); sky=np.frombuffer(gzip.decompress((out/'sky-angular.bin.gz').read_bytes()),'<f2').reshape(48,96,4)[:,:,:3].astype(float)
        baseEV=-2.01775643; met={'baseEV':baseEV,'minEV':-5.,'maxEV':6.,'histMin':-12.,'histMax':5.}; starInfo=None; model='V5 measured calibrated sky, exact bytes retained; original art-directed solar orientation retained'
    else:
        # True seasonal geomagnetic/night sky direction. At 18:20 expect low western sun; astronomical night 22:00 new Moon.
        time=date(18,20) if kind=='evening' else date(22,0); s=phase(time); direct=TOA*solar_trans(s);scale=1 if kind=='evening' else 256
        W,H=1536,768; starInfo=None
        if kind=='night':
            # NPS natural moonless sky reference 250 microcd/m². Slight measured atmospheric airglow horizon enhancement
            # is bounded, no fake city glow/Milky Way. Airglow is luminance between stars, neutral approximate color.
            y=(np.arange(H)+.5)/H; a=(1+.24*(1-y)**2)*.00025/DAY_UNIT_CD
            sky=np.broadcast_to(a[:,None,None],(H,W,3)).copy(); star,starInfo=star_sky(stars,time,W,H);sky+=star; model='new-moon diffuse night airglow plus actual catalogued stellar flux, no fabricated moon or urban glow'
        else:
            lo=scatter_grid(s); xs=np.arange(W)/8-7/16; ys=np.arange(H)/8-7/16
            # Periodic longitude, clamped altitude. Interpolation stays nonnegative.
            yy,xx=np.meshgrid(np.clip(ys,0,lo.shape[0]-1),xs%lo.shape[1],indexing='ij');ext=np.concatenate((lo,lo[:,:1]),axis=1)
            sky=np.stack([map_coordinates(ext[:,:,i],[yy,xx],order=1,mode='nearest') for i in range(3)],axis=-1);model='clear spherical atmosphere single-scattering Rayleigh+Mie+ozone; actual Earth shadow, no LUT color grade; multiple scatter/clouds omitted'
        sky*=scale;direct*=scale; highsha=write_sky(out/'sky-display.bin.gz',sky)
        # Critical: native angular bake comes FROM actual display fp16 bytes, not a second approximate sky.
        high=np.frombuffer(gzip.decompress((out/'sky-display.bin.gz').read_bytes()),'<f2').reshape(H,W,4)[:,:,:3].astype(np.float32)
        sky=high.reshape(48,16,96,16,3).mean(axis=(1,3)); lowsha=write_sky(out/'sky-angular.bin.gz',sky)
        jsonwrite(out/'sky-display.json',{'width':W,'height':H,'encoding':'rgba16f-linear','bin':'sky-display.bin.gz','source':model,'sha256':highsha})
        # Use actual horizontal irradiance as sensor exposure baseline; at night clamp high end 4.5EV over adapted sky.
        day=4.049535482169402; e=float(np.dot(horiz(sky)+direct*max(0,s[1]),LUMA));baseEV=-math.log2(max(1e-20,e));met={'baseEV':baseEV,'minEV':baseEV-8,'maxEV':baseEV+6,'histMin':baseEV*-1-12,'histMax':baseEV*-1+5}
        jsonwrite(out/'sky-radiance.json',{'source':model,'references':'SKY-SOURCES.md','detail':{'file':'sky-display.bin.gz','size':[W,H],'sha256':highsha},'angular':{'file':'sky-angular.bin.gz','size':[96,48],'sha256':lowsha},'skyHorizontalRGB_EoverPi':horiz(sky).tolist(),'solarDirection':s.tolist(),'solarEoverPi':direct.tolist(),'radianceScale':scale,'stars':starInfo,'localTime':time.isoformat()})
    q={'version':1,'kind':kind,'localTime':time.isoformat(),'latitudeDegrees':LAT,'longitudeDegreesEast':LON,'worldAxes':'+X east, -Z north, +Y vertical; measured day historical orientation preserved','solarDirection':s.tolist(),'solarElevationDegrees':math.degrees(math.asin(s[1])),'solarEoverPi':direct.tolist(),'solarDiskRadiusRad':disk,'radianceScale':scale,'radianceUnitCdPerM2Approx':DAY_UNIT_CD/scale,'skyModel':model,'skyAngularSHA256':sha(out/'sky-angular.bin.gz'),'skyDisplaySHA256':sha(out/'sky-display.bin.gz'),'camera':met,'nightMoon':{'newMoonUTC':'2004-08-16T01:24:00Z','source':'https://eclipse.gsfc.nasa.gov/phase/phase2001gmt.html','included':False} if kind=='night' else None,'starInfo':starInfo}
    jsonwrite(out/'lighting-profile.json',q); print(kind,'solar altitude',q['solarElevationDegrees'],'direct',direct.tolist(),'sky E/pi',horiz(sky).tolist(),'base EV',baseEV)
    assert np.all(np.isfinite(s)) and abs(np.linalg.norm(s)-1)<1e-7 and np.all(np.isfinite(sky)) and np.all(sky>=0)
    if kind=='night':assert s[1]<math.sin(math.radians(-18)) and np.all(direct==0) and starInfo['visibleStars']>1000
    else:assert s[1]>0 and np.all(direct>0)
    return q
if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('catalogue');a.add_argument('csv',type=pathlib.Path);a.add_argument('out',type=pathlib.Path)
    a=sub.add_parser('generate');a.add_argument('kind',choices=['day','evening','night']);a.add_argument('source',type=pathlib.Path);a.add_argument('out',type=pathlib.Path);a.add_argument('--stars',type=pathlib.Path,default=D/'hyg-v41-mag65.json.gz')
    args=p.parse_args()
    if args.cmd=='catalogue':catalogue(args.csv,args.out)
    else:run(args.kind,args.source,args.out,args.stars)
