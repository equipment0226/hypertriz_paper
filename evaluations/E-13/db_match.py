# Cross-tabulates the DOIs found in the reports (E-13) against the DOIs that the product's
# effect databases carry as source ids. Aggregates only; no database content is written out.
# usage: python -I e13_db_match.py <doi_unique.csv> <doi_occurrences.csv> <business catalog.json> <engineering effects.json> <out.json>
import csv, json, re, sys, collections
uniq_csv, occ_csv, biz, eng, out = sys.argv[1:6]
DOI = re.compile(r'10\.\d{4,9}/[^\s"<>\\]+', re.I)
def norm(d):
    d = d.strip().lower()
    return d.rstrip('.,;)')
def dois_in(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    return set(norm(m.group(0)) for m in DOI.finditer(t))
db_biz, db_eng = dois_in(biz), dois_in(eng)
db = db_biz | db_eng
rows = list(csv.DictReader(open(uniq_csv, encoding='utf-8-sig')))
occ = list(csv.DictReader(open(occ_csv, encoding='utf-8-sig')))
res = {'db_distinct_dois': {'business': len(db_biz), 'engineering': len(db_eng)}}
def strata(r):
    qs = r['questions'].split()
    s = []
    if any(q != 'Q-018' for q in qs): s.append('regular20')
    if 'Q-018' in qs: s.append('Q-018')
    return s
for name in ('regular20', 'Q-018', 'all21'):
    tab = collections.Counter()
    for r in rows:
        if name != 'all21' and name not in strata(r): continue
        tab[('in_db' if norm(r['doi']) in db else 'not_in_db', r['class'])] += 1
    res[name] = {'%s|%s' % k: v for k, v in sorted(tab.items())}
    n_in = sum(v for (a, c), v in tab.items() if a == 'in_db'); n_out = sum(v for (a, c), v in tab.items() if a == 'not_in_db')
    res[name]['_in_db_total'] = n_in; res[name]['_not_in_db_total'] = n_out
    res[name]['_share_A_in_db'] = round(tab[('in_db', 'A')] / n_in, 4) if n_in else None
    res[name]['_share_A_not_in_db'] = round(tab[('not_in_db', 'A')] / n_out, 4) if n_out else None
# by registration year among class A
yr = collections.Counter()
for r in rows:
    if r['class'] != 'A': continue
    y = r.get('registered_year', '')[:4]
    yr[('in_db' if norm(r['doi']) in db else 'not_in_db', '2025+' if y >= '2025' else 'before 2025')] += 1
res['class_A_by_year'] = {'%s|%s' % k: v for k, v in sorted(yr.items())}
print(json.dumps(res, ensure_ascii=False, indent=1))
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('occurrence columns:', list(occ[0].keys()))
