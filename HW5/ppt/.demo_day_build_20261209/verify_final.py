from pathlib import Path
import json,zipfile,xml.etree.ElementTree as E,hashlib,io
from PIL import Image,ImageDraw,ImageFont
from openpyxl import load_workbook
root=Path(__file__).parent
deck=root.parent/'HW4_HW5_Demo_Day_초안1.pptx'
receipt=json.loads((root/'validation_receipt.json').read_text(encoding='utf-8'))
assert hashlib.sha256(deck.read_bytes()).hexdigest()==receipt['finalSha256']
ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
with zipfile.ZipFile(deck) as z:
    assert len([n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')])==13
    fonts=[n for n in z.namelist() if n.startswith('ppt/fonts/')]
    print('Embedded fonts:',len(fonts))
    media=[n for n in z.namelist() if n.startswith('ppt/media/')]
    assert all(len(z.read(n))>0 for n in media)
    print('Nonempty embedded media:',len(media))
    for i in range(1,14):
        note=E.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml'))
        texts=[n.text for n in note.findall('.//a:t',ns)]
        assert 'Notes' in texts and 'Sources' in texts,(i,texts)
        paras=note.findall('.//p:sp[p:txBody]/p:txBody/a:p',ns)
        headings=[]
        for p in paras:
            t=''.join(n.text or '' for n in p.findall('.//a:t',ns))
            if t in ('Notes','Sources'):
                assert any(r.get('b') in ('1','true') for r in p.findall('.//a:rPr',ns)),(i,t)
                headings.append(t)
        assert len(headings)==2
        if i==1: print('Cover notes:',texts[:5])
    print('All 13 speaker-note bodies verified')
    for n in [n for n in z.namelist() if n.startswith('ppt/embeddings/') and n.endswith('.xlsx')]:
        wb=load_workbook(io.BytesIO(z.read(n)),data_only=False)
        print(n,list(wb.active.values))
    for n in [n for n in z.namelist() if n.startswith('ppt/charts/chart') and n.endswith('.xml')]:
        xml=E.fromstring(z.read(n))
        cats=[v.text for v in xml.findall('.//c:cat//c:strCache/c:pt/c:v',ns)]
        vals=[v.text for v in xml.findall('.//c:val//c:numCache/c:pt/c:v',ns)]
        print(n,cats,vals)
images=sorted((root/'final_preview').glob('slide-*.png'))
assert len(images)==13
sheet=Image.new('RGB',(4*400,4*250),(230,230,230))
font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',15)
for i,p in enumerate(images):
    im=Image.open(p).convert('RGB').resize((400,225),Image.Resampling.LANCZOS)
    x=(i%4)*400;y=(i//4)*250;sheet.paste(im,(x,y+25));ImageDraw.Draw(sheet).text((x+8,y+3),str(i+1),font=font,fill='black')
sheet.save(root/'final_preview/contact_sheet.png')
print('Final SHA256',receipt['finalSha256'],'bytes',deck.stat().st_size)
