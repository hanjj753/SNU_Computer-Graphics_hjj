from pathlib import Path
from decimal import Decimal
import zipfile,xml.etree.ElementTree as ET,json
w=Path(__file__).parent
source=w/'candidate_themed.pptx';target=w/'candidate_portable.pptx'
ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
changes=[]
with zipfile.ZipFile(source) as src,zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as dst:
    for member in src.infolist():
        data=src.read(member.filename)
        if member.filename.startswith('ppt/charts/chart') and member.filename.endswith('.xml'):
            root=ET.fromstring(data)
            for v in root.findall('.//c:numLit/c:pt/c:v',ns):
                old=v.text
                exact=Decimal(old).quantize(Decimal('.000001'))
                assert abs(Decimal(old)-exact)<Decimal('0.000000000001')
                new=format(exact,'f')
                if old!=new:
                    # Preserve the author's six-decimal input, removing only
                    # PowerPoint's binary-to-decimal serialization tail.
                    data=data.replace(('<c:v>'+old+'</c:v>').encode(),('<c:v>'+new+'</c:v>').encode())
                    changes.append((member.filename,old,new))
        dst.writestr(member,data)
print(json.dumps(changes,indent=2))
