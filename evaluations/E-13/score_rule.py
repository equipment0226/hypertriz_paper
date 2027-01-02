"""Step 4. Registration result and rule score for every DOI occurrence.
Usage: python -I score_rule.py <linked.json> <raw_dir> <out_json>
Text compared: the report text between the neighbouring empty slots (at most 320 characters on each side) plus the list title.
Rule R1 -> A : at least 3 and at least 60% of the registered title's content words occur in that text, and the year does not
               contradict (no year given, or one within 1 year of registration).
Rule R2 -> B : the text gives a Latin-script title of 4+ content words (in quotation marks or as list title) and under 1/3 of its content words
               occur in the registered title, and the registered first author is not named.
Everything else is 'read' and is decided by reading (decisions.tsv)."""
import sys, json, re, os, hashlib, unicodedata, collections
STOP = set('the and for with from into its their using use based study analysis effect effects new novel review via between under over are can that this than through during after before how what'.split())
def toks(s):
    s = unicodedata.normalize('NFKD', s.lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    out = []
    for w in re.findall(r'[a-z][a-z0-9]{2,}', s):
        if w in STOP: continue
        for suf in ('ies', 'es', 's'):
            if w.endswith(suf) and len(w) - len(suf) >= 4: w = w[:-len(suf)]; break
        out.append(w)
    return out
def load(raw, d): return json.load(open(os.path.join(raw, hashlib.sha256(d.encode()).hexdigest()[:16] + '.json'), encoding='utf-8'))
def meta(rec):
    h = rec['handle']['body']; rc = h.get('responseCode') if isinstance(h, dict) else None
    m = {'rc': rc, 'checked': rec['handle']['checked_at_utc'], 'source': '', 'title': '', 'first': '', 'authors': '', 'year': None, 'venue': '', 'publisher': '', 'type': ''}
    if rec['crossref']['http'] == 200:
        c = rec['crossref']['body']['message']; m['source'] = 'Crossref'
        m['title'] = re.sub(r'<[^>]+>|\s+', ' ', ' '.join((c.get('title') or []) [:1] + (c.get('subtitle') or [])[:1])).strip()
        au = c.get('author') or c.get('editor') or []
        m['first'] = (au[0].get('family') or au[0].get('name') or '') if au else ''
        m['authors'] = '; '.join((a.get('family') or a.get('name') or '') for a in au[:4])
        ys = [c[k]['date-parts'][0][0] for k in ('published-print', 'published-online', 'issued') if c.get(k) and c[k]['date-parts'][0][0]]
        m['years'] = sorted(set(ys)); m['year'] = min(ys) if ys else None
        m['venue'] = ' / '.join((c.get('container-title') or [])[:1]); m['publisher'] = c.get('publisher', ''); m['type'] = c.get('type', '')
    elif rec.get('datacite', {}).get('http') == 200:
        a = rec['datacite']['body']['data']['attributes']; m['source'] = 'DataCite'
        m['title'] = (a.get('titles') or [{}])[0].get('title', ''); cr = a.get('creators') or []
        m['first'] = (cr[0].get('familyName') or cr[0].get('name', '')) if cr else ''; m['year'] = a.get('publicationYear'); m['years'] = [m['year']]; m['publisher'] = str(a.get('publisher', ''))
    elif rc == 1: m['source'] = 'handle only'
    return m
def score(o, m):
    ctx = o['item_title'] + ' \n ' + o['left'] + ' \n ' + o['right']
    T = set(toks(m['title'])); X = set(toks(ctx)); hit = T & X
    ov = len(hit) / len(T) if T else 0
    yrs = [int(y) for y in re.findall(r'(?<!\d)((?:19|20)\d\d)(?!\d)', ctx)]
    ys = m.get('years') or []
    year = 'none' if not yrs or not ys else ('ok' if any(abs(a - b) <= 1 for a in yrs for b in ys) else 'conflict')
    surname = bool(m['first']) and len(m['first']) > 2 and re.search(r'(?<![A-Za-z])' + re.escape(m['first']) + r'(?![a-z])', ctx, re.I) is not None
    quoted = re.findall(r'["“\'‘「『\[*]([A-Za-z][^"”’」』\]*\n가-힣]{15,250})["”\'’」』\]*]', ctx)
    if re.match(r'[A-Za-z]', o['item_title']): quoted.append(o['item_title'])
    best, qt = 0, ''
    for q in quoted:
        Q = set(toks(q))
        if len(Q) >= 4:
            s = len(Q & T) / len(Q)
            if not qt or s > best: best, qt = s, q
    if len(hit) >= 3 and ov >= .6 and year != 'conflict': rule = 'A'
    elif qt and best < 1 / 3 and not surname: rule = 'B'
    else: rule = 'read'
    return {'overlap': round(ov, 2), 'hits': len(hit), 'year_check': year, 'surname': surname, 'claimed_title': qt, 'claimed_title_overlap': round(best, 2), 'rule': rule}
def main(linked, raw, out):
    L = json.load(open(linked, encoding='utf-8')); C = collections.Counter()
    for o in L:
        m = meta(load(raw, o['doi'])); o['reg'] = m; o['score'] = score(o, m) if m['rc'] == 1 else {'rule': 'unregistered'}
        C[(m['rc'], m['source'], o['score']['rule'])] += 1
    json.dump(L, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, v in C.most_common(): print(v, k)
if __name__ == '__main__': main(*sys.argv[1:4])
