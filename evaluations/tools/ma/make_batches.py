"""Blind, self-contained judging batches: instructions, criteria and items in one text file; three rounds in different seeded orders.
usage: python -I make_batches.py <sample.jsonl> <contexts.json> <out dir>
Writes <out>/batches/round<N>/<batch id>.md, <out>/key_map.jsonl (opaque key -> item, NEVER shown to a judge), <out>/manifest.json
"""
import collections
import json
import os
import re
import shutil
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ma_common as C

sample, ctx, out = [x for x in C.read_jsonl(sys.argv[1]) if C.criteria_of(x)], json.load(open(sys.argv[2], encoding='utf-8')), sys.argv[3]
root = os.path.join(out, 'batches')
if os.path.isdir(root):
    shutil.rmtree(root)
prompt = {m: open(os.path.join(HERE, 'prompts', m + '.md'), encoding='utf-8').read().strip() for m in sorted({x['module'] for x in sample})}


def wrap(s, n=900):
    """Break long lines at a space, so that no reader cuts them off."""
    lines = []
    for line in s.split('\n'):
        while len(line) > n:
            at = line.rfind(' ', 0, n)
            at = at if at > n // 2 else n
            lines.append(line[:at])
            line = line[at:].lstrip()
        lines.append(line)
    return '\n  '.join(lines)


def show(name, v, indent=''):
    if isinstance(v, dict):
        return ['%s- %s:' % (indent, name)] + [x for k, y in v.items() for x in show(k, y, indent + '  ')]
    if isinstance(v, list):
        return ['%s- %s:%s' % (indent, name, '' if v else ' (없음)')] + ['%s  %d) %s' % (indent, i, wrap(x)) for i, x in enumerate(v, 1)]
    return ['%s- %s: %s' % (indent, name, wrap(v))]


def item_text(it, key, context):
    head = ['### %s' % key, '- context: %s' % context, '- criteria: %s' % ', '.join(C.criteria_of(it))]
    return '\n'.join(head + [x for k, v in it['payload'].items() for x in show(k, v)])


pools = collections.defaultdict(list)
for it in sample:
    # MA-06 batches hold one question, so that the solutions of a question are judged on the same scale.
    pools[(it['module'], it['type'], it['q'] if it['module'] == 'MA-06' else '')].append(it)
key_map, batches = [], []
for rnd in range(1, C.ROUNDS + 1):
    used, todo, serial = set(), [], collections.Counter()
    for (mod, type_, q), its in sorted(pools.items()):
        its = sorted(its, key=lambda x: x['id'])
        chars = sum(len(item_text(x, 'k000000', 'C1')) for x in its)
        C.rng('order', rnd, mod, type_, q).shuffle(its)
        n = max(-(-len(its) // C.MAX_BATCH), -(-chars // C.MAX_CHARS))
        todo += [(mod, type_, its[i * len(its) // n:(i + 1) * len(its) // n]) for i in range(n)]
    C.rng('batch-order', rnd).shuffle(todo)  # the running number says nothing about the question
    for mod, type_, chunk in todo:
        serial[mod] += 1
        bid = 'R%d-%s-%03d' % (rnd, mod, serial[mod])
        names = {q: 'C%d' % (i + 1) for i, q in enumerate(dict.fromkeys(x['q'] for x in chunk))}
        body = []
        for x in chunk:
            r = C.rng('key', rnd, x['id'])
            key = 'k%06x' % r.randrange(16 ** 6)
            while key in used:
                key = 'k%06x' % r.randrange(16 ** 6)
            used.add(key)
            body.append(item_text(x, key, names[x['q']]))
            key_map.append({'round': rnd, 'batch_id': bid, 'key': key, 'id': x['id'], 'module': mod})
        text = '\n\n'.join(
            [prompt[mod], '# 묶음 %s\n\nbatch_id: %s\nitem_type: %s\n항목 수: %d' % (bid, bid, type_, len(chunk)), '# 문제 원문'] +
            ['## %s\n%s' % (n, '\n'.join(x for k in ('question', 'fixed', 'changeable') for x in show(k, ctx[q][k]))) for q, n in names.items()] +
            ['# 항목', *body, '# 묶음 끝 (항목 %d개)' % len(chunk)]) + '\n'
        path = os.path.join(root, 'round%d' % rnd, bid + '.md')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        batches.append({'batch_id': bid, 'module': mod, 'item_type': type_, 'round': rnd, 'n': len(chunk), 'chars': len(text), 'sha256': C.sha(path)})
        # Nothing shown to the judge may carry an idea id, a question id or the system's decision.
        m = re.search(r'[SB]\d+(?:-IFR\d+)?-U\d+|' + '|'.join(ctx) + r'|other_version|also_covers|nearest_neighbour|random_control|same_row_control|key_pick|not_picked', text)
        if m:
            raise SystemExit('identifier visible in %s: %s' % (bid, m.group(0)))
        if max(map(len, text.split('\n'))) > 1800:
            raise SystemExit('line too long in ' + bid)
C.write_jsonl(os.path.join(out, 'key_map.jsonl'), key_map)
files = lambda d, ext: {f: C.sha(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(ext)}
count = {str(r): dict(sorted(collections.Counter(b['module'] for b in batches if b['round'] == r).items())) for r in range(1, C.ROUNDS + 1)}
C.write_json(os.path.join(out, 'manifest.json'), {
    'seed': C.SEED, 'rounds': C.ROUNDS, 'max_items': C.MAX_BATCH, 'max_item_chars': C.MAX_CHARS, 'items': len(sample), 'sample_sha256': C.sha(sys.argv[1]),
    'key_map_sha256': C.sha(os.path.join(out, 'key_map.jsonl')),
    'prompts_sha256': {m + '.md': C.sha(os.path.join(HERE, 'prompts', m + '.md')) for m in prompt}, 'scripts_sha256': {**files(HERE, '.py'), **files(HERE, '.json')},
    'batches_per_round': count, 'batches': batches})
print('items', len(sample), 'batches per round', count['1'], 'total', len(batches), 'longest', max(b['chars'] for b in batches), 'chars', sum(b['chars'] for b in batches))
