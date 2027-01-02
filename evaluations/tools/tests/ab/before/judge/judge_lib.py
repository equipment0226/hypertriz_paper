"""Shared helpers for the judging tools. Python 3 standard library only."""
import collections
import csv
import glob
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

RUN_ORDER = ['A', 'A_r2', 'B', 'C', 'D', 'BASE']
GROUP_STAGE = '같은 해법 묶기'
EXPAND_STAGE = '문제 확장 분석'
PICK_STAGE = '연구할 해법 고르기'
PHYS_STAGE = '물리적 모순 분류'
# Order in which the server numbers raw ideas (U1, U2, ...). Found by comparing the
# numbering with the answers; build_refs.py re-checks it for every run.
TRACKS = [('표준해 발상', 'applications'), ('트리밍 발상', 'applications'), ('분리원리 발상', 'ideas'),
          ('모순행렬 발상', 'ideas'), ('진화경향 발상', 'applications'), ('알려진 해법 모으기', 'solutions')]


def read_json(path):
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)


def write_json(path, obj):
    _mkdir(path)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def read_jsonl(path):
    with open(path, encoding='utf-8-sig') as f:
        return [json.loads(x) for x in f if x.strip()]


def write_jsonl(path, rows):
    _mkdir(path)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, header=None):
    _mkdir(path)
    header = header or (list(rows[0]) if rows else [])
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, header, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def write_text(path, text):
    _mkdir(path)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def _mkdir(path):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)


def squash(s):
    """Letters and digits only, for comparing texts that differ in spacing or quoting."""
    return re.sub(r'\W|_', '', str(s or ''))


def natural(s):
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', s)]


def row_of(name):
    """S3-IFR1-PC1-SEP-TIME -> S3-IFR1 (the local-problem row)."""
    m = re.match(r'S\d+(?:-IFR\d+)?', name)
    return m.group(0) if m else name


def row_key(row):
    m = re.match(r'S(\d+)(?:-IFR(\d+))?', row)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (10 ** 6, 0)


class Run:
    """The accepted answers of one collected run."""

    def __init__(self, folder):
        self.folder = folder
        self.info = read_json(os.path.join(folder, 'run.json'))
        self.orders = read_csv(os.path.join(folder, 'orders.csv'))
        self.stage = {r['order_id']: r['stage'] for r in self.orders}
        self.answers = {}
        for p in glob.glob(os.path.join(glob.escape(folder), 'answers', '*.json')):
            oid = os.path.splitext(os.path.basename(p))[0]
            a = read_json(p)
            if isinstance(a, dict):
                self.answers[oid] = a
        self.label = self.info['condition'] + ('_r%d' % self.info['repeat'] if (self.info.get('repeat') or 1) > 1 else '')
        self.question = self.info['question']

    def of(self, stage):
        """(order id, answer) in the order the orders were issued."""
        return [(r['order_id'], self.answers[r['order_id']]) for r in self.orders
                if r['stage'] == stage and r['order_id'] in self.answers]


def raw_ideas(run):
    """[{ref, order, index, track, row, item}] numbered the way the server numbers them."""
    sep_order = {}
    for oid, a in run.of(PHYS_STAGE):
        for i, s in enumerate(a.get('selections') or []):
            if isinstance(s, dict):
                sep_order[(oid.split('~')[0], str(s.get('separation_key', '')).upper())] = i

    def key(oid):
        name = oid.split('~')[0]
        base, _, sep = name.partition('-SEP-')
        m = re.search(r'-(?:TC|PC)(\d+)$', base)
        return row_key(row_of(base)) + (int(m.group(1)) if m else 0, sep_order.get((base, sep.upper()), 99 if sep else 0), name)

    out = []
    for stage, field in TRACKS:
        for oid, a in sorted(run.of(stage), key=lambda x: key(x[0])):
            for i, item in enumerate(a.get(field) or []):
                if isinstance(item, dict):
                    out.append({'ref': 'U%d' % (len(out) + 1), 'order': oid, 'index': i, 'track': stage,
                                'row': row_of(oid.split('~')[0]), 'item': item})
    return out


def added_rows(run):
    """{scope: {'original': n, 'added': [row ids]}} from the problem-expansion answers."""
    res = {}
    for oid, a in run.of(EXPAND_STAGE):
        scope = a.get('scope_id') or oid.split('~')[0]
        r = res.setdefault(scope, {'original': 0, 'added': []})
        for n, lp in enumerate(a.get('local_problems') or []):
            if not isinstance(lp, dict):
                continue
            if str(lp.get('is_original_ifr')).lower() == 'true':
                r['original'] += 1
            else:
                m = re.search(r'IFR(\d+)$', str(lp.get('local_problem_id', '')))
                r['added'].append('%s-IFR%d' % (scope, int(m.group(1)) if m else n))
    return res


def group_entries(run):
    """Every variant of the first grouping, in order, plus ideas no group took."""
    entries, used = [], set()
    for oid, a in run.of(GROUP_STAGE):
        for gi, g in enumerate(a.get('groups') or []):
            first = len(entries)
            for vi, v in enumerate(g.get('variants') or []):
                refs = [str(x) for x in v.get('refs') or []]
                used.update(refs)
                entries.append({'id': '%s/%d/%d' % (oid, gi, vi), 'name': v.get('name', ''),
                                'intervention': g.get('intervention', ''), 'path': g.get('causal_path', ''),
                                'actor': g.get('actor', ''), 'target': g.get('target', ''), 'refs': refs, 'partial': []})
            if len(entries) > first:
                entries[first]['partial'] = [str(x) for x in g.get('partial_refs') or []]
    for e in entries:
        e['partial'] = [x for x in e['partial'] if x not in used]
        used.update(e['partial'])
    return entries, used


def first_sentence(s, limit=150):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    m = re.match(r'(.+?[.!?다])(?=\s|$)', s)
    return (m.group(1) if m else s)[:limit]


def prompt_text(name, folder=None):
    """A prompt file: in the folder given, beside the scripts, or in the repository's place."""
    here = os.path.dirname(os.path.abspath(__file__))
    for d in [folder] if folder else [here, os.path.join(here, '..', '..', 'AB', '_judging')]:
        p = os.path.join(d, name)
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                return f.read().replace('\r\n', '\n').rstrip('\n') + '\n'
    sys.exit('prompt not found: ' + name)
