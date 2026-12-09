from pathlib import Path
import json
from PIL import Image,ImageOps,ImageDraw
import numpy as np
W=Path(__file__).parent;OLD=W.parent/'.demo_day_build_20261209'
O=W/'assets';O.mkdir(exist_ok=True)
A={k:v for k,v in json.loads((OLD/'assets.json').read_text(encoding='utf-8')).items() if k in ['real_overview','hw4_overview','hw5_overview','real_cup','hw5_cup','real_ceiling','hw5_ceiling','spp_16','spp_128','spp_1024']}
def add(key,source,box):
    im=Image.open(source).convert('RGB');x0,y0,x1,y1=box
    crop=im.crop((round(im.width*x0),round(im.height*y0),round(im.width*x1),round(im.height*y1)))
    p=O/(key+'.png');crop.save(p)
    A[key]={'path':str(p),'width':crop.width,'height':crop.height,'source':str(source),'crop':box}
for hw in (4,5):
    files=sorted((W/f'captures_hw{hw}').glob('*.png'))
    board=Image.new('RGB',(400*len(files),335),'white');d=ImageDraw.Draw(board)
    for i,p in enumerate(files):
        im=Image.open(p).convert('RGB')
        board.paste(ImageOps.contain(im,(400,300)),(400*i,30));d.text((400*i+8,8),p.stem,fill='black')
        add(f'hw{hw}_{p.stem}',p,(.25,.23,.79,.93))
        add(f'hw{hw}_{p.stem}_cup',p,(.32,.64,.53,.92))
        add(f'hw{hw}_{p.stem}_ceiling',p,(.285,.295,.735,.455))
        add(f'hw{hw}_{p.stem}_shadow',p,(.32,.73,.70,.94))
        add(f'hw{hw}_{p.stem}_box',p,(.445,.43,.65,.68))
    board.save(W/f'captures_hw{hw}_contact.png')
    baseline=np.asarray(Image.open(W/f'captures_hw{hw}/baseline.png')).astype(float)
    for p in files:
        diff=np.abs(np.asarray(Image.open(p)).astype(float)-baseline)
        print(hw,p.stem,'mean diff',round(diff.mean(),4),'changed',int((diff.max(axis=2)>0).sum()))
for p in sorted((W/'captures_hw5_cup').glob('*.png')):
    add('hw5hi_'+p.stem+'_cup',p,(.32,.64,.53,.92))
(W/'assets.json').write_text(json.dumps(A,ensure_ascii=False,indent=2),encoding='utf-8')
