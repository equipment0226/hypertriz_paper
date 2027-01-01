"""Check the single-call answers and store one file per question.

usage: python -I verify_baseline.py <session dir> <inputs dir with Q-xxx.txt and _index.json> <out dir>
       python -I verify_baseline.py --stored <folder this tool wrote earlier> <out dir>

--stored splits the stored answers again with the present rules and writes a new table with the hash
of every solution file. The checks that need the session record are carried over from the old table,
and the stored answer must still have the hash taken when it was read from the session.

Writes answers/<Q>.json, verification.csv, summary.txt and answers.csv. Nothing is repaired.
"""
import collections
import glob
import hashlib
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # compiled files would hold local paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judge_lib import *  # noqa
from extract_baseline import final_answer, records

MODEL = 'claude-haiku-4-5-20251001'
LEFT_OUT = 'Q-018'


def calls(path):
    """[(tool, input, result text)] of a transcript, each call once."""
    use, res = collections.OrderedDict(), {}
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            c = (r.get('message') or {}).get('content')
            for b in c if isinstance(c, list) else []:
                if b.get('type') == 'tool_use':
                    use[b['id']] = (b.get('name'), b.get('input') or {})
                elif b.get('type') == 'tool_result':
                    t = b.get('content')
                    res.setdefault(b.get('tool_use_id'), '\n'.join(x.get('text', '') for x in t if isinstance(x, dict)) if isinstance(t, list) else t or '')
    return [(n, i, res.get(k, '')) for k, (n, i) in use.items()]


def stored(old, out):
    rows, checks = read_csv(os.path.join(old, 'verification.csv')), ['answer_hash_ok', 'same_split_as_before']
    for r in rows:
        q = r['question']
        d = read_json(os.path.join(old, 'answers', q + '.json'))
        recs, style, problems = records(d['answer'], q)
        p = os.path.join(out, 'solutions', q + '_BASE.jsonl')
        write_jsonl(p, recs)
        write_json(os.path.join(out, 'answers', q + '.json'), {**d, 'split_style': style, 'solutions': recs})
        r['answer_hash_ok'] = int(hashlib.sha256(d['answer'].encode()).hexdigest() == d['answer_sha256'])
        r['same_split_as_before'] = int(read_jsonl(os.path.join(old, 'solutions', q + '_BASE.jsonl')) == recs)
        r['split_ok'], r['solutions'], r['notes'] = int(bool(recs) and not problems), len(recs), ' | '.join(problems)
        r['pass'] = int(r['pass'] == '1' and r['split_ok'] and r['answer_hash_ok'])
        r['solutions_sha256'] = sha_file(p)
    write_csv(os.path.join(out, 'verification.csv'), rows, list(rows[0]))
    write_csv(os.path.join(out, 'answers.csv'), [{**r, 'problems': r['notes']} for r in rows], ['question', 'solutions', 'answer_chars', 'output_tokens', 'problems'])
    print('%d answers, %d pass, %d split as before' % (len(rows), sum(r['pass'] for r in rows), sum(r['same_split_as_before'] for r in rows)))


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--stored':
        return stored(*sys.argv[2:])
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    session, inputs, out = sys.argv[1:]
    index = read_json(os.path.join(inputs, '_index.json'))
    rows, seen = [], collections.Counter()
    for p in sorted(glob.glob(os.path.join(glob.escape(session), 'subagents', '*.jsonl'))):
        d, cs = final_answer(p), calls(p)
        reads = [(i.get('file_path') or '').replace('\\', '/') for n, i, _ in cs if n == 'Read']
        asked = re.findall(r'eval_inputs/(Q-\d{3})\.txt', d['prompt'].replace('\\', '/'))
        q = asked[0] if len(set(asked)) == 1 else 'unknown'
        seen[q] += 1
        text = re.split(r'\n*<system-reminder>', cs[0][2])[0] if cs else ''
        shown = '\n'.join(re.sub(r'^\s*\d+[\t→]', '', x) for x in text.split('\n'))
        sha = lambda s: hashlib.sha256(s.encode()).hexdigest()[:12]
        # the Read view does not show whether the last line ends in a line break
        same = index.get(q, {}).get('sha256_12') in {sha(shown), sha(shown.rstrip('\n')), sha(shown.rstrip('\n') + '\n')}
        recs, style, problems = records(d['text'], q)
        rows.append({'question': q, 'model_ok': int(set(d['models']) == {MODEL}), 'one_file_read': int(len(reads) == 1),
                     'own_file': int(len(reads) == 1 and reads[0].endswith('/eval_inputs/%s.txt' % q)), 'text_matches_index': int(same),
                     'no_other_tool': int(all(n == 'Read' for n, _, _ in cs)), 'ended_normally': int(d['stop'] == 'end_turn'),
                     'in_question_list': int(q in index and q != LEFT_OUT), 'solutions': len(recs), 'split_ok': int(bool(recs) and not problems),
                     'notes': ' | '.join(problems), 'output_tokens': d['tokens'], 'answer_chars': len(d['text'])})
        if seen[q] == 1:
            write_json(os.path.join(out, 'answers', q + '.json'), {
                'question': q, 'model': ' '.join(d['models']), 'output_tokens': d['tokens'], 'input_sha256_12': index.get(q, {}).get('sha256_12'),
                'answer_sha256': hashlib.sha256(d['text'].encode()).hexdigest(), 'answer': d['text'], 'split_style': style, 'solutions': recs})
            write_jsonl(os.path.join(out, 'solutions', q + '_BASE.jsonl'), recs)
            rows[-1]['solutions_sha256'] = sha_file(os.path.join(out, 'solutions', q + '_BASE.jsonl'))
    checks = ['model_ok', 'one_file_read', 'own_file', 'text_matches_index', 'no_other_tool', 'ended_normally', 'in_question_list', 'split_ok', 'one_answer']
    for r in rows:
        r['one_answer'] = int(seen[r['question']] == 1)
        r['pass'] = int(all(r[c] for c in checks))
    rows.sort(key=lambda r: r['question'])
    write_csv(os.path.join(out, 'verification.csv'), rows, ['question'] + checks + ['pass', 'solutions', 'output_tokens', 'answer_chars', 'notes', 'solutions_sha256'])
    write_csv(os.path.join(out, 'answers.csv'), [{**r, 'problems': r['notes']} for r in rows], ['question', 'solutions', 'answer_chars', 'output_tokens', 'problems'])
    missing = sorted(set(index) - set(seen))
    bad = ['%s (%s)' % (r['question'], ', '.join(c for c in checks if not r[c])) for r in rows if not r['pass']]
    s = '답 %d건, 문항 %d개, 모든 점검 통과 %d건. 빠진 문항: %s. %s 답: %s.\n' % (
        len(rows), len(seen), sum(r['pass'] for r in rows), ', '.join(missing) or '없음', LEFT_OUT, '있음' if LEFT_OUT in seen else '없음')
    s += '방안 모두 %d개, 문항당 %d~%d개, 출력 토큰 합 %d.\n' % (
        sum(r['solutions'] for r in rows), min(r['solutions'] for r in rows), max(r['solutions'] for r in rows), sum(r['output_tokens'] for r in rows))
    s += '걸린 점검: %s.\n' % ('; '.join(bad) or '없음')
    write_text(os.path.join(out, 'summary.txt'), s)
    print(s, end='')


if __name__ == '__main__':
    main()
