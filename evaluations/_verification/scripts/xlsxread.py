import zipfile,re
import xml.etree.ElementTree as ET
def rows(path,sheet=None):
    z=zipfile.ZipFile(path); loc=lambda e:e.tag.split('}')[1]
    ss=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')): ss.append(''.join(t.text or '' for t in si.iter() if loc(t)=='t'))
    rel={r.get('Id'):r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    wb=ET.fromstring(z.read('xl/workbook.xml')); tgt=None
    for s in wb.iter():
        if loc(s)=='sheet' and (sheet is None or s.get('name')==sheet):
            tgt=rel[[v for k,v in s.attrib.items() if k.endswith('}id')][0]]; break
    out=[]
    for r in ET.fromstring(z.read('xl/'+tgt.replace('/xl/','').lstrip('/'))).iter():
        if loc(r)!='row': continue
        d={}
        for c in r:
            if loc(c)!='c': continue
            col=re.match('[A-Z]+',c.get('r')).group(); v=None
            for x in c:
                if loc(x)=='v': v=ss[int(x.text)] if c.get('t')=='s' else x.text
                if loc(x)=='is': v=''.join(t.text or '' for t in x.iter() if loc(t)=='t')
            d[col]=v
        out.append((int(r.get('r')),d))
    return out
