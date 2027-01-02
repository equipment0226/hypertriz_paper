"""Step 1. Extract every DOI and external URL from the stored reports and idea sheets.
Usage: python -I extract_dois.py <repo_dir> <out_dir>
Writes occurrences_raw.json (DOIs with their text context) and urls.json (non-DOI URLs, never fetched)."""
import sys, os, re, json, html, zipfile, urllib.parse
from html.parser import HTMLParser

DOI = re.compile(r'(?<![0-9A-Za-z.])10\.\d{4,9}/[^\s"<>\'|\\]+')
VOID = {'br','hr','img','input','meta','link','source','wbr','col','area','base','embed','track'}
BLOCK = {'div','p','li','dd','dt','dl','ul','ol','section','details','summary','article','h1','h2','h3','h4','h5','h6','tr','table'}

def clean(s, from_url):
    """Return (doi, note). Cut glued Korean text, unbalanced brackets, publisher path suffixes, trailing punctuation."""
    note = []
    d = s
    m = re.search(r'[^\x21-\x7e]', d)
    if m: d = d[:m.start()]; note.append('glued non-ASCII text removed')
    if from_url:
        d2 = re.split(r'[?#]', d)[0]
        d2 = re.sub(r'(/(full|abstract|pdf|epdf|meta|summary|html)|\.(short|full|abstract))/?$', '', d2)
        d2 = re.sub(r'\.pdf$', '', d2)
        if d2 != d: note.append('URL suffix removed'); d = d2
    depth = 0
    for i, c in enumerate(d):
        if c in '([': depth += 1
        elif c in ')]':
            depth -= 1
            if depth < 0: d = d[:i]; note.append('unbalanced bracket and tail removed'); break
    e = d.rstrip('.,;:*/')
    if e != d: note.append('trailing punctuation removed')
    return e.lower(), '; '.join(note)

class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.stack = []; s.cats = []; s.skip = 0; s.scope = ''; s.order = 0
        s.root = {'tag': 'root', 'cls': '', 'txt': [], 'cat': False}; s.stack.append(s.root)
        s.li = None; s.links = []; s.text_all = []
    def add(s, t):
        for n in s.stack: n['txt'].append(t)
    def incat(s): return any(n['cat'] for n in s.stack)
    def handle_starttag(s, tag, a):
        a = dict(a); c = a.get('class') or ''
        if tag in ('script', 'style'): s.skip += 1; return
        if tag == 'a' and (a.get('href') or '').startswith('http'):
            L = {'href': a['href'], 'incat': s.incat(), 'li': s.li, 'aria': a.get('aria-label', '')}
            s.links.append(L)
            if s.li is not None: s.li['links'].append(L)
        if tag in VOID:
            if tag == 'br' and not s.incat(): s.add('\n')
            return
        n = {'tag': tag, 'cls': c, 'txt': [], 'cat': 'hx-reference-catalog' in c}
        if n['cat']:
            par = s.stack[-1]
            s.cur = {'items': [], 'labels': s.labels()}
            s.cats.append((s.cur, par))
        if tag == 'li' and s.incat():
            s.li = {'title': '', 'links': []}; s.cur['items'].append(s.li)
        if tag in BLOCK and not s.incat(): s.add('\n')
        s.stack.append(n)
    def handle_endtag(s, tag):
        if tag in ('script', 'style'): s.skip = max(0, s.skip - 1); return
        for i in range(len(s.stack) - 1, 0, -1):
            if s.stack[i]['tag'] == tag:
                for n in s.stack[i:]:
                    if n['tag'] == 'li': s.li = None if s.li is not None and s.incat() else s.li
                del s.stack[i:]
                break
        if tag in BLOCK and not s.incat(): s.add('\n')
    def handle_data(s, d):
        if s.skip: return
        if s.incat():
            if s.li is not None and 'hx-reference-title' in s.stack[-1]['cls']: s.li['title'] += d
            return
        s.add(d); s.text_all.append(d)
    def labels(s):
        t = ''.join(s.root['txt'])[-400000:]
        out = []
        for p in (r'PROBLEM\s*\d+[^\n]{0,80}', r'SCOPE\s*\d+[^\n]{0,60}', r'(?:PARENT IDEA|CHILD IDEA\s*\d+|Parent idea details)[^\n]*\n*[^\n]*'):
            m = re.findall(p, t)
            out.append(re.sub(r'\s+', ' ', m[-1]).strip() if m else '')
        return out

def main(repo, out):
    occ, urls, sheets = [], [], {}
    for q in sorted(d for d in os.listdir(repo) if re.match(r'^Q-\d{3}$', d)):
        p = P(); p.feed(open(os.path.join(repo, q, q + '_totalreport.html'), encoding='utf-8', errors='replace').read())
        if DOI.search(''.join(p.text_all)): print('DOI in body text', q, DOI.findall(''.join(p.text_all)))
        for ci, (cat, par) in enumerate(p.cats):
            body = ''.join(par['txt'])
            body = re.sub(r'\n\s*\n+', '\n', body)
            slots = []
            for it in cat['items']:
                for L in it['links']:
                    u = urllib.parse.unquote(L['href'])
                    search = 'scholar.google' in u
                    m = None if search else DOI.search(u)
                    slots.append({'url': u, 'title': it['title'].strip(), 'search': search})
                    if m:
                        d, note = clean(m.group(0), True)
                        occ.append({'question': q, 'catalog': ci, 'slot': len(slots) - 1, 'labels': cat['labels'], 'doi': d, 'raw': m.group(0), 'note': note,
                                    'form': 'doi.org link' if 'doi.org/' in u else 'publisher link', 'url': u, 'item_title': '' if it['title'].strip() == 'Source link' else it['title'].strip(), 'body': body})
                    elif not search:
                        urls.append({'question': q, 'catalog': ci, 'url': u})
                    full = it['title'] + '\n' + (u if search else '')
                    seen = set()
                    for m in DOI.finditer(re.sub(r'^.*?q=', '', u) if search else it['title']):
                        d, note = clean(m.group(0), False)
                        if d in seen: continue
                        seen.add(d)
                        occ.append({'question': q, 'catalog': ci, 'slot': len(slots) - 1, 'labels': cat['labels'], 'doi': d, 'raw': m.group(0), 'note': note,
                                    'form': 'DOI written in text', 'url': '', 'item_title': (re.sub(r'^.*?q=', '', u) if search else it['title'])[:3000], 'body': body})
            for o in occ:
                if o['question'] == q and o['catalog'] == ci: o['slots'] = slots
        n_ext = [L for L in p.links if not L['incat']]
        for L in n_ext: urls.append({'question': q, 'catalog': -1, 'url': L['href']})
        z = zipfile.ZipFile(os.path.join(repo, q, q + '_ideas.xlsx'))
        x = ' '.join(z.read(n).decode('utf-8', 'replace') for n in z.namelist() if n.startswith('xl/worksheets/') or n == 'xl/sharedStrings.xml')
        x = html.unescape(re.sub(r'<[^>]+>', ' ', x))
        sheets[q] = {'dois': len(DOI.findall(x)), 'urls': len(re.findall(r'https?://', x))}
    json.dump(occ, open(os.path.join(out, 'occurrences_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump({'urls': urls, 'idea_sheets': sheets}, open(os.path.join(out, 'urls.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('occurrences', len(occ), 'unique', len({o['doi'] for o in occ}), 'other urls', len(urls), 'sheets', {k: v for k, v in sheets.items() if v['dois'] or v['urls']})

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1], sys.argv[2])
