from pathlib import Path
import zipfile,xml.etree.ElementTree as ET,sys
sys.stdout.reconfigure(encoding='utf-8')
w=Path(__file__).parent
ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
for name in ('theme_seed.pptx','candidate_raw.pptx','candidate_themed.pptx'):
    with zipfile.ZipFile(w/name) as z:
        print(name,'media',[(p,len(z.read(p))) for p in z.namelist() if p.startswith('ppt/media/')][:4])
        for p in ('ppt/slideMasters/slideMaster1.xml','ppt/slides/slide1.xml'):
            xml=ET.fromstring(z.read(p));bg=xml.find('p:cSld/p:bg',ns)
            print(p,'BG',ET.tostring(bg,encoding='unicode')[:650] if bg is not None else None)
        for p in z.namelist():
            if p.endswith('.rels'):
                for rel in ET.fromstring(z.read(p)):
                    if 'image' in rel.get('Type','') and (rel.get('TargetMode')=='External' or 'file' in rel.get('Target','')):print('EXT IMAGE',p,rel.attrib)
