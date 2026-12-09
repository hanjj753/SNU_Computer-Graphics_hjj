from pathlib import Path
import json,hashlib,zipfile,xml.etree.ElementTree as ET
from PIL import Image
from docx import Document

root=Path(r'D:\Workspace\Computer Graphics');work=Path(__file__).parent
assets=work/'assets';assets.mkdir(exist_ok=True)
info={}
def crop(name,path,uv):
    im=Image.open(path).convert('RGB');w,h=im.size
    im=im.crop((round(uv[0]*w),round(uv[1]*h),round(uv[2]*w),round(uv[3]*h)))
    p=assets/f'{name}.png';im.save(p)
    info[name]={'path':str(p),'width':im.width,'height':im.height,'source':str(path.relative_to(root)),'crop':uv}
    return p
real=root/'HW5/code/pictures/Cornell Box.jpg'
hw4=root/'HW5/code/pictures/HW4_render.png'
hw5=root/'HW5/code/outputs/rendered_cornell_box.png'
crop('cover_real',real,(.245,0,.83,1))
for name,path in [('real',real),('hw4',hw4),('hw5',hw5)]:
    crop(name+'_overview',path,(.25,.23,.79,.93))
    crop(name+'_cup',path,(.32,.64,.53,.92))
    crop(name+'_ceiling',path,(.285,.295,.735,.455))
    crop(name+'_box',path,(.45,.43,.64,.66))
crop('hw4_surface',root/'HW4/report_assets/box_closeup.png',(0,0,1,1))
crop('great_hall',root/'HW4/report_assets/code_extra_latest.png',(.10,.065,.90,.95))
doc=Document(root/'HW5/report/HW5 Report_2024-10189-한재준.docx')
figures=[]
for p in doc.paragraphs:
    for b in p._p.xpath('.//a:blip'):
        from docx.oxml.ns import qn
        rel=doc.part.related_parts[b.get(qn('r:embed'))]
        fp=assets/f'archived_figure_{len(figures)+1:02d}.png';fp.write_bytes(rel.blob);figures.append(fp)
assert len(figures)==11
def panel(name,source,col,row=0,three=False):
    im=Image.open(source).convert('RGB')
    assert im.size in [(972,808),(972,398),(1464,398)]
    x=col*492;y=row*410+38
    im=im.crop((x,y,x+480,y+360))
    im=im.crop((0,72,480,342))
    fp=assets/f'{name}.png';im.save(fp)
    info[name]={'path':str(fp),'width':im.width,'height':im.height,'source':str(source.relative_to(root)),'crop':'header removed, normalized y .2-.95'}
panel('indirect_off',figures[2],0,0);panel('indirect_on',figures[2],1,0)
panel('hard_shadow',figures[2],0,1);panel('soft_shadow',figures[2],1,1)
panel('reflection_off',figures[3],0);panel('reflection_on',figures[3],1)
for i,n in enumerate((16,128,1024)):
    im=Image.open(figures[6]).convert('RGB').crop((i*492,38,i*492+480,398))
    fp=assets/f'spp_{n}.png';im.save(fp)
    info[f'spp_{n}']={'path':str(fp),'width':480,'height':360,'source':str(figures[6].relative_to(root))}
    zoom=im.crop((round(.32*480),round(.64*360),round(.53*480),round(.92*360)))
    fp=assets/f'spp_{n}_cup.png';zoom.save(fp)
    info[f'spp_{n}_cup']={'path':str(fp),'width':zoom.width,'height':zoom.height,'source':info[f'spp_{n}']['source']}
(work/'assets.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
stats=json.loads((root/'HW5/code/outputs/rendered_cornell_box.json').read_text(encoding='utf-8'))
(work/'final_render_stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
print('Prepared',len(info),'assets')
with zipfile.ZipFile(work/'theme_seed.pptx') as z:
    ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
    for name in ['ppt/slideMasters/slideMaster1.xml','ppt/slideLayouts/slideLayout1.xml']:
        xml=ET.fromstring(z.read(name));print(name,'shapes',len(xml.findall('.//p:sp',ns)))
        print([(e.attrib,e.find('.//a:xfrm',ns).attrib if e.find('.//a:xfrm',ns) is not None else None) for e in xml.findall('.//p:sp',ns)][:2])
