"""Shared helpers for the module-accuracy audit (MA-01 ... MA-06). Python 3 standard library only."""
import csv
import hashlib
import html
import json
import math
import os
import random
import re
import zipfile
import xml.etree.ElementTree as ET

SEED = 20270101
ROUNDS = 3
MAX_BATCH = 25
MAX_CHARS = 40000  # items of one batch, so that a judge can read the file in two pages
EXCEPTION = 'Q-018'

# Criteria the judge answers, per item type. Values listed are the only valid ones.
B = (0, 1)
T = (0, 1, 2)
LEVELS = ('SUPER', 'TARGET', 'SUB', 'unclear')
KAPPA_FLOOR = .6   # below this a criterion is flagged as low agreement
TYPES = {
    'problem':       ('MA-01', {'faithful': B, 'lane': ('eng', 'biz', 'both')}),
    'problem_pair':  ('MA-01', {'distinct': B}),
    'frame':         ('MA-01', {'goal_kept': B, 'fixed_kept': B, 'no_added': B, 'coverage': T}),
    'scope':         ('MA-02', {'region': B, 'relevant': B, 'level': LEVELS}),
    'resource':      ('MA-02', {'exists': T, 'parent_ok': B, 'relevant': B}),
    'scope_record':  ('MA-02', {'region': B, 'relevant': B, 'level': LEVELS}),
    'scope_link':    ('MA-02', {'belongs': B}),
    'local_trace':   ('MA-03', {'grounded': B, 'ideal_ok': B}),
    'trace_pair':    ('MA-03', {'distinct': B}),
    'local_record':  ('MA-03', {'grounded': B, 'not_paraphrase': B, 'ideal_ok': B}),
    'solution_pair': ('MA-04', {'same': T}),
    'case':          ('MA-05', {'relevant': B, 'transfer_ok': B, 'cross_field': B}),
    'effect':        ('MA-05', {'is_effect': B, 'relevant': B, 'consistent': B, 'principle_ok': B}),
    'solution':      ('MA-06', {'G': B, 'C': B, 'M': T}),
}


def criteria_of(item):
    """Criteria that apply to this item (some do not apply to roots or to original pairs)."""
    c = dict(TYPES[item['type']][1])
    for name in item.get('not_applicable', []):
        c.pop(name)
    return c


# ---------- files ----------
def read_jsonl(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def write_csv(path, rows, cols=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cols = cols or (list(rows[0]) if rows else [])
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def sha(path):
    """Hash with line endings normalised, so a git checkout on another system gives the same value."""
    return hashlib.sha256(open(path, 'rb').read().replace(b'\r\n', b'\n')).hexdigest()


def rng(*parts):
    """A generator that depends only on the seed and a label, not on the order of calls."""
    return random.Random(int(hashlib.sha256('|'.join(map(str, (SEED,) + parts)).encode()).hexdigest()[:16], 16))


def load_items(folder):
    out = []
    for name in sorted(os.listdir(folder)):
        if re.fullmatch(r'MA-0\d.*\.jsonl', name):
            out += read_jsonl(os.path.join(folder, name))
    return out


# ---------- xlsx ----------
_M = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
_R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def read_xlsx(path):
    """{sheet name: [{column letter: text}]}"""
    z = zipfile.ZipFile(path)
    text = lambda node: ''.join(t.text or '' for t in node.iter(_M + 't'))
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        shared = [text(si) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(_M + 'si')]
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    out = {}
    for s in ET.fromstring(z.read('xl/workbook.xml')).iter(_M + 'sheet'):
        target = rels[s.get(_R + 'id')]
        target = target.lstrip('/') if target.startswith('/') else 'xl/' + target
        rows = []
        for row in ET.fromstring(z.read(target)).iter(_M + 'row'):
            cells = {}
            for c in row.iter(_M + 'c'):
                v = c.find(_M + 'v')
                if c.get('t') == 's' and v is not None:
                    val = shared[int(v.text)]
                elif c.get('t') == 'inlineStr':
                    val = text(c)
                else:
                    val = v.text if v is not None else None
                if val is not None and val.strip():
                    cells[re.match(r'[A-Z]+', c.get('r')).group(0)] = val
            if cells:
                rows.append(cells)
        out[s.get('name')] = rows
    return out


def strip_tags(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()


# ---------- statistics ----------
def wilson(k, n, z=1.959963984540054):
    if not n:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def percentile(sorted_values, q):
    if not sorted_values:
        return None
    pos = q * (len(sorted_values) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def bootstrap(groups, stat, label, n=10000):
    """95% percentile interval; whole groups (questions) are drawn with replacement.
    stat(list of group values) returns a number or None."""
    groups = list(groups)
    if len(groups) < 2:
        return None, None
    r = rng('bootstrap', label)
    vals = []
    for _ in range(n):
        v = stat([groups[r.randrange(len(groups))] for _ in groups])
        if v is not None:
            vals.append(v)
    vals.sort()
    return percentile(vals, .025), percentile(vals, .975)


def fleiss(rows):
    """rows: list of rating lists, all of the same length. Returns (kappa, mean pairwise agreement)."""
    if not rows:
        return None, None
    m = len(rows[0])
    cats = sorted({str(x) for r in rows for x in r})
    share = {c: 0 for c in cats}
    agree = 0
    for r in rows:
        counts = {c: sum(str(x) == c for x in r) for c in cats}
        for c in cats:
            share[c] += counts[c]
        agree += (sum(v * v for v in counts.values()) - m) / (m * (m - 1))
    po = agree / len(rows)
    pe = sum((v / (m * len(rows))) ** 2 for v in share.values())
    return (None if abs(1 - pe) < 1e-12 else (po - pe) / (1 - pe)), po


# ---------- text similarity ----------
def tfidf_vectors(texts):
    """Character-bigram TF-IDF, length-normalised. Lower-cased, white space removed."""
    docs = []
    for t in texts:
        s = re.sub(r'\s+', '', t.lower())
        tf = {}
        for i in range(len(s) - 1):
            tf[s[i:i + 2]] = tf.get(s[i:i + 2], 0) + 1
        docs.append(tf)
    df = {}
    for d in docs:
        for g in d:
            df[g] = df.get(g, 0) + 1
    out = []
    for d in docs:
        v = {g: (1 + math.log(c)) * (math.log((1 + len(docs)) / (1 + df[g])) + 1) for g, c in d.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        out.append({g: x / norm for g, x in v.items()})
    return out


def cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b[g] for g, x in a.items() if g in b)
