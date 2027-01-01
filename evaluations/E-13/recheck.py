"""Step 6b. Second, independent requests: the registration-agency service (doi.org/doiRA), asked with the DOI exactly as printed.
All unregistered DOIs, plus ten random ones (seed 13) spread over the classes whose title is fetched again by content negotiation.
Usage: python -I recheck.py <out_dir>"""
import sys, csv, json, os, random, time, re, urllib.request, urllib.parse, urllib.error, datetime
D = sys.argv[1]; R = list(csv.DictReader(open(os.path.join(D, 'doi_unique.csv'), encoding='utf-8-sig')))
R = [r for _, r in sorted({r['doi']: r for r in reversed(R)}.items())]   # doi_unique.csv has one row per scope; each DOI is asked once
P = {}
for o in csv.DictReader(open(os.path.join(D, 'doi_occurrences.csv'), encoding='utf-8-sig')):
    i = o['printed_as'].lower().find(o['doi']); P.setdefault(o['doi'], o['printed_as'][i:i + len(o['doi'])] if i >= 0 else o['doi'])
def get(u, acc='application/json'):
    for k in range(6):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'doi-existence-check/1.0', 'Accept': acc}), timeout=40) as r: return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return e.code, ''
        except Exception: pass
        time.sleep(2 ** k)
    return 0, ''
random.seed(13); cls = {c: [r for r in R if r['class'] == c] for c in 'ABC'}
ten = random.sample(cls['A'], 3) + random.sample(cls['B'], 4) + random.sample(cls['C'], 3); res = {'all_unregistered': [], 'ten': []}
for r in ten:
    c, b = get('https://doi.org/' + urllib.parse.quote(P[r['doi']], safe='/'), 'application/vnd.citationstyles.csl+json')
    t = json.loads(b).get('title', '') if c == 200 else ''
    nt = lambda s: re.sub(r'<[^>]+>|\W+', '', s).lower()[:40]
    res['ten'].append({'doi': r['doi'], 'class': r['class'], 'http': c, 'title': t, 'agrees': (c == 404) if r['class'] == 'C' else (c == 200 and nt(t) == nt(r['registered_title']))})
for r in R:
    if r['class'] not in 'CD': continue
    c, b = get('https://doi.org/doiRA/' + urllib.parse.quote(P[r['doi']], safe='/')); j = json.loads(b) if b else [{}]
    res['all_unregistered'].append({'doi': P[r['doi']], 'http': c, 'answer': j[0].get('status') or j[0].get('RA', '')})
res['checked_at_utc'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
json.dump(res, open(os.path.join(D, 'recheck.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import collections; print('ten agree', sum(x['agrees'] for x in res['ten']), [x for x in res['ten'] if not x['agrees']]); print(collections.Counter((x['http'], x['answer']) for x in res['all_unregistered']))
