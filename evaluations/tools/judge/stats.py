"""Statistics used by analyze.py, standard library only."""
import collections
import itertools
import math
import random


def mean(x):
    return sum(x) / len(x) if x else None


def median(x):
    s = sorted(x)
    n = len(s)
    return None if not n else (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2)


def bootstrap(d, n=10000, seed='20270101', level=0.95):
    """Percentile interval of the mean, resampling questions. None below three questions."""
    if len(d) < 3:
        return None
    rng = random.Random(seed)
    m = sorted(mean(rng.choices(d, k=len(d))) for _ in range(n))
    pick = lambda q: m[min(n - 1, max(0, int(round(q * (n - 1)))))]
    return pick((1 - level) / 2), pick((1 + level) / 2)


def sign_flip(d, n=10000, seed='20270101'):
    """Two-sided paired permutation test of a zero mean; all sign patterns up to 16 pairs."""
    if not d:
        return None
    t = abs(sum(d)) - 1e-9
    if len(d) <= 16:
        hits = sum(abs(sum(s * x for s, x in zip(p, d))) >= t for p in itertools.product((1, -1), repeat=len(d)))
        return hits / 2 ** len(d)
    rng = random.Random(seed)
    hits = sum(abs(sum(x if rng.random() < .5 else -x for x in d)) >= t for _ in range(n))
    return (hits + 1) / (n + 1)


def sign_test(d):
    """Exact two-sided sign test; ties are dropped."""
    up, down = sum(x > 0 for x in d), sum(x < 0 for x in d)
    n = up + down
    if not n:
        return None
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(up, down) + 1)) / 2 ** n)


def fleiss(table):
    """table: one Counter of categories per item, every item rated the same number of times."""
    if not table:
        return None
    m = sum(table[0].values())
    total = collections.Counter()
    for c in table:
        total.update(c)
    n = len(table)
    po = mean([(sum(v * v for v in c.values()) - m) / (m * (m - 1)) for c in table])
    pe = sum((v / (n * m)) ** 2 for v in total.values())
    return {'n': n, 'observed': po, 'expected': pe, 'kappa': None if pe >= 1 - 1e-12 else (po - pe) / (1 - pe)}


def correlation(x, y):
    """Pearson r; with a 0/1 variable this is the point-biserial correlation."""
    if len(x) < 3:
        return None
    mx, my = mean(x), mean(y)
    sx, sy = sum((a - mx) ** 2 for a in x), sum((b - my) ** 2 for b in y)
    if not sx or not sy:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sx * sy)


def chapman(n1, n2, m):
    """Lincoln-Petersen estimate with Chapman's correction and its usual standard error."""
    est = (n1 + 1) * (n2 + 1) / (m + 1) - 1
    var = (n1 + 1) * (n2 + 1) * (n1 - m) * (n2 - m) / ((m + 1) ** 2 * (m + 2))
    return est, math.sqrt(var)


def rand_index(a, b, keys):
    """Adjusted Rand index of two partitions given as key -> group."""
    c2 = lambda v: v * (v - 1) / 2
    ij = sum(c2(v) for v in collections.Counter((a[k], b[k]) for k in keys).values())
    sa = sum(c2(v) for v in collections.Counter(a[k] for k in keys).values())
    sb = sum(c2(v) for v in collections.Counter(b[k] for k in keys).values())
    total = c2(len(keys))
    exp = sa * sb / total if total else 0
    top = (sa + sb) / 2 - exp
    return 1.0 if not top else (ij - exp) / top
