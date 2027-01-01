import sys, json, random, glob, os
sys.stdout.reconfigure(encoding='utf-8')
repo = sys.argv[1]
SEED = 20270101
n = {}
for p in sorted(glob.glob(repo + '/Q-*/logs/idea_origin_stats.json')):
    d = json.load(open(p, encoding='utf-8'))
    n[d['question_id']] = d['final_reviewed_ideas']
codes = sorted(c for c in n if c != 'Q-018')
ranked = sorted(codes, key=lambda c: (n[c], c))
low, high = ranked[:10], ranked[10:]
rng = random.Random(SEED)
pick_low = rng.sample(low, 3)
pick_high = rng.sample(high, 3)
order = pick_low + pick_high
rng.shuffle(order)
out = {'seed': SEED, 'excluded': ['Q-018'],
       'rule': 'Take final_reviewed_ideas from Q-XXX/logs/idea_origin_stats.json for the 20 questions other than Q-018; sort ascending (ties by code); lower 10 and upper 10; rng = random.Random(seed); rng.sample(lower, 3); rng.sample(upper, 3); rng.shuffle(lower picks + upper picks) gives the run order.',
       'final_reviewed_ideas': {c: n[c] for c in ranked}, 'lower': low, 'upper': high,
       'picked_lower': pick_low, 'picked_upper': pick_high, 'run_order': order}
print(json.dumps(out, ensure_ascii=False))
if len(sys.argv) > 2:
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
