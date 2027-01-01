#!/usr/bin/env python3
"""Exact incremental night meter v1 -> robust q95 high percentile. One source file
only; avoids tiny 2%-coverage fixture solely controlling a lit street exposure.
No runtime mutation. Actual A/B required before shipping."""
import argparse,json,hashlib,re
from pathlib import Path
SHA=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def run(stage,oldReceipt,out):
 v1=json.loads(oldReceipt.read_text());p=stage/'optical-module.js';r=stage/'render.js';assert SHA(p)==v1['overlaySHA256']['optical-module.js'] and SHA(r)==v1['overlaySHA256']['render.js'];s=p.read_text();assert s.count('geomWeight*.98')==1 and s.count('q98')==3 and s.count('first98')==3;new=s.replace('geomWeight*.98','geomWeight*.95').replace('q98','q95').replace('first98','first95').replace('98th leaves','95th leaves').replace('98th geometry','95th geometry');out.mkdir(exist_ok=False);(out/'optical-module.js').write_text(new);receipt={'status':'SOURCE_INCREMENT_READY','profileSHA256':v1['profileSHA256'],'nativeInputDigest':v1['nativeInputDigest'],'oldOpticalModuleSHA256':SHA(p),'newOpticalModuleSHA256':SHA(out/'optical-module.js'),'renderJSUnchangedSHA256':SHA(r),'oldV1OverlayReceiptSHA256':SHA(oldReceipt),'change':'sole bright-area percentile q98 -> q95. Lower 18% geometry and true-sky policies unchanged. Small bulbs may approach white; broad materials protected by independent q90 cap. No artificial dimming.'};(out/'increment-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2));sh=out.parent/'egl-q95-increment';sh.mkdir(exist_ok=False);prefix='#version 300 es\nprecision highp float;precision highp int;\n';meter=re.search(r'export const meterFS=`(.*?)`;',new,re.S)[1];full=re.search(r'const full=II\+`(.*?)`;',r.read_text(),re.S)[1];(sh/'meter.vert').write_text(prefix+full);(sh/'meter.frag').write_text(prefix+meter)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',type=Path);p.add_argument('oldReceipt',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.stage,a.oldReceipt,a.out)
