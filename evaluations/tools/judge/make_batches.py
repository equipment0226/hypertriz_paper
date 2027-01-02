"""Pool the solutions of one question, hide where they came from, write judging batches.

usage: python -I make_batches.py <manifest.json> <question> <work dir> [--seed 20270101]
           [--rounds 3] [--size 25] [--unit solution|version] [--prompts dir]

<work dir>/judge/<batch id>.md   what the judge reads: JUDGE_PROMPT.md, then the items
private/key_map.csv in <work dir>  key -> run, solution id, text lengths (the judge never sees this)
private/batches.json in <work dir> batch id -> round, keys in order, seeds, settings
private/lock.json in <work dir>    hash of every file the batches rest on: input with constraints, raw
                                   ideas, solutions, run files, displayed text, key map, prompts, batches

Batches are never replaced: changed inputs need a new work dir (build_all.py makes the next version).
"""
import argparse
import hashlib
import os
import random
import re
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa

LIMIT = {'name': 90, 'mechanism': 450, 'implementation': 450}
REF = r'(?:ENV-)?S\d+(?:-(?:S\d+|TARGET|SUPER|SUB|IFR\d*|TC\d+|PC\d+|SEP-\w+|TR\d+|ENV|[RFMUC]\d+))+(?:\s*[/,~·]\s*(?:ENV-)?(?:S\d+-)?[RFM]\d+)*'
SCRUB = [  # marks that only the workflow writes
    (r'\(\s*주문\s*%s[^()]*\)' % REF, ''), (r'\[\s*%s\s*\]' % REF, ''), (r'\(\s*%s\s*\)' % REF, ''),
    (r'(?<=\()\s*%s\s*[,:]?\s*' % REF, ''), (REF, '해당 요소'),
    (r'신규\s*자원(?:\s*제안)?\s*[:：]\s*', ''), (r'\bF\d+의\s+', ''),
    (r'(?:알려진 해법\s*·\s*)?발명\s*원리\s*\d+\s*(?:번)?(?:\s*[(,]\s*[가-힣/ ]+\))?', ''),
    (r'표준해\s*\d(?:\.\d+)+', ''), (r'진화\s*경향\s*TR-?\d+', ''), (r'\bTR-\d+\b', ''),
    (r'\[(?:필연|추론|조건부|명시|가정)\]', '')]
LEAK = re.compile(r'ENV-|\bS\d+-|\bIFR|\bTRIZ|트리즈|발명\s*원리|표준해|진화\s*경향|물질[-–]장|기술적\s*모순|물리적\s*모순|국소\s*문제|트리밍|분리\s*원리|이상적\s*최종', re.I)


def scrub(s):
    s = re.sub(r'\*\*|__|`', '', str(s or ''))
    for pat, to in SCRUB:
        s = re.sub(pat, to, s, flags=re.I)
    s = re.sub(r'\(\s*[,;/·]*\s*\)|\[\s*\]', '', s)
    s = re.sub(r'\(\s*[,;·]\s*', '(', s)
    s = re.sub(r'\(\s+', '(', s)
    s = re.sub(r'\s+([,.)])', r'\1', re.sub(r'\s+', ' ', s))
    return s.strip(' ;,')


