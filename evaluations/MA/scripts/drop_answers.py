"""Copy the judges' answer files without the ones named, so that merge_verdicts.py reads them as absent.
usage: python -I drop_answers.py <verdicts dir> <out dir> [<batch id or round1|round2|round3> ...]
"""
import os
import shutil
import sys
src, out, drop = sys.argv[1], sys.argv[2], set(sys.argv[3:])
for r in ('round1', 'round2', 'round3'):
    os.makedirs(os.path.join(out, r), exist_ok=True)
    for name in sorted(os.listdir(os.path.join(src, r))):
        if name.endswith('.json') and r not in drop and name[:-5] not in drop:
            shutil.copyfile(os.path.join(src, r, name), os.path.join(out, r, name))
