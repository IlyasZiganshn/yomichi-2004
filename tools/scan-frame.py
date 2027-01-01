"""Audit colour in reproducible image-space regions alongside a displayed frame. Numbers never substitute for looking at the image."""
from pathlib import Path
import numpy as np,sys
from PIL import Image
im=np.array(Image.open(sys.argv[1]).convert('RGB'));h,w=im.shape[:2]
for k,x0,y0,x1,y1 in [('central dry asphalt',.47,.77,.56,.87),('sky',.57,.03,.66,.11),('left edge',.04,.72,.15,.78)]:
 a=im[int(h*y0):int(h*y1),int(w*x0):int(w*x1)];print(k,a.reshape(-1,3).mean(0).round(1),np.percentile(a,50,axis=(0,1)).round(1))
