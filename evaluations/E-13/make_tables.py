"""Step 5. Final class per unique DOI, the two CSV tables and summary.json.
Usage: python -I make_tables.py <scored.json> <urls.json> <decisions.tsv> <raw_dir> <out_dir>
Class: A registered, same work; B registered, different work; C not registered; D not registered and the string itself is truncated.
Where the rule decides (R1 or R2) the rule stands; decisions.tsv (read by a reader, one line of reason) is used only for the rest."""
import sys, json, re, csv, os, hashlib, collections, math, urllib.parse
def wilson(k, n, z=1.959963984540054):
    if not n: return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]
def runs(d):
    """Placeholder-like number: the last number ends in 4+ consecutive digits going up or down (not applied to IEEE serial numbers)."""
    t = re.findall(r'\d+', d); t = t[-1] if t else ''
    return not d.startswith('10.1109/') and len(t) >= 5 and (t[-4:] in '0123456789' or t[-4:] in '9876543210')
PUB = 'sciencedirect springer wiley tandfonline nature.com mdpi ieeexplore ncbi.nlm.nih.gov pubmed arxiv researchgate semanticscholar sagepub journals. jstor acm.org acs.org asmedigitalcollection ascelibrary frontiersin plos bmj.com cell.com oup.com academic.oup cambridge.org science.org sciencemag elsevier openalex ahajournals aip.org iop.org rsc.org emerald hindawi biomedcentral scholar.google hbr.org sloanreview thelancet nejm jamanetwork karger scielo dbpia kci.go riss.kr cnki onlinelibrary spiedigitallibrary lww.com royalsocietypublishing psycnet degruyter intechopen ssrn nber.org'.split()
PAT = 'patents.google uspto.gov epo.org kipris wipo.int patentimages freepatentsonline patents.justia'.split()
STD = ['iso.org', 'iec.ch', 'astm.org', 'sae.org', 'ashrae.org', 'asme.org', 'ieee.org', 'ansi.org', 'bsigroup', 'din.de', 'jedec.org', 'ipc.org', 'semi.org', 'nfpa.org', 'itu.int', 'etsi.org', '3gpp.org', 'ietf.org', 'rfc-editor', 'w3.org', 'bluetooth.com', 'usb.org', 'ecss.nl', 'quicksearch.dla.mil', 'standards.nasa.gov', 'concrete.org', 'aws.org', 'api.org', 'ul.com', 'aiag.org', 'iatf', 'autosar.org', 'can-cia.org', 'ich.org', 'usp.org', 'cen.eu', 'ksa.or.kr', 'kats.go.kr', 'standard.go.kr', 'isa.org', 'pcisig.com', 'lora-alliance.org', 'csa-iot.org', 'zigbeealliance.org', 'opcfoundation.org', 'everyspec.com', 'nema.org', 'iata.org', 'icao.int', 'aami.org', 'aatcc.org', 'awwa.org', 'omg.org']
def host_type(u):
    h = re.sub(r'^www\.', '', urllib.parse.urlparse(u).netloc.lower())
    def has(l): return any(x in h for x in l)
    def suf(l): return any(h == x or h.endswith('.' + x) for x in l)
    if has(PAT): return 'patent office or patent database'
    if 'wikipedia.org' in h or 'britannica.com' in h or 'wikimedia' in h: return 'encyclopedia'
    if has(PUB) or has(['mdpi']): return 'publisher, preprint or literature database'
    if any(h == x or h.endswith('.' + x) or (('.' not in x) and x in h) for x in STD): return 'standards body'
    if re.search(r'\.(gov|mil|edu)(\.|$)|\.go\.|\.gov|\.ac\.|\.edu|europa\.eu|\.int$|un\.org|unesco|oecd|worldbank|fao\.org|\.gob\.|gouv|\.lg\.jp', h): return 'other: government, university or intergovernmental'
    if re.search(r'\.org(\.|$)|\.or\.', h): return 'other: association or non-profit (.org)'
    if re.search(r'\.(com|co|io|net|ai|de|jp|kr|us|eu|fr|ch|it|nl|cn|be|se|dk|at|es|uk|ie|fi|no|in|au|ca)(\.|$)', h): return 'company (commercial or country domain, by exclusion)'
    return 'other: unclassified'
