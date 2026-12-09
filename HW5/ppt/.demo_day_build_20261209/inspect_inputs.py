from pathlib import Path
import zipfile,json,sys,hashlib,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFont
import pdfplumber
sys.stdout.reconfigure(encoding='utf-8')
root=Path(r'D:\Workspace\Computer Graphics');work=Path(__file__).parent
theme=root/'HW5/ppt/Purple Theme.thmx'
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
with zipfile.ZipFile(theme) as z:
    print('THEME PARTS',z.namelist())
    manifest={}
    for name in z.namelist():
        if name.endswith('.xml') and '/theme' in name:
            text=z.read(name).decode('utf-8');(work/Path(name).name).write_text(text,encoding='utf-8')
            xml=ET.fromstring(text)
            print('PART',name)
            for e in xml.findall('.//a:clrScheme',ns):print('COLORS',ET.tostring(e,encoding='unicode'))
            for e in xml.findall('.//a:fontScheme',ns):print('FONTS',ET.tostring(e,encoding='unicode'))
        if name.lower().endswith(('.jpg','.png','.jpeg')):
            target=work/('theme_'+Path(name).name);target.write_bytes(z.read(name));print('IMAGE',target.name,Image.open(target).size)
with pdfplumber.open(root/'HW4/report/HW4 Report_2024-10189-한재준.pdf') as pdf:
    pages=[f'PAGE {i+1}\n'+(p.extract_text() or '') for i,p in enumerate(pdf.pages)]
(work/'hw4_report_text.txt').write_text('\n\n'.join(pages),encoding='utf-8')
print('HW4 REPORT',len(pages),'pages')
for part in pages:
    lines=part.splitlines();heads=[x for x in lines if (len(x)<110 and any(t in x.lower() for t in ('3-','4-','shadow','bloom','reflection','hemicube','fresnel','refraction','평면','굴절','천장')))]
    print(lines[0], '\n'.join(heads))
paths=[root/'HW5/code/pictures/Cornell Box.jpg',root/'HW5/code/pictures/HW4_render.png',root/'HW5/code/outputs/rendered_cornell_box.png',*sorted((root/'HW4/report_assets').glob('*.png'))]
thumbs=[]
for p in paths:
    img=Image.open(p).convert('RGB');print('SOURCE',str(p.relative_to(root)),img.size)
    img.thumbnail((440,290));tile=Image.new('RGB',(480,335),'white');tile.paste(img,((480-img.width)//2,29));ImageDraw.Draw(tile).text((8,7),p.name,font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',16),fill='black');thumbs.append(tile)
sheet=Image.new('RGB',(480*4,335*((len(thumbs)+3)//4)),(210,210,210))
for i,im in enumerate(thumbs):sheet.paste(im,((i%4)*480,(i//4)*335))
sheet.save(work/'sources_contact_sheet.png')
