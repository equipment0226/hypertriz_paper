"""List the files that contain a sentence of the server's instruction sections.

Usage: python -I eval_privacy_instr_check.py <records folder> <sessions folder>

eval_privacy_check.py compares the records with every section of the server's replies except the
order sections. The final report and the "answers to fix" sections quote the run's own answers, so
run records always match them. This check keeps only the instruction sections (heading starts with
"## 지침") and so shows whether instruction text itself got into a record.
Prints file names and counts, never the matched text. Exit code 1 if any file is found.
"""
import glob
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('pc', os.path.join(HERE, 'eval_privacy_check.py'))
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)


def instruction_sentences(root):
    found = set()
    for p in glob.glob(os.path.join(glob.escape(root), '**', '*.jsonl'), recursive=True):
        calls = set()
        for line in open(p, encoding='utf-8', errors='replace'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            c = (r.get('message') or {}).get('content')
            if r.get('type') not in ('assistant', 'user') or not isinstance(c, list):
                continue
            for b in c:
                if b.get('type') == 'tool_use' and re.search(r'__triz_(next|solve|submit)$', b.get('name') or ''):
                    calls.add(b['id'])
                elif b.get('type') == 'tool_result' and b.get('tool_use_id') in calls:
                    t = b.get('content')
                    t = '\n'.join(x.get('text', '') for x in t if isinstance(x, dict)) if isinstance(t, list) else t or ''
                    for sec in re.split(r'(?m)^(?=#{1,2} )', t):
                        if not sec.startswith('## 지침'):
                            continue
                        for ln in sec.split('\n'):
                            for sent in re.split(r'(?<=[.!?])\s+', ln):
                                sent = pc.squash(sent).lstrip('-* ')
                                if len(sent) >= 25:
                                    found.add(sent)
    return found


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    root, sessions = sys.argv[1], sys.argv[2]
    sents = instruction_sentences(sessions)
    if not sents:
        print('NOTHING CHECKED: no instruction sentence found in the sessions folder')
        return 2
    files = [p for p in glob.glob(os.path.join(glob.escape(root), '**', '*'), recursive=True) if os.path.isfile(p)]
    bad = 0
    for p in sorted(files):
        txt = pc.squash(open(p, encoding='utf-8', errors='replace').read())
        n = sum(1 for s in sents if s in txt)
        if n:
            bad += 1
            print('FOUND instruction sentence x%d in %s' % (n, os.path.relpath(p, root)))
    print('%d files checked, %d instruction sentences compared, %d files found' % (len(files), len(sents), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