def main(scored, urlsf, decf, raw, out):
    L = json.load(open(scored, encoding='utf-8')); U = json.load(open(urlsf, encoding='utf-8'))
    byid = {o['id']: o for o in L}; dec = {}; notes = {}
    for l in open(decf, encoding='utf-8'):
        c, i, r = l.rstrip('\n').split('|'); d = byid[int(i)]['doi']
        if c == 'N': notes[d] = r; continue
        if d in dec: sys.exit('decided twice ' + d)
        dec[d] = (c, int(i), r)
    G = collections.defaultdict(list)
    for o in L: G[o['doi']].append(o)
    cls, rows, miss = {}, [], []
    for d, os_ in sorted(G.items()):
        m = os_[0]['reg']; rules = [o['score']['rule'] for o in os_]
        rep = max(os_, key=lambda o: (o['score'].get('overlap', 0), o['score'].get('claimed_title_overlap', 0), len(o['left'])))
        if m['rc'] != 1:
            trunc = re.fullmatch(r'10\.1016/j\.[a-z]+\.\d{4}\.\d{3}', d) and not re.search(r'\.\d{4}\.\d{2}\.\d{3}$', d) or len(d.split('/', 1)[1]) < 4
            c = 'D' if trunc else 'C'; by = 'registry'
            reason = '미등록이고 문자열이 잘림(권호식 학술지 일련번호가 세 자리에서 끝남)' if trunc else 'doi.org 핸들 조회 결과 미등록(responseCode 100), Crossref와 DataCite에도 없음'
        elif 'A' in rules: c, by, reason = 'A', 'rule R1', '규칙 R1: 등록 제목의 핵심어가 60% 이상 리포트에 있고 연도가 어긋나지 않음'
        elif all(r == 'B' for r in rules): c, by, reason = 'B', 'rule R2', '규칙 R2: 리포트가 적은 제목의 핵심어가 등록 제목과 3분의 1 미만으로 겹침'
        elif d in dec:
            c, i, r = dec[d]; by = 'read'; rep = byid[i]
            reason = r if c == 'A' else '리포트의 설명은 "%s"이고 등록 논문은 다른 주제임' % r
        else: miss.append((d, [o['id'] for o in os_])); continue
        if d in dec and by != 'read': print('decision not used (rule decides)', d, dec[d])
        if d in notes: reason += ' / 참고: ' + notes[d]
        cls[d] = c; s = rep['score']
        claimed = re.sub(r'\s+', ' ', (('[' + rep['item_title'][:200] + '] ') if rep['item_title'] else '') + rep['left'][-220:] + ' [DOI] ' + rep['right'][:120]).strip()
        rows.append({'doi': d, 'class': c, 'decided_by': by, 'registered_title': m['title'], 'registered_first_author': m['first'], 'registered_year': m['year'] or '', 'registered_venue': m['venue'], 'claimed_text': claimed,
                     'rule_score_title_overlap': s.get('overlap', ''), 'rule_claimed_title_overlap': s.get('claimed_title_overlap', '') if s.get('claimed_title') else '', 'year_check': s.get('year_check', ''), 'first_author_named': s.get('surname', ''),
                     'reason': reason, 'registrant': m['publisher'], 'metadata_source': m['source'] or 'none', 'link_certainty': rep['link_certainty'], 'digit_run_suffix': runs(d),
                     'occurrences': len(os_), 'questions': ' '.join(sorted({o['question'] for o in os_})), 'checked_at_utc': m['checked']})
    if miss: print('UNDECIDED', len(miss), miss); sys.exit(1)
    def dump(name, rs):
        with open(os.path.join(out, name), 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rs[0])); w.writeheader(); w.writerows(rs)
    dump('doi_unique.csv', rows)
    def loc(o):
        a, b = o['labels'][1], o['labels'][2]
        return (re.sub(r'(Additional|Ideas|\d+ parent ideas|\u2304).*$', '', a.replace('Analysis boundary', '')).strip() + ' / ' + re.sub(r'\s*(Advanced Research.*|\u2304.*)$', '', b)).strip()
    dump('doi_occurrences.csv', [{'occurrence_id': o['id'], 'question': o['question'], 'location': loc(o), 'doi': o['doi'], 'class': cls[o['doi']], 'printed_as': o['raw'], 'form': o['form'], 'cleaning': o['note'], 'list_title': o['item_title'][:400],
          'text_before': re.sub(r'\s+', ' ', o['left'])[-320:], 'text_after': re.sub(r'\s+', ' ', o['right'])[:320], 'link_certainty': o['link_certainty']} for o in L])
    def block(sel):
        o_ = [o for o in L if sel(o['question'])]; u = {o['doi'] for o in o_}; r = {'occurrences': len(o_), 'unique': len(u), 'classes_unique': {}, 'classes_occurrences': {}}
        for c in 'ABCD':
            k = sum(cls[d] == c for d in u); r['classes_unique'][c] = {'n': k, 'share': round(k / len(u), 4) if u else None, 'wilson95': wilson(k, len(u))}
            k = sum(cls[o['doi']] == c for o in o_); r['classes_occurrences'][c] = {'n': k, 'share': round(k / len(o_), 4) if o_ else None}
        k = sum(cls[d] in 'AB' for d in u); r['registered_unique'] = {'n': k, 'share': round(k / len(u), 4) if u else None, 'wilson95': wilson(k, len(u))}
        h = collections.Counter(host_type(x['url']) for x in U['urls'] if sel(x['question'])); r['non_doi_urls'] = {'occurrences': sum(h.values()), 'unique': len({x['url'] for x in U['urls'] if sel(x['question'])}), 'by_host_type': dict(h.most_common())}
        return r
    qs = sorted({x for x in U['idea_sheets']})
    byc = collections.Counter(r['decided_by'] + ' ' + r['class'] for r in rows)
    yr = collections.Counter()
    for r in rows:
        if r['class'] in 'AB':
            j = json.load(open(os.path.join(raw, hashlib.sha256(r['doi'].encode()).hexdigest()[:16] + '.json'), encoding='utf-8')); c = j['crossref']['body']['message']['created']['date-parts'][0]
            yr[(r['class'], '2026 or later' if c[0] >= 2026 else '2025' if c[0] == 2025 else '2022-2024' if c[0] >= 2022 else '2021 or earlier')] += 1
    S = {'evaluation': 'E-13', 'classes': {'A': 'registered, same work as described', 'B': 'registered, different work', 'C': 'not registered', 'D': 'not registered, string truncated'},
         'pooled_20_regular_runs': block(lambda q: q != 'Q-018'), 'Q-018_exception_run': block(lambda q: q == 'Q-018'), 'all_21_runs': block(lambda q: True), 'per_question': {q: block(lambda x, q=q: x == q) for q in qs},
         'decided_by_all_21': dict(byc), 'registration_year_of_registered_dois': {k[0] + ' ' + k[1]: v for k, v in sorted(yr.items())},
         'placeholder_like_numbers': {r['doi']: r['class'] for r in rows if r['digit_run_suffix']}, 'rule_kept_but_read_as_close': sorted(notes), 'idea_sheets': {'dois': sum(v['dois'] for v in U['idea_sheets'].values()), 'urls': sum(v['urls'] for v in U['idea_sheets'].values())},
         'checked_at_utc': [min(r['checked_at_utc'] for r in rows), max(r['checked_at_utc'] for r in rows)]}
    json.dump(S, open(os.path.join(out, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k in ('pooled_20_regular_runs', 'Q-018_exception_run', 'all_21_runs'): print(k, json.dumps(S[k], ensure_ascii=False))
    for q in qs: b = S['per_question'][q]; print(q, b['occurrences'], b['unique'], {c: b['classes_unique'][c]['n'] for c in 'ABCD'}, b['non_doi_urls']['occurrences'])
    print(S['decided_by_all_21'], S['registration_year_of_registered_dois'], S['placeholder_like_numbers'], S['checked_at_utc'])
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); main(*sys.argv[1:6])
