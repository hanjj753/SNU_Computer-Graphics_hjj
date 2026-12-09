from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import zipfile,xml.etree.ElementTree as E,json,re
W=Path(__file__).parent
font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',15)
for group in range(3):
    board=Image.new('RGB',(1200,750),(229,229,229))
    for idx in range(9):
        n=group*9+idx+1;p=W/'native_preview'/f'slide-{n:02}.png'
        im=Image.open(p).convert('RGB').resize((400,225),Image.Resampling.LANCZOS)
        x=idx%3*400;y=idx//3*250;board.paste(im,(x,y+25))
        ImageDraw.Draw(board).text((x+8,y+3),str(n),font=font,fill='black')
    board.save(W/f'contact_{group+1}.png')
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
with zipfile.ZipFile(W/'candidate_themed.pptx') as z:
    texts=[]
    for i in range(1,28):
        root=E.fromstring(z.read(f'ppt/slides/slide{i}.xml'))
        t='\n'.join(n.text or '' for n in root.findall('.//a:t',ns))
        texts.append(f'PAGE {i}\n{t}')
        assert not re.search(r'HW4_extra|Great Hall|code_extra|[ぁ-ヿ]|하세요|습니다|했습니다|보세요',t),(i,t)
    (W/'visible_text.txt').write_text('\n\n'.join(texts),encoding='utf-8')
print('27 slides: no excluded scene or polite slide phrasing')
