"""Shared helpers for the judging tools. Python 3 standard library only."""
import collections
import csv
import glob
import hashlib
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
    """[{ref, order, index, track, row, item}] numbered the way the server numbers them.

    An element without a text gets no number: the server leaves it out (see blank_ideas)."""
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
                if isinstance(item, dict) and str(item.get('idea') or '').strip():
                    out.append({'ref': 'U%d' % (len(out) + 1), 'order': oid, 'index': i, 'track': stage,
                                'row': row_of(oid.split('~')[0]), 'item': item})
    return out


def blank_ideas(run):
    return [{'order': oid, 'index': i, 'track': stage} for stage, field in TRACKS for oid, a in run.of(stage)
            for i, x in enumerate(a.get(field) or []) if isinstance(x, dict) and not str(x.get('idea') or '').strip()]


def set_aside(run):
    """{ref: 'excluded: <kind>' | 'unassigned'}: ideas the grouping answers put in no group."""
    res = {}
    for _, a in run.of(GROUP_STAGE):
        for k in ('unassigned', 'excluded'):
            for e in a.get(k) or []:
                ref = str(e.get('ref') if isinstance(e, dict) else e)
                res[ref] = 'excluded: %s' % e.get('kind') if k == 'excluded' and isinstance(e, dict) else k
    return res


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


IDEA_REF = re.compile(r'U\d+$')  # anything else in a list of refs names no idea; the server passes over it


def not_refs(run):
    return sorted({str(x) for _, a in run.of(GROUP_STAGE) for g in a.get('groups') or []
                   for v in [{'refs': g.get('partial_refs')}] + list(g.get('variants') or []) for x in v.get('refs') or [] if not IDEA_REF.match(str(x))})


def group_entries(run):
    """Every variant of the first grouping, in order, and the ideas a group took.

    First come, first served, as the server does it: groups are read in order, the variants of a
    group before its partial_refs, which go to the group's first variant. An idea stays where it is
    named first; a variant left with no idea is dropped. When no variant of a group is left but some of
    its partial_refs are, they make one entry under the name of the group. Checked against the idea counts the server
    lists for the choice of solutions (see unique_ids in the output of build_refs.py)."""
    entries, used = [], set()

    def take(refs):
        new = [x for x in dict.fromkeys(str(x) for x in refs or []) if x not in used and IDEA_REF.match(x)]
        used.update(new)
        return new

    for oid, a in run.of(GROUP_STAGE):
        for gi, g in enumerate(a.get('groups') or []):
            vs = [(vi, v, take(v.get('refs'))) for vi, v in enumerate(g.get('variants') or [])]
            vs = [x for x in vs if x[2]]
            extra = take(g.get('partial_refs'))
            if extra and not vs:
                entries.append({'id': '%s/%d/partial' % (oid, gi), 'name': g.get('intervention', ''), 'intervention': g.get('intervention', ''), 'path': g.get('causal_path', ''),
                                'actor': g.get('actor', ''), 'target': g.get('target', ''), 'refs': extra, 'partial': []})
            for n, (vi, v, refs) in enumerate(vs):
                entries.append({'id': '%s/%d/%d' % (oid, gi, vi), 'name': v.get('name', ''),
                                'intervention': g.get('intervention', ''), 'path': g.get('causal_path', ''),
                                'actor': g.get('actor', ''), 'target': g.get('target', ''), 'refs': refs, 'partial': extra if not n else []})
    return entries, used


# ------------------------------------------------------------------ eligibility of a run
RUN_CHECKS = ('completion', 'input', 'settings', 'models', 'helper_tools', 'replay', 'depth_2_off', 'one_local_problem_per_scope')


def read_exceptions(path):
    return read_json(path) if path else {'entries': []}


def scope_of(text):
    m = re.match(r'S\d+', str(text))
    return m.group(0) if m else ''


