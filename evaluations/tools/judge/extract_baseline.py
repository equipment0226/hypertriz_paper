"""Split each single-call answer into its numbered solutions.

usage: python -I extract_baseline.py <session dir> <out dir> [--expected-model ID]

The answer is the final assistant message of each helper transcript
(<session dir>/subagents/*.jsonl). Writes <out dir>/<question>_BASE.jsonl, answers.csv
(one line per transcript: model, tokens, tool calls, how it was split, problems) and the
unsplit answer text of answers that could not be split (<question>_unsplit.txt).
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa

NOUN = r'(?:해결\s*방안|해결책|해결안|해법|방안|대안|솔루션|아이디어|방법|Solution|Option)'
# a line that can open a numbered solution: (style name, pattern with the number in group 1, rest in group 2)
STYLES = [
    ('heading', r'^\s*#{1,6}\s*\**\s*(?:%s\s*)?#?(\d{1,2})\s*(?:번(?:째)?)?\s*(?:%s)?\s*[.):：\-–—\]]?\s*(.*)$' % (NOUN, NOUN)),
    ('noun', r'^\s*(?:[-*•]\s+)?\**\s*\[?%s\s*#?(\d{1,2})\s*\]?\s*[.):：\-–—]?\s*(.*)$' % NOUN),
    ('bold', r'^\s*\*\*\s*(\d{1,2})\s*[.):：]\s*(.*)$'),
    ('plain', r'^(\d{1,2})\s*[.)]\s+(.*)$'),
    ('name_label', r'^\s*(?:[-*•]\s+)?\**\s*(\(1\)|1\)|①)\s*\**\s*(이름\s*\**\s*[:：]?.*)$'),
]
LABELS = [('name', r'(?:방안\s*)?이름|명칭|방안명'), ('mechanism', r'(?:핵심\s*)?(?:작동|작용)\s*(?:원리|방식)|원리'),
          ('implementation', r'구현(?:\s*(?:방법|방안|방식))?|적용\s*방법|실행\s*방법'),
          ('constraint', r'제약[^:：*\n]{0,25}|[^:：*\n]{0,8}제약\s*(?:준수|충족)[^:：*\n]{0,12}')]
LABEL = re.compile(r'^\s*(?:#{1,6}\s*)?(?:[-*•]\s+)?\**\s*(?:\(?[1-4]\s*[.)]|[①②③④])?\s*\**\s*(?:%s)\s*\**\s*(?:[:：]\s*\**|$|(?=\s*[-–—]\s))' %
                   '|'.join('(?P<%s>%s)' % x for x in LABELS))


def final_answer(path):
    texts, order, models, usage, stop = {}, [], collections.Counter(), {}, {}
    tools, prompt = {}, ''
    with open(path, encoding='utf-8', errors='replace') as f:
        for n, line in enumerate(f):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            m = r.get('message') or {}
            c = m.get('content')
            blocks = [{'type': 'text', 'text': c}] if isinstance(c, str) else [b for b in c or [] if isinstance(b, dict)]
            if r.get('type') == 'user' and not prompt:
                prompt = '\n'.join(b.get('text', '') for b in blocks if b.get('type') == 'text')
            if r.get('type') != 'assistant':
                continue
            mid = m.get('id') or 'row%d' % n
            if mid not in texts:
                texts[mid] = []
                order.append(mid)
                models[m.get('model') or 'unknown'] += 1
            usage[mid] = max(usage.get(mid, 0), (m.get('usage') or {}).get('output_tokens') or 0)
            stop[mid] = m.get('stop_reason') or stop.get(mid)
            for b in blocks:
                if b.get('type') == 'text' and b['text'] not in texts[mid]:
                    texts[mid].append(b['text'])
                elif b.get('type') == 'tool_use':
                    tools[b.get('id')] = (b.get('name'), json.dumps(b.get('input'), ensure_ascii=False))
    last = next((m for m in reversed(order) if ''.join(texts[m]).strip()), None)
    hint = prompt + ' ' + ' '.join(x[1] for x in tools.values())
    return {'text': '\n'.join(texts[last]) if last else '', 'models': models, 'tokens': sum(usage.values()),
            'stop': stop.get(last) or '', 'tools': collections.Counter(t[0] for t in tools.values()), 'hint': hint, 'prompt': prompt}


def chain(starts, labelled):
    """(lines that open an option, problems). Numbers run 1, 2, 3, ...; a new category may restart at 1.
    A line out of order opens an option of its own when a working principle follows it before the
    next numbered line: a skipped or repeated number is never a reason to join two options."""
    runs, odd, last = [], [], 0
    for n, (i, num, rest) in enumerate(starts):
        if num == last + 1:
            pass
        elif num == 1 and last >= 1:
            odd.append('numbering restarted at option %d' % (len(runs) + 1))
        elif labelled(n):
            odd.append('option numbered %d follows %d' % (num, last))
        else:
            continue
        runs.append((i, num, rest))
        last = num
    return runs, odd


def split(text):
    lines = text.split('\n')
    has = lambda seg, k: any((m := LABEL.match(x)) and m.group(k) is not None for x in seg)
    best = None
    for style, pat in STYLES:
        rx = re.compile(pat, re.I)
        found = []
        for i, x in enumerate(lines):
            m = rx.match(x)
            if m and (style == 'name_label' or not LABEL.match(x)):
                found.append((i, 1 if style == 'name_label' else int(m.group(1)), m.group(2)))
        if style == 'name_label':
            starts, odd = found, []
        else:
            after = [x[0] for x in found[1:]] + [len(lines)]
            starts, odd = chain(found, lambda n: has(lines[found[n][0] + 1:after[n]], 'mechanism'))
        add = score(lines, starts, has)
        if add and (best is None or add[0] > best[0]):
            best = (add[0], style, starts, odd)
    if best is None:  # unnumbered headings that each hold a working principle
        for level in (2, 3, 4):
            starts = [(i, n + 1, re.sub(r'^#+\s*', '', x)) for n, (i, x) in enumerate(
                (i, x) for i, x in enumerate(lines) if re.match(r'^#{%d}\s+\S' % level, x) and not LABEL.match(x))]
            add = score(lines, starts, has)
            if add and (best is None or add[0] > best[0]):
                best = (add[0], 'unnumbered_heading', starts, [])
    return lines, best


def score(lines, starts, has):
    """How many segments carry a working-principle label; None if most do not."""
    if not starts:
        return None
    ends = [s[0] for s in starts[1:]] + [len(lines)]
    good = sum(has(lines[s[0]:e], 'mechanism') for s, e in zip(starts, ends))
    return (good, len(starts)) if good and good >= 0.7 * len(starts) else None


def clean(s):
    s = re.sub(r'\*\*|__|`', '', s)
    s = re.sub(r'^\s*(?:#{1,6}|[-*•>])\s+', '', s, flags=re.M)
    s = re.sub(r'^\s*[-=_*]{3,}\s*$', '', s, flags=re.M)
    return re.sub(r'\s+', ' ', s).strip()


def fields(segment, title):
    got, cur = collections.defaultdict(list), None
    for x in segment:
        m = LABEL.match(x)
        if m:
            cur = next(k for k, _ in LABELS if m.group(k) is not None)
            x = x[m.end():]
        elif cur and re.match(r'^#{1,2}\s', x):  # a later category heading or closing section
            cur = None
        if cur:
            got[cur].append(x)
    f = {k: clean('\n'.join(v)) for k, v in got.items()}
    f['name'] = f.get('name') or clean(re.sub(r'^이름\s*\**\s*[:：]\s*', '', title))
    return f


def records(text, q):
    """(solution records, style, problems) of one answer."""
    problems = []
    lines, best = split(text)
    recs = []
    if best:
        (_, style, starts, odd) = best
        ends = [s[0] for s in starts[1:]] + [len(lines)]
        for n, ((i, num, rest), e) in enumerate(zip(starts, ends), 1):
            # with the name_label style the opening line is itself the name field
            f = fields(lines[i if style == 'name_label' else i + 1:e], rest)
            recs.append({'question': q, 'run': 'BASE', 'solution_id': 'N%d' % n, 'title': f['name'], 'principle': '',
                         'mechanism': f.get('mechanism', ''), 'implementation': f.get('implementation', ''),
                         'constraint_note': f.get('constraint', ''), 'rows': [], 'tracks': {}, 'origin': 'baseline',
                         'raw_idea_count': 1, 'merge_stage': 'single_call'})
        problems += odd
        many = [r['solution_id'] for r, s, e in zip(recs, starts, ends)
                if sum(bool((m := LABEL.match(x)) and m.group('mechanism') is not None) for x in lines[s[0]:e]) > 1]
        if many:
            problems.append('two working principles in one option: ' + ' '.join(many))
        for k in ('title', 'mechanism', 'implementation'):
            bad = [r['solution_id'] for r in recs if not r[k]]
            if bad:
                problems.append('no %s: %s' % (k, ' '.join(bad)))
    else:
        problems.append('NOT SPLIT')
    return recs, best[1] if best else '', problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('session')
    ap.add_argument('out')
    ap.add_argument('--expected-model', default='claude-haiku-4-5-20251001')
    a = ap.parse_args()
    report, seen = [], collections.Counter()
    for p in sorted(glob.glob(os.path.join(glob.escape(a.session), 'subagents', '*.jsonl'))):
        d = final_answer(p)
        codes = sorted(set(re.findall(r'Q-\d{3}', d['hint'])))
        problems = []
        if len(codes) != 1:
            problems.append('question id not clear: %s' % codes)
        q = codes[0] if len(codes) == 1 else 'unknown%d' % (len(report) + 1)
        seen[q] += 1
        if seen[q] > 1:
            problems.append('second answer for this question, ignored')
        if set(d['models']) - {a.expected_model}:
            problems.append('other model: %s' % dict(d['models']))
        if d['stop'] not in ('end_turn', 'stop_sequence', ''):
            problems.append('stopped early: %s' % d['stop'])
        if set(d['tools']) - {'Read'} or d['tools']['Read'] > 1:
            problems.append('tool calls: %s' % dict(d['tools']))
        recs, style, more = records(d['text'], q)
        problems += more
        if seen[q] == 1:
            if recs:
                write_jsonl(os.path.join(a.out, q + '_BASE.jsonl'), recs)
            else:
                write_text(os.path.join(a.out, q + '_unsplit.txt'), d['text'])
        report.append({'question': q, 'solutions': len(recs), 'style': style, 'answer_chars': len(d['text']),
                       'output_tokens': d['tokens'], 'model': ' '.join(d['models']), 'problems': ' | '.join(problems)})
    report.sort(key=lambda r: r['question'])
    write_csv(os.path.join(a.out, 'answers.csv'), report,
              ['question', 'solutions', 'style', 'answer_chars', 'output_tokens', 'model', 'problems'])
    for r in report:
        print('%(question)s: %(solutions)d solutions, style %(style)s, %(output_tokens)d output tokens %(problems)s' % r)
    print('%d answers, %d not split' % (len(report), sum(not r['solutions'] for r in report)))


if __name__ == '__main__':
    main()
