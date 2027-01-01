"""Where the cost of the chosen runs comes from: shares by role and prompt-length tier.

usage: python -I tier_shares.py <folder with *_token_tiers.csv and *_attempts.csv> <prices.json> [price set]

Reads the token counts per role and tier of the chosen attempts and multiplies them by the prices of
one price set (default: claude-haiku-5-5). Within a tier prices are linear, so the sums are exact.
Two conventions, as in measure_runs.py: list price without cache discount, and cache rates.
Prints the number of requests, the cost of each role and tier, the share that falls on requests whose
prompt is longer than the tier limit, and the share of the input side under the first convention.
"""
import csv
import glob
import json
import os
import sys

sys.dont_write_bytecode = True


def read(folder, suffix):
    names = glob.glob(os.path.join(folder, '*' + suffix))
    if len(names) != 1:
        sys.exit('expected one file ending in ' + suffix + ', found ' + str(len(names)))
    with open(names[0], encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def main():
    folder, price_file = sys.argv[1], sys.argv[2]
    price_set = sys.argv[3] if len(sys.argv) > 3 else 'claude-haiku-5-5'
    tiers = json.load(open(price_file, encoding='utf-8'))['price_sets'][price_set]['tiers']
    low = [t for t in tiers if t['max_prompt_tokens']]
    high = [t for t in tiers if not t['max_prompt_tokens']]
    chosen = {(r['question'], r['attempt']) for r in read(folder, '_attempts.csv') if r['chosen'] == 'True'}
    total = {}
    for r in read(folder, '_token_tiers.csv'):
        if (r['question'], r['attempt']) not in chosen or r['model'] != price_set:
            continue
        over = not r['request_tier'].startswith('up_to')
        tier = (high if over or not low else low)[0]
        price = lambda k: tier[k]['usd_per_mtok']
        u, w5, w1, cr, out = (int(r[k]) for k in ('uncached_input', 'cache_write_5m', 'cache_write_1h', 'cache_read', 'output'))
        d = total.setdefault((r['role'], r['request_tier']), {'requests': 0, 'list': 0.0, 'rates': 0.0, 'list_input': 0.0})
        d['requests'] += int(r['requests'])
        d['list_input'] += (u + w5 + w1 + cr) * price('base_input') / 1e6
        d['list'] += ((u + w5 + w1 + cr) * price('base_input') + out * price('output')) / 1e6
        d['rates'] += (u * price('base_input') + w5 * price('cache_write_5m') + w1 * price('cache_write_1h')
                       + cr * price('cache_read') + out * price('output')) / 1e6
    n = sum(d['requests'] for d in total.values())
    a = sum(d['list'] for d in total.values())
    b = sum(d['rates'] for d in total.values())
    print('chosen runs: %d | price set: %s' % (len(chosen), price_set))
    print('all: requests %d | list price without cache discount %.2f | cache rates %.2f' % (n, a, b))
    for key in sorted(total):
        d = total[key]
        print('%s %s: requests %d | list %.2f (%.1f%%) | cache rates %.2f (%.1f%%)'
              % (key[0], key[1], d['requests'], d['list'], 100 * d['list'] / a, d['rates'], 100 * d['rates'] / b))
    over = [d for k, d in total.items() if not k[1].startswith('up_to')]
    print('requests over the tier limit: %d of %d (%.1f%%) | list %.1f%% | cache rates %.1f%%'
          % (sum(d['requests'] for d in over), n, 100 * sum(d['requests'] for d in over) / n,
             100 * sum(d['list'] for d in over) / a, 100 * sum(d['rates'] for d in over) / b))
    print('input side of the list price without cache discount: %.1f%%' % (100 * sum(d['list_input'] for d in total.values()) / a))


main()
