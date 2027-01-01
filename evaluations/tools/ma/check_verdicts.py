"""Which batches of a task list still have no readable verdict file. Prints batch ids and counts only, never a verdict.
usage: python -I check_verdicts.py <round tasks tsv> [--set-aside]
--set-aside renames an unreadable file to <name>.unreadable, so that the batch can be issued again and the first answer is kept.
"""
import json
import os
import sys
with open(sys.argv[1], encoding='utf-8') as f:
    tasks = [x.rstrip('\n').split('\t') for x in f][1:]
missing, bad = [], []
for bid, _, path in tasks:
    if not os.path.exists(path):
        missing.append(bid)
        continue
    try:
        with open(path, encoding='utf-8-sig') as f:
            d = json.load(f)
        ok = isinstance(d, dict) and d.get('batch_id') == bid and isinstance(d.get('verdicts'), list)
    except ValueError:
        ok = False
    if not ok:
        bad.append(bid)
        if '--set-aside' in sys.argv:
            os.replace(path, path + '.unreadable')
print('verdict files: %d of %d' % (len(tasks) - len(missing) - len(bad), len(tasks)))
print('missing (%d): %s' % (len(missing), ' '.join(missing)))
print('unreadable (%d): %s' % (len(bad), ' '.join(bad)))
