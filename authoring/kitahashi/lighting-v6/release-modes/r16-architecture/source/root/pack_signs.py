from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,numpy as np
root=Path('r16-root/sign-original');out=Path('r16-root/sign-r16');out.mkdir(exist_ok=True)
layout={166:(16,16,992,108),167:(16,172,768,105),168:(16,312,768,82),169:(816,172,128,256),170:(816,460,160,288),171:(16,440,768,256)}
pad=12
a=Image.new('RGB',(1024,1024),(45,45,45));receipt={};rng=np.random.default_rng(20040816)
fontdir=Path('/usr/share/fonts/opentype/noto')
def font(sz,bold=False):return ImageFont.truetype(str(fontdir/('NotoSansCJK-Bold.ttc' if bold else 'NotoSansCJK-Regular.ttc')),int(sz*3),index=0)
def typ(d,w,text,y,size,color,b=False):
 f=font(size,b);bb=d.textbbox((0,0),text,font=f);d.text(((w*3-(bb[2]-bb[0]))/2-bb[0],y*3-bb[1]),text,font=f,fill=color)
tones={166:((54,85,82),(223,214,174)),167:((82,66,48),(233,222,184)),168:((212,212,187),(50,86,79)),169:((221,218,186),(61,76,60)),170:((191,190,159),(52,76,70)),171:((186,187,170),(65,79,75))}
lines={166:[('星野写真館',8,62,True),('HOSHINO PHOTO SERVICE  ／  現像・プリント',77,15,False)],167:[('中華そば　菊屋',9,59,True),('自家製麺',79,17,False)],168:[('ひなた コインランドリー',8,43,True),('COIN LAUNDRY',57,14,False)],169:[('営',19,55,True),('業',79,55,True),('中',139,55,True),('九時至六時',219,15,False)],170:[('写',28,77,True),('真',111,77,True),('現 像',236,25,False)],171:[('35mm フィルム',32,83,True),('カラー現像 ・ 証明写真',166,39,False)]}
for k,(x,y,w,h) in layout.items():
 original=Image.open(root/f'{k}.png').convert('RGB')
 bg,ink=tones[k];im=Image.new('RGB',(w*3,h*3),bg);d=ImageDraw.Draw(im);d.rectangle((2*3,2*3,(w-2)*3,(h-2)*3),outline=ink,width=2*3)
 for t,Y,size,b in lines[k]:typ(d,w,t,Y,size,ink,b)
 # 3x rasterization retains clear outlines and proper physical aspect. Extremely subtle print/weather variance only.
 im=im.resize((w,h),Image.Resampling.LANCZOS);arr=np.array(im,dtype=float);noise=rng.normal(0,.65,(h,w,1));Y,X=np.mgrid[:h,:w];edge=np.exp(-np.minimum.reduce([X,Y,w-1-X,h-1-Y])/3.5);arr=np.clip(arr+noise-1.8*edge[...,None],0,255).astype('uint8')
 data=np.pad(arr,((pad,pad),(pad,pad),(0,0)),mode='edge');a.paste(Image.fromarray(data),(x-pad,y-pad))
 receipt[k]={'rect':[x,y,w,h],'sourceSHA256':hashlib.sha256((root/f'{k}.png').read_bytes()).hexdigest(),'sourceSize':original.size,'text':[t[0] for t in lines[k]],'lettering':'original project Japanese text, re-typeset with Noto Sans CJK; no foreign art'}
a.save(out/'sign-originals-r16.webp',lossless=True,method=6)
receipt['atlasSHA256']=hashlib.sha256((out/'sign-originals-r16.webp').read_bytes()).hexdigest()
(out/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
print(receipt)
