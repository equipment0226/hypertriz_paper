"""One analysis over question sets that were judged in separate folders.

usage: python -I join_parts.py <out folder> <part folder>... [--exclusions exclusions.json] [--resamples 10000]

A part is an output folder of build_all.py (main, add1, ...). A question may be in one part only. Writes
<out folder>/manifest.json, which points to the work folders where they are (nothing is copied or
changed), and runs analyze.py on it into <out folder>/analysis/. Questions held in every part are listed
in the manifest with the reason.
"""
import argparse
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from judge_lib import *  # noqa


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('parts', nargs='+')
    ap.add_argument('--exclusions')
    ap.add_argument('--resamples', default='10000')
    a = ap.parse_args()
    man = {'questions': {}, 'held': {}, 'notes': {}}
    for part in a.parts:
        m = read_json(os.path.join(part, 'manifest.json'))
        for q, e in m['questions'].items():
            if q in man['questions']:
                sys.exit('%s is in two parts' % q)
            man['questions'][q] = dict(e, work=os.path.relpath(os.path.join(part, e['work']), a.out).replace('\\', '/'))
        for k in ('held', 'notes'):
            man[k].update(m.get(k) or {})
    man['held'] = {q: w for q, w in man['held'].items() if q not in man['questions']}
    write_json(os.path.join(a.out, 'manifest.json'), man)
    args = [sys.executable, '-I', os.path.join(HERE, 'analyze.py'), os.path.join(a.out, 'manifest.json'), a.out, os.path.join(a.out, 'analysis'), '--resamples', a.resamples]
    sys.exit(subprocess.run(args + (['--exclusions', a.exclusions] if a.exclusions else [])).returncode)


if __name__ == '__main__':
    main()
