#!/usr/bin/env python3
"""Optional camera-display-only night shoulder, after exposure-only actual A/B.
Preserve 18% gray, linear lows, hues and native radiance. Monotonic power shoulder
continuous value and derivative at knee. Never use to mask geometry or lighting bugs."""
import argparse,hashlib,json,math
from pathlib import Path
SHA=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest();
def srgb(v):return 12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055
def mapY(y,q):
 k=.48;s=max(y-k,0);return y if y<=k else k+(1-k)*(1-(1+s/(q*(1-k)))**(-q))
def main(a):
 p=json.loads((a.stage/'lighting-profile.json').read_text());assert p['kind']=='night';src=a.stage/'photographic.mjs';s=src.read_text();anchor='float s=max(y-k,0.);float Y=y<=k?y:k+s/(1.+s/(1.-k));';assert s.count(anchor)==1;q=a.shoulder;assert 0<q<=1
 new=anchor.replace('k+s/(1.+s/(1.-k))',f'k+(1.-k)*(1.-pow(1.+s/({q:.8f}*(1.-k)),-{q:.8f}))');out=a.out;out.mkdir(exist_ok=False);(out/'photographic.mjs').write_text(s.replace(anchor,new,1));xx=[0,.018,.18,.48,.6,.8,1,2.45,4,9,45,100,400,1000,10000];rows=[{'linearInput':x,'oldDisplayY':mapY(x,1),'newDisplayY':mapY(x,q),'oldSRGB8':round(255*srgb(mapY(x,1))),'newSRGB8':round(255*srgb(mapY(x,q)))}for x in xx];assert all(rows[i]['newDisplayY']<rows[i+1]['newDisplayY'] for i in range(len(rows)-1)) and abs((mapY(.48+1e-7,q)-.48)/1e-7-1)<1e-6 and mapY(.18,q)==.18
 rec={'status':'OPTIONAL_SOURCE_OVERLAY_READY','profileSHA256':SHA(a.stage/'lighting-profile.json'),'oldSHA256':SHA(src),'newSHA256':SHA(out/'photographic.mjs'),'q':q,'knee':.48,'method':'global hue-preserving monotonic camera-display shoulder; slope1 at knee, middle gray/linear lows unchanged, extra high-range headroom; no native energy changes','proofCases':rows,'notes':'Actual exposure-only A/B first; use only if broad light and material highlights still clip. Actual luminaires can remain physically near-white.'};(out/'highlight-receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',type=Path);p.add_argument('out',type=Path);p.add_argument('--shoulder',type=float,default=.25);main(p.parse_args())