def run_state(info, comp, exceptions):
    """{check: (state, [details])} with state pass | not applicable | excepted | fail.

    An exception holds for one run id and names the single replay entries and scopes it explains.
    Anything beyond them is a failure of its own."""
    allow = [e for e in exceptions.get('entries') or [] if e.get('run_id') and e['run_id'] == info.get('run_id')]
    ok_replay = {(x['stage'], x['label']) for e in allow for x in (e.get('allowed') or {}).get('replay') or []}
    ok_scope = {x for e in allow for x in (e.get('allowed') or {}).get('one_local_problem_per_scope') or []}
    res = {}
    for c in RUN_CHECKS:
        x = comp.get(c) or {}
        v = x.get('verdict')
        if c == 'replay' and not x:
            base = info.get('condition') == 'A' and (info.get('repeat') or 1) == 1
            res[c] = ('not applicable', []) if base else ('fail', ['no replay check'])
        elif v in ('pass', 'not applicable'):
            res[c] = (v, [])
        elif c == 'replay':
            diff = [(e.get('stage'), e.get('label'), e.get('reason') or '') for e in x.get('entries') or [] if not e.get('identical')]
            rest = ['%s %s: %s' % d for d in diff if d[:2] not in ok_replay or d[2] != 'content differs']
            rest += ['%s: outside the list' % o for o in x.get('orders_of_replayed_stages_outside_list') or []]
            if x.get('question_differs') or not x.get('entries') or (not diff and not rest):
                rest.append('the replay list does not fit the run')
            res[c] = ('fail', rest) if rest else ('excepted', ['%s %s: %s' % d for d in diff])
        elif c == 'one_local_problem_per_scope' and v == 'violation':
            own = [p for p in x.get('problems') or [] if scope_of(p)]
            rest = [p for p in own if scope_of(p) not in ok_scope]
            orders = x.get('orders_on_added_pairs') or []
            rest += ['%s rests on an added pair' % o for o in orders if scope_of(o) not in ok_scope]
            rest += [p for p in x.get('problems') or [] if not scope_of(p) and not re.match(r'\d+ orders rest on added pairs$', p)]
            if not own and not orders:
                rest.append('violation without a named scope')
            res[c] = ('fail', rest) if rest else ('excepted', own + ['%d orders on them' % len(orders)])
        else:
            res[c] = ('fail', [str(p) for p in x.get('problems') or x.get('why_not') or []] or [str(v or 'not checked')])
            if c == 'helper_tools':
                res[c] = ('fail', sorted(x.get('outside_allowed') or {}) or [str(v)])
    return res


def sha_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for part in iter(lambda: f.read(1 << 20), b''):
            h.update(part)
    return h.hexdigest()


def base_state(rows, q, solutions):
    """'' when the single-call answer may be used, else why not: one row of the verification table,
    passed, whose hash is that of the solution file."""
    mine = [r for r in rows or [] if r['question'] == q]
    if rows is None:
        return 'no verification table'
    if len(mine) != 1:
        return 'no verification row' if not mine else 'verified %d times' % len(mine)
    r = mine[0]
    if r.get('pass') != '1':
        bad = [k for k, v in r.items() if v == '0' and k not in ('pass', 'solutions', 'output_tokens', 'answer_chars')]
        return 'verification failed: ' + ', '.join(bad)
    if not solutions or not os.path.exists(solutions):
        return 'no solution file'
    if not r.get('solutions_sha256'):
        return 'the verification row has no file hash'
    return '' if r['solutions_sha256'] == sha_file(solutions) else 'solution file differs from the verified one'


def verification(folder):
    p = os.path.join(folder, 'verification.csv') if folder else ''
    return read_csv(p) if p and os.path.exists(p) else None


def baseline_ok(folder, questions):
    rows = verification(folder)
    return {q: base_state(rows, q, os.path.join(folder, 'solutions', q + '_BASE.jsonl')) for q in questions}


# ------------------------------------------------------------------ the lock of one set of batches
def write_lock(work, files):
    """private/lock.json: the hash of every file a set of batches rests on, by path relative to work."""
    rel = {os.path.relpath(p, work).replace('\\', '/'): sha_file(p) for p in files}
    write_json(os.path.join(work, 'private', 'lock.json'), {'files': dict(sorted(rel.items()))})


def check_lock(work):
    """Differences between the lock and the files now on disk; empty when nothing changed."""
    p = os.path.join(work, 'private', 'lock.json')
    if not os.path.exists(p):
        return ['no lock file']
    bad = []
    for rel, want in read_json(p)['files'].items():
        f = os.path.join(work, rel)
        if not os.path.exists(f):
            bad.append('%s: missing' % os.path.basename(rel))
        elif sha_file(f) != want:
            bad.append('%s: changed' % os.path.basename(rel))
    return bad


def first_sentence(s, limit=150):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    m = re.match(r'(.+?[.!?])(?=\s|$)', s)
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
