"""Step 3. Tie each DOI to the sentence it was attached to.
The delivered HTML keeps the links only in a per-card reference list; in the body the inline link was removed and
leaves an empty slot such as "(, NBER 2019)" or "출처: .". The list keeps first-appearance order, so the n-th link
belongs to the n-th empty slot. `link_certainty` = exact (number of slots equals number of links), ordered (more slots than
links: repeats were de-duplicated or a false slot was found) or weak (fewer slots than links).
Usage: python -I link_context.py <occurrences_raw.json> <out_json>"""
import sys, json, re
hole = re.compile(r'\(\s*(?=[,;:)—])|\(\s+(?=\S)|(?:URL|DOI|doi|출처|https?|링크)\s*[:：]\s*(?=[),;.\n(]|$)|,\s*(?=[),;])|;\s*(?=[,;)])|(?<=\S)[^\S\n]+(?=[,.)](?:\s|$))|(?<=\S)[^\S\n]{2,}(?=\S)|\[\s*\]|""|“”|(?<=[^\s\d])\s\)')
def norm(b):
    b = re.sub(r'[⌄]', '', b)
    return '\n'.join(re.sub(r'^\s*[-*·•]?\s*', '', l).rstrip(' \t') if not re.search(r'[:：]\s*$|\(\s*$', l) else l.strip() for l in b.split('\n'))
def holes(b):
    hs = []
    for h in hole.finditer(b):
        if re.search(r'\w$', b[:h.start()]) and b[h.start():h.end() + 1] == '()' and re.search(r'[a-z_]{4,}$', b[max(0, h.start() - 30):h.start()]) and re.search(r'_\w*$|\.\w+$|isr$|init$', b[max(0, h.start() - 30):h.start()]): continue
        if hs and h.start() - hs[-1][1] <= 2: hs[-1] = (hs[-1][0], h.end()); continue
        hs.append((h.start(), h.end()))
    return hs
def main(src, out):
    occ = json.load(open(src, encoding='utf-8')); cache = {}; res = []; from collections import Counter; C = Counter()
    for i, o in enumerate(occ):
        k = (o['question'], o['catalog'])
        if k not in cache:
            b = norm(o['body']); cache[k] = (b, holes(b))
        b, hs = cache[k]
        pos = [j for j, s in enumerate(o['slots']) if not s['search']]
        r = {x: o[x] for x in ('question', 'catalog', 'slot', 'labels', 'doi', 'raw', 'note', 'form', 'item_title')}; r['id'] = i
        if o['form'] == 'DOI written in text':
            t = o['item_title']; p = t.find(o['raw'].rstrip(',')); r.update(left=t[max(0, p - 300):p], right=t[p + len(o['raw']):][:300], link_certainty='exact')
        else:
            n = pos.index(o['slot']); d = len(hs) - len(pos)
            r['link_certainty'] = 'exact' if d == 0 else 'ordered' if d > 0 else 'weak'
            if n < len(hs): h = hs[n]; lo = hs[n - 1][1] if n else 0; hi = hs[n + 1][0] if n + 1 < len(hs) else len(b); r.update(left=b[max(lo, h[0] - 320):h[0]], right=b[h[1]:min(hi, h[1] + 320)])
            else: r.update(left='', right='')
            r['slot_no'] = n; r['n_links'] = len(pos); r['n_holes'] = len(hs)
        C[r['link_certainty']] += 1; res.append(r)
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(dict(C))
if __name__ == '__main__': main(*sys.argv[1:3])
