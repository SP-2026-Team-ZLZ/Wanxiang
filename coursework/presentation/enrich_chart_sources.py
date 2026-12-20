"""Add source notes without rewriting chart-workbook numeric cell values."""
import io
import json
import posixpath
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
ET.register_namespace('',NS)

def xml_bytes(root):
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)


def workbook_with_source(data, source):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        parts={name:archive.read(name) for name in archive.namelist()}
    styles=ET.fromstring(parts['xl/styles.xml'])
    for font in styles.findall(f'.//{{{NS}}}fonts/{{{NS}}}font'):
        name=font.find(f'{{{NS}}}name')
        if name is None: name=ET.SubElement(font,f'{{{NS}}}name')
        name.set('val','Microsoft YaHei')
        size=font.find(f'{{{NS}}}sz')
        if size is None: size=ET.SubElement(font,f'{{{NS}}}sz')
        size.set('val','12')
        for scheme in list(font.findall(f'{{{NS}}}scheme')): font.remove(scheme)
    parts['xl/styles.xml']=xml_bytes(styles)
    sheet_name=next(n for n in parts if n.startswith('xl/worksheets/sheet') and n.endswith('.xml'))
    sheet=ET.fromstring(parts[sheet_name]); table=sheet.find(f'{{{NS}}}sheetData')
    last=max(int(r.attrib['r']) for r in table)
    for offset,value in [(2,'Source'),(3,source)]:
        rn=last+offset; row=ET.SubElement(table,f'{{{NS}}}row',{'r':str(rn)})
        cell=ET.SubElement(row,f'{{{NS}}}c',{'r':f'A{rn}','t':'inlineStr'})
        ET.SubElement(ET.SubElement(cell,f'{{{NS}}}is'),f'{{{NS}}}t').text=value
    dimension=sheet.find(f'{{{NS}}}dimension')
    if dimension is not None:
        ref=dimension.get('ref','A1:A1'); end=ref.split(':')[-1]; col=''.join(c for c in end if c.isalpha())
        dimension.set('ref',f'A1:{col}{last+3}')
    columns=sheet.find(f'{{{NS}}}cols')
    if columns is not None:
        for col in columns: col.set('width','26');col.set('customWidth','1')
    parts[sheet_name]=xml_bytes(sheet)
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as archive:
        for name,value in parts.items(): archive.writestr(name,value)
    return stream.getvalue()


pptx=Path(sys.argv[1]);sources=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
with zipfile.ZipFile(pptx) as archive: items={n:archive.read(n) for n in archive.namelist()}
for chart,source in sources.items():
    rel=posixpath.join(posixpath.dirname(chart),'_rels',posixpath.basename(chart)+'.rels')
    tree=ET.fromstring(items[rel]);targets=[r.attrib['Target'] for r in tree if r.attrib.get('Type','').endswith('/package')]
    if len(targets)!=1: raise ValueError(f'Expected one workbook for {chart}')
    target=posixpath.normpath(posixpath.join(posixpath.dirname(chart),targets[0]))
    if targets[0].startswith('/'): target=targets[0].lstrip('/')
    items[target]=workbook_with_source(items[target],source)
with zipfile.ZipFile(pptx,'w',zipfile.ZIP_DEFLATED) as archive:
    for name,value in items.items(): archive.writestr(name,value)
print('Added source notes to',len(sources),'embedded workbooks, preserving numeric values')