def cut(s, n):
    """Cut at a sentence end inside the limit, the same rule for every source."""
    if len(s) <= n:
        return s, False
    head = s[:n]
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s)|다\.(?=\s|$)', head)]
    return (head[:ends[-1]] if ends and ends[-1] >= n // 2 else head.rsplit(' ', 1)[0] + ' …').strip(), True


def view(r, principle):
    """The three displayed fields. Research-stage text is never shown: only eight solutions have it."""
    title = principle if principle and (not r['mechanism'] or not r['title']) else r['title']
    parts = [x.strip() for x in (principle, r['mechanism']) if x and x.strip()]
    mech = '. '.join(x.rstrip('.') for x in parts) or first_sentence(r['implementation'])
    return {'name': title, 'mechanism': mech, 'implementation': r['implementation']}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('manifest')
    ap.add_argument('question')
    ap.add_argument('work')
    ap.add_argument('--seed', type=int, default=20270101)
    ap.add_argument('--rounds', type=int, default=3)
    ap.add_argument('--size', type=int, default=25)
    ap.add_argument('--unit', choices=['solution', 'version'], default='solution')
    ap.add_argument('--prompts')
    a = ap.parse_args()
    if not 1 <= a.size <= 25:
        ap.error('a batch holds 1 to 25 solutions')
    if os.path.exists(os.path.join(a.work, 'private', 'batches.json')) :
        sys.exit('batches exist in the work dir; changed inputs need a new one')
    base = os.path.dirname(os.path.abspath(a.manifest))
    man = read_json(a.manifest)['questions'][a.question]
    inp = read_json(os.path.join(base, man['input']))

    pool, skipped, sources = [], [], {}
    for label in RUN_ORDER:
        path = man['solutions'].get(label)
        if not path:
            continue
        with open(os.path.join(base, path), 'rb') as f:
            sources[label] = hashlib.sha256(f.read()).hexdigest()
        for r in read_jsonl(os.path.join(base, path)):
            if (r['question'], r['run']) != (a.question, label):
                sys.exit('%s holds %s %s, expected %s %s' % (path, r['question'], r['run'], a.question, label))
            if r['merge_stage'] == 'first_stage_group':
                sys.exit('%s has first-stage groups, not merged solutions; it cannot be judged' % label)
            vs = r.get('versions') or [r]
            for n, v in enumerate(vs if a.unit == 'version' else vs[:1], 1):
                shown, lens, was_cut = {}, {}, []
                for k, t in view(v, r.get('principle', '') if n == 1 else v.get('intervention', '')).items():
                    t = scrub(t)
                    lens[k] = len(t)
                    shown[k], c = cut(t, LIMIT[k])
                    if c:
                        was_cut.append(k)
                sid = r['solution_id'] + ('-C%d' % n if a.unit == 'version' else '')
                if not shown['implementation'] and not shown['mechanism']:
                    skipped.append(label + ' ' + sid)
                    continue
                pool.append({'run': label, 'solution_id': sid, 'shown': shown, 'cut': ' '.join(was_cut),
                             'chars_before_cut': sum(lens.values()), 'chars_shown': sum(map(len, shown.values())),
                             'leak_words': ' '.join(sorted({m.group(0) for m in LEAK.finditer(' '.join(shown.values()))}))})
    if not pool:
        sys.exit('no solutions')
    rng = random.Random('%d|%s|keys' % (a.seed, a.question))
    numbers = rng.sample(range(1000, 10000), len(pool))
    for p, n in zip(pool, numbers):
        p['key'] = 'K%d' % n
    by = {p['key']: p for p in pool}

    fixed = [x.strip() for x in (inp.get('fixed') or '').split('\n') if x.strip()]
    head = '\n\n## 문제\n\n' + inp['question'].strip() + '\n\n## 고정 제약\n\n' + (
        '아래 항목은 해법이 건드리거나 일으켜서는 안 되는 일이다.\n\n' + '\n'.join('- ' + x for x in fixed)
        if fixed else '따로 주어진 고정 제약이 없다.') + '\n\n## 해법 '
    jdir = os.path.join(a.work, 'judge')
    os.makedirs(jdir, exist_ok=True)
    prompt = prompt_text('JUDGE_PROMPT.md', a.prompts)
    batches = []
    for rnd in range(1, a.rounds + 1):
        seed = '%d|%s|round%d' % (a.seed, a.question, rnd)
        keys = sorted(by)
        random.Random(seed).shuffle(keys)
        n = -(-len(keys) // a.size)  # even sizes, none above the limit
        for b in range(n):
            part = keys[b * len(keys) // n:(b + 1) * len(keys) // n]
            bid = 'J' + hashlib.sha256(('%s|%d' % (seed, b)).encode()).hexdigest()[:8]
            text = prompt + '\n---\n\n# 심사 자료\n\n묶음 번호: ' + bid + head + '%d개\n' % len(part)
            for k in part:
                s = by[k]['shown']
                text += '\n### %s\n\n- 이름: %s\n- 작동 원리: %s\n- 구현: %s\n' % (k, s['name'], s['mechanism'], s['implementation'])
            write_text(os.path.join(jdir, bid + '.md'), text)
            batches.append({'batch': bid, 'round': rnd, 'seed': seed, 'keys': part,
                            'sha256': hashlib.sha256(text.encode()).hexdigest()})
    write_csv(os.path.join(a.work, 'private', 'key_map.csv'), pool,
              ['key', 'run', 'solution_id', 'chars_before_cut', 'chars_shown', 'cut', 'leak_words'])
    write_json(os.path.join(a.work, 'private', 'shown.json'), {k: by[k]['shown'] for k in sorted(by)})
    write_json(os.path.join(a.work, 'private', 'batches.json'), {
        'question': a.question, 'question_text': inp['question'].strip(), 'fixed': fixed, 'unit': a.unit, 'seed': a.seed,
        'rounds': a.rounds, 'size': a.size, 'limits': LIMIT, 'prompt_sha256': hashlib.sha256(prompt.encode()).hexdigest(), 'source_sha256': sources, 'skipped_empty': skipped, 'batches': batches})
    for name in ('JUDGE_PROMPT.md', 'GROUP_PROMPT.md'):
        write_text(os.path.join(a.work, 'private', name), prompt_text(name, a.prompts))
    files = [os.path.join(base, man['input'])] + [os.path.join(a.work, 'judge', b['batch'] + '.md') for b in batches]
    files += [os.path.join(a.work, 'private', x) for x in ('key_map.csv', 'shown.json', 'batches.json', 'JUDGE_PROMPT.md', 'GROUP_PROMPT.md')]
    for p in list(man['solutions'].values()) + list((man.get('tokens') or {}).values()) + list(man.get('locked') or []):
        files.append(os.path.join(base, p))
    for label, p in man['solutions'].items():
        files += [os.path.join(base, p + x) for x in ('.raw.jsonl', '.coverage.csv') if os.path.exists(os.path.join(base, p + x))]
    for folder in (man.get('runs') or {}).values():
        files += [os.path.join(base, folder, x) for x in ('run.json', 'compliance.json')]
    write_lock(a.work, files)
    count = collections.Counter(p['run'] for p in pool)
    print('%s: %d %ss (%s), %d batches, %d texts cut, %d texts with leftover workflow words, %d empty skipped' % (
        a.question, len(pool), a.unit, ', '.join('%s %d' % (r, count[r]) for r in RUN_ORDER if count[r]), len(batches),
        sum(bool(p['cut']) for p in pool), sum(bool(p['leak_words']) for p in pool), len(skipped)))


if __name__ == '__main__':
    main()
