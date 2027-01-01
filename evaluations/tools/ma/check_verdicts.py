"""Which batches of a task list still have no readable verdict file. Prints batch ids and counts only, never a verdict.
usage: python -I check_verdicts.py <round tasks tsv> [--set-aside]
--set-aside renames an unreadable file to <name>.unreadable, so that the batch can be issued again and the first answer is kept.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ma_common as C

manifest = C.load_manifest(os.path.dirname(os.path.abspath(sys.argv[1])))
with open(sys.argv[1], encoding='utf-8') as f:
    tasks = [x.rstrip('\n').split('\t') for x in f][1:]
missing, bad = [], []
for bid, _, path in tasks:
    _, problem = C.read_answer(path, bid, manifest)  # the rule merge_verdicts.py applies
    if problem == 'no answer file':
        missing.append(bid)
    elif problem:
        bad.append(bid)
        if '--set-aside' in sys.argv:
            os.replace(path, path + '.unreadable')
print('verdict files: %d of %d' % (len(tasks) - len(missing) - len(bad), len(tasks)))
print('missing (%d): %s' % (len(missing), ' '.join(missing)))
print('unreadable (%d): %s' % (len(bad), ' '.join(bad)))
