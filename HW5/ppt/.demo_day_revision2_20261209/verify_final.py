from pathlib import Path
import zipfile,xml.etree.ElementTree as E,json,re,hashlib,io
from PIL import Image
from openpyxl import load_workbook
W=Path(__file__).parent;deck=W.parent/'HW4_HW5_Demo_Day_초안2.pptx'
receipt=json.loads((W/'validation_receipt_final.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(deck)==receipt['finalSha256']
assert sha(W.parent/'HW4_HW5_Demo_Day_초안1.pptx')=='94426048f787af97a94a53eeda8f13828e6d1b668a31c4a0cc9688b6b4b0b010'
ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
with zipfile.ZipFile(deck) as z:
    slides=[n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',n)]
    assert len(slides)==27
    assert len([n for n in z.namelist() if n.startswith('ppt/fonts/')])==2
    for n in z.namelist():
        if n.startswith('ppt/media/'):assert len(z.read(n))>0
    for i in range(1,28):
        root=E.fromstring(z.read(f'ppt/slides/slide{i}.xml'))
        texts=[t.text or '' for t in root.findall('.//a:t',ns)]
        alltext='\n'.join(texts)
        assert not re.search(r'HW4_extra|Great Hall|code_extra|[ぁ-ヿ]|하세요|습니다|했습니다|보세요',alltext),(i,alltext)
        if i==1:
            assert texts[0]=='실제 사진과 HW4, HW5 결과 비교'
            assert len(root.findall('.//p:pic',ns))==3
        note=E.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml'))
        notetext='\n'.join(t.text or '' for t in note.findall('.//a:t',ns))
        assert not re.search(r'HW4_extra|Great Hall|code_extra',notetext)
        for heading in ('Notes','Sources'):
            paras=note.findall('.//p:sp[p:txBody]/p:txBody/a:p',ns)
            match=[p for p in paras if ''.join(t.text or '' for t in p.findall('.//a:t',ns))==heading]
            assert len(match)==1
            assert any(r.get('b') in ('1','true') for r in match[0].findall('.//a:rPr',ns))
    books=[n for n in z.namelist() if n.startswith('ppt/embeddings/') and n.endswith('.xlsx')]
    assert len(books)==2
    print('Native chart data:',[list(load_workbook(io.BytesIO(z.read(n)),data_only=False).active.values) for n in books])
previous=json.loads((W/'previous_preview_hashes.json').read_text(encoding='utf-8-sig'))
changed=[]
for entry in previous:
    p=Path(entry['Path'])
    im=Image.open(p);assert im.size==(1280,720)
    if sha(p).upper()!=entry['Hash']:changed.append(p.name)
assert set(changed)=={'slide-04.png','slide-17.png','slide-18.png','slide-20.png'},changed
assert json.loads((W/'final_preview/text_overflow.json').read_text(encoding='utf-8-sig'))==[]
print('27 full-size slides; 27 speaker notes; 2 embedded fonts; 2 native charts; no excluded content; no text overflow')
print('Changed preview pages:',changed)
print('Original draft preserved; output',deck.stat().st_size,'bytes; SHA256',sha(deck))
